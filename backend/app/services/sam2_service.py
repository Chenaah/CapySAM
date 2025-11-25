"""
SAM2 Model Service - Handle segmentation inference
"""
import sys
import os
import numpy as np
import torch
from pathlib import Path
from typing import List, Tuple, Optional
import base64
from io import BytesIO
from PIL import Image

# Add SAM2 to path
SAM2_PATH = Path(__file__).resolve().parent.parent.parent.parent.parent
sys.path.insert(0, str(SAM2_PATH))

from sam2.build_sam import build_sam2
from sam2.sam2_image_predictor import SAM2ImagePredictor


class SAM2Service:
    """SAM2 Model Service for image segmentation"""
    
    def __init__(self, model_size: str = "large"):
        """
        Initialize SAM2 model
        
        Args:
            model_size: Model size ('tiny', 'small', 'base_plus', 'large')
        """
        self.model_size = model_size
        self.device = self._get_device()
        self.model = None
        self.predictor = None
        self._load_model()
        
    def _get_device(self) -> torch.device:
        """Determine the best available device"""
        if torch.cuda.is_available():
            device = torch.device("cuda")
            # Enable optimizations for CUDA
            torch.autocast("cuda", dtype=torch.bfloat16).__enter__()
            if torch.cuda.get_device_properties(0).major >= 8:
                torch.backends.cuda.matmul.allow_tf32 = True
                torch.backends.cudnn.allow_tf32 = True
        elif torch.backends.mps.is_available():
            device = torch.device("mps")
        else:
            device = torch.device("cpu")
        
        print(f"Using device: {device}")
        return device
    
    def _load_model(self):
        """Load SAM2 model"""
        from app.config import SAM2_MODELS
        
        if self.model_size not in SAM2_MODELS:
            raise ValueError(f"Invalid model size. Choose from: {list(SAM2_MODELS.keys())}")
        
        model_info = SAM2_MODELS[self.model_size]
        checkpoint = str(model_info['checkpoint'])
        config = model_info['config']  # This is now a string like "sam2.1/sam2.1_hiera_l"
        
        print(f"Loading SAM2 model: {self.model_size}")
        print(f"Checkpoint: {checkpoint}")
        print(f"Config: {config}")
        
        self.model = build_sam2(config, checkpoint, device=self.device)
        self.predictor = SAM2ImagePredictor(self.model)
        
        print(f"SAM2 model loaded successfully on {self.device}")
    
    def set_image(self, image: np.ndarray):
        """
        Set image for prediction
        
        Args:
            image: RGB numpy array
        """
        self.predictor.set_image(image)
    
    def predict_from_box(
        self, 
        box: List[int],
        multimask_output: bool = False
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Predict mask from bounding box
        
        Args:
            box: Bounding box [x1, y1, x2, y2]
            multimask_output: Whether to return multiple masks
            
        Returns:
            Tuple of (masks, scores, logits)
        """
        input_box = np.array(box)
        
        masks, scores, logits = self.predictor.predict(
            point_coords=None,
            point_labels=None,
            box=input_box[None, :],
            multimask_output=multimask_output,
        )
        
        return masks, scores, logits
    
    def predict_from_points(
        self,
        points: List[List[int]],
        labels: List[int],
        multimask_output: bool = False
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Predict mask from point prompts
        
        Args:
            points: List of [x, y] coordinates
            labels: List of labels (1 for positive, 0 for negative)
            multimask_output: Whether to return multiple masks
            
        Returns:
            Tuple of (masks, scores, logits)
        """
        input_points = np.array(points)
        input_labels = np.array(labels)
        
        masks, scores, logits = self.predictor.predict(
            point_coords=input_points,
            point_labels=input_labels,
            box=None,
            multimask_output=multimask_output,
        )
        
        return masks, scores, logits
    
    def predict_multi_boxes(
        self,
        boxes: List[List[int]],
        labels: Optional[List[str]] = None
    ) -> List[dict]:
        """
        Predict masks from multiple bounding boxes
        
        Args:
            boxes: List of bounding boxes [[x1, y1, x2, y2], ...]
            labels: Optional labels for each box
            
        Returns:
            List of dicts with mask, score, and label
        """
        results = []
        
        for idx, box in enumerate(boxes):
            masks, scores, _ = self.predict_from_box(box, multimask_output=False)
            
            label = labels[idx] if labels and idx < len(labels) else f"mask_{idx}"
            
            results.append({
                'mask': masks[0],  # Take first mask
                'score': float(scores[0]),
                'label': label,
                'box': box
            })
        
        return results
    
    @staticmethod
    def mask_to_base64(mask: np.ndarray, color: Optional[Tuple[int, int, int]] = None) -> str:
        """
        Convert binary mask to base64 encoded PNG
        
        Args:
            mask: Binary mask (2D array)
            color: Optional RGB color tuple, default is blue
            
        Returns:
            Base64 encoded PNG string
        """
        if color is None:
            color = (30, 144, 255)  # Dodger blue
        
        # Create RGBA image
        h, w = mask.shape
        print(f"Creating mask PNG: {h} x {w}")
        mask_rgba = np.zeros((h, w, 4), dtype=np.uint8)
        
        # Set color where mask is True
        mask_bool = mask.astype(bool)
        mask_rgba[mask_bool] = [*color, 153]  # 60% opacity (153/255)
        
        # Convert to PIL and encode
        img = Image.fromarray(mask_rgba, mode='RGBA')
        print(f"PIL Image size: {img.size}")  # This is (width, height) in PIL!
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        
        img_base64 = base64.b64encode(buffer.read()).decode('utf-8')
        return f"data:image/png;base64,{img_base64}"
    
    @staticmethod
    def combine_masks(
        masks: List[np.ndarray],
        labels: Optional[List[str]] = None
    ) -> np.ndarray:
        """
        Combine multiple binary masks into a labeled mask
        
        Args:
            masks: List of binary masks
            labels: Optional labels for each mask
            
        Returns:
            Integer mask with different values for each region
        """
        if not masks:
            return np.array([])
        
        h, w = masks[0].shape
        combined = np.zeros((h, w), dtype=np.int32)
        
        # Assign each mask a unique integer value
        for idx, mask in enumerate(masks):
            # Later masks overwrite earlier ones where they overlap
            combined[mask.astype(bool)] = idx + 1
        
        return combined


# Global model instance
_sam2_service = None


def get_sam2_service(model_size: str = "large") -> SAM2Service:
    """Get or create SAM2 service singleton"""
    global _sam2_service
    
    if _sam2_service is None or _sam2_service.model_size != model_size:
        _sam2_service = SAM2Service(model_size)
    
    return _sam2_service
