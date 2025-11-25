"""
SAM2 segmentation routes
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import numpy as np
from app.services.sam2_service import get_sam2_service
from app.routes.video import video_sessions

router = APIRouter()


class BoundingBox(BaseModel):
    x1: int
    y1: int
    x2: int
    y2: int
    label: Optional[str] = None


class SegmentRequest(BaseModel):
    session_id: str
    frame_index: int
    channel: Optional[str] = None
    boxes: List[BoundingBox]
    model_size: str = "large"


class Point(BaseModel):
    x: int
    y: int
    label: int  # 1 for positive, 0 for negative


class PointSegmentRequest(BaseModel):
    session_id: str
    frame_index: int
    channel: Optional[str] = None
    points: List[Point]
    model_size: str = "large"


# Store SAM2 results
sam2_results = {}


@router.post("/segment")
async def segment_with_boxes(request: SegmentRequest):
    """Perform SAM2 segmentation with bounding boxes"""
    
    # Get video session
    if request.session_id not in video_sessions:
        raise HTTPException(status_code=404, detail="Video session not found")
    
    processor = video_sessions[request.session_id]['processor']
    
    try:
        # Extract frame
        print(f"Extracting frame {request.frame_index} with channel {request.channel}")
        frame = processor.extract_frame(request.frame_index, request.channel)
        print(f"Frame shape: {frame.shape}, dtype: {frame.dtype}")
        
        # Get SAM2 service
        print(f"Getting SAM2 service with model size: {request.model_size}")
        sam2_service = get_sam2_service(request.model_size)
        
        # Set image
        print(f"Setting image in SAM2 predictor")
        sam2_service.set_image(frame)
        
        # Predict masks for each box
        boxes = [[box.x1, box.y1, box.x2, box.y2] for box in request.boxes]
        labels = [box.label or f"mask_{i}" for i, box in enumerate(request.boxes)]
        print(f"Predicting masks for {len(boxes)} boxes: {boxes}")
        
        results = sam2_service.predict_multi_boxes(boxes, labels)
        
        # Convert masks to base64
        masks_b64 = []
        masks_array = []
        
        for result in results:
            mask = result['mask']
            print(f"Mask shape: {mask.shape}, Frame shape: {frame.shape}")
            mask_b64 = sam2_service.mask_to_base64(mask)
            
            masks_b64.append({
                'label': result['label'],
                'score': result['score'],
                'box': result['box'],
                'mask_image': mask_b64
            })
            
            masks_array.append(mask)
        
        # Store results for later use
        result_id = f"{request.session_id}_{request.frame_index}"
        sam2_results[result_id] = {
            'masks': masks_array,
            'labels': labels,
            'boxes': boxes,
            'frame': frame
        }
        
        return {
            "result_id": result_id,
            "masks": masks_b64,
            "num_masks": len(masks_b64),
            "frame_shape": {
                "height": frame.shape[0],
                "width": frame.shape[1]
            }
        }
    
    except Exception as e:
        import traceback
        error_msg = traceback.format_exc()
        print(f"ERROR in segment_with_boxes: {error_msg}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/segment-points")
async def segment_with_points(request: PointSegmentRequest):
    """Perform SAM2 segmentation with point prompts"""
    
    if request.session_id not in video_sessions:
        raise HTTPException(status_code=404, detail="Video session not found")
    
    processor = video_sessions[request.session_id]['processor']
    
    try:
        # Extract frame
        frame = processor.extract_frame(request.frame_index, request.channel)
        
        # Get SAM2 service
        sam2_service = get_sam2_service(request.model_size)
        sam2_service.set_image(frame)
        
        # Prepare points
        points = [[p.x, p.y] for p in request.points]
        labels = [p.label for p in request.points]
        
        # Predict
        masks, scores, _ = sam2_service.predict_from_points(
            points, labels, multimask_output=True
        )
        
        # Convert to base64
        masks_b64 = []
        for i, (mask, score) in enumerate(zip(masks, scores)):
            mask_b64 = sam2_service.mask_to_base64(mask)
            masks_b64.append({
                'label': f"mask_{i}",
                'score': float(score),
                'mask_image': mask_b64
            })
        
        return {
            "masks": masks_b64,
            "num_masks": len(masks_b64)
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/results/{result_id}")
async def get_sam2_results(result_id: str):
    """Get stored SAM2 results"""
    
    if result_id not in sam2_results:
        raise HTTPException(status_code=404, detail="Results not found")
    
    results = sam2_results[result_id]
    
    return {
        "labels": results['labels'],
        "boxes": results['boxes'],
        "num_masks": len(results['masks'])
    }


class HybridMaskRequest(BaseModel):
    graft_result_id: str
    tissue_result_id: str
    erosion_iterations: List[int] = [30, 60, 90]  # Erosion steps for creating sub-regions


@router.post("/generate-hybrid-mask")
async def generate_hybrid_mask(request: HybridMaskRequest):
    """
    Generate hybrid mask combining graft and tissue masks with erosion operations.
    Creates multi-region mask: background, healthy tissue, graft edge, graft center, etc.
    Matches the notebook's hybrid mask generation workflow.
    """
    import cv2
    
    # Get both results
    if request.graft_result_id not in sam2_results:
        raise HTTPException(status_code=404, detail="Graft segmentation results not found")
    if request.tissue_result_id not in sam2_results:
        raise HTTPException(status_code=404, detail="Tissue segmentation results not found")
    
    try:
        graft_results = sam2_results[request.graft_result_id]
        tissue_results = sam2_results[request.tissue_result_id]
        
        # Get first mask from each (assuming single mask per segmentation)
        graft_mask = graft_results['masks'][0].astype(np.uint8)
        tissue_mask = tissue_results['masks'][0].astype(np.uint8)
        
        # Convert tissue mask to binary (remove any non-1 values)
        tissue_mask[tissue_mask == 2] = 0
        
        # Calculate healthy tissue mask (tissue - graft)
        healthy_tissue_mask = tissue_mask - graft_mask
        
        # Create erosion kernel
        kernel = np.ones((3, 3), np.uint8)
        
        # Generate eroded versions of graft mask
        eroded_masks = []
        for iterations in request.erosion_iterations:
            eroded = cv2.erode(graft_mask, kernel, iterations=iterations)
            eroded_masks.append(eroded)
        
        # Calculate edge/center regions by subtraction
        graft_edge = graft_mask - eroded_masks[0] if len(eroded_masks) > 0 else graft_mask
        graft_center = eroded_masks[0] - eroded_masks[1] if len(eroded_masks) > 1 else eroded_masks[0]
        graft_center2 = eroded_masks[1] - eroded_masks[2] if len(eroded_masks) > 2 else np.zeros_like(graft_mask)
        graft_center3 = eroded_masks[2] if len(eroded_masks) > 2 else np.zeros_like(graft_mask)
        
        # Create hybrid mask with different values for each region
        # Region values: 0=outside, 1=background, 2=healthy tissue, 3=graft edge, 4=graft center, 5=center2, 6=center3
        hybrid_mask = np.zeros_like(tissue_mask)
        hybrid_mask[tissue_mask == 0] = 1  # Background
        hybrid_mask[healthy_tissue_mask == 1] = 2  # Healthy tissue
        hybrid_mask[graft_edge == 1] = 3  # Graft edge
        hybrid_mask[graft_center == 1] = 4  # Graft center
        hybrid_mask[graft_center2 == 1] = 5  # Graft center level 2
        hybrid_mask[graft_center3 == 1] = 6  # Graft center level 3
        
        print(f"Hybrid mask shape: {hybrid_mask.shape}")
        print(f"Unique values: {np.unique(hybrid_mask)}")
        
        # Store hybrid mask
        hybrid_id = f"hybrid_{request.graft_result_id}_{request.tissue_result_id}"
        sam2_results[hybrid_id] = {
            'masks': [hybrid_mask],
            'labels': ['hybrid'],
            'mask_type': 'hybrid',
            'regions': {
                1: 'Background',
                2: 'Healthy Tissue',
                3: 'Graft Edge',
                4: 'Graft Center',
                5: 'Graft Center Level 2',
                6: 'Graft Center Level 3'
            }
        }
        
        # Convert to base64 for visualization (create colorized version for multi-region mask)
        from app.services.sam2_service import SAM2Service
        
        # Create a colorized version of the hybrid mask
        h, w = hybrid_mask.shape
        mask_rgba = np.zeros((h, w, 4), dtype=np.uint8)
        
        # Define colors for each region (using a colormap-like approach)
        region_colors = {
            0: (0, 0, 0, 0),           # Outside - transparent
            1: (50, 50, 50, 100),      # Background - dark gray
            2: (0, 255, 0, 150),       # Healthy tissue - green
            3: (255, 255, 0, 150),     # Graft edge - yellow
            4: (255, 165, 0, 150),     # Graft center - orange
            5: (255, 100, 0, 150),     # Graft center 2 - darker orange
            6: (255, 0, 0, 150)        # Graft center 3 - red
        }
        
        # Apply colors to each region
        for value, color in region_colors.items():
            mask_rgba[hybrid_mask == value] = color
        
        # Convert to base64
        from PIL import Image
        from io import BytesIO
        import base64
        
        img = Image.fromarray(mask_rgba, mode='RGBA')
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        hybrid_mask_b64 = f"data:image/png;base64,{base64.b64encode(buffer.getvalue()).decode()}"
        
        return {
            "result_id": hybrid_id,
            "hybrid_mask": hybrid_mask_b64,
            "regions": sam2_results[hybrid_id]['regions'],
            "unique_values": np.unique(hybrid_mask).tolist()
        }
        
    except Exception as e:
        import traceback
        error_msg = traceback.format_exc()
        print(f"ERROR in generate_hybrid_mask: {error_msg}")
        raise HTTPException(status_code=500, detail=str(e))
