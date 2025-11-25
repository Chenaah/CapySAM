"""
Analysis and visualization routes
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
import numpy as np
from pathlib import Path
from app.config import OUTPUT_DIR
from app.routes.piv import piv_sessions
from app.routes.sam2 import sam2_results
from app.services.piv_service import PIVAnalyzer
from app.services.visualization_service import VisualizationService

router = APIRouter()


class MaskConfig(BaseModel):
    erosion_iterations: List[int] = [30, 60, 90]


class AnalysisRequest(BaseModel):
    piv_session_id: str
    sam2_result_id: str
    mask_type: str = "hybrid"  # 'tissue', 'graft', or 'hybrid'
    mask_config: Optional[MaskConfig] = None


@router.post("/run")
async def run_analysis(request: AnalysisRequest):
    """Run full PIV analysis with SAM2 masks"""
    
    # Validate sessions
    if request.piv_session_id not in piv_sessions:
        raise HTTPException(status_code=404, detail="PIV session not found")
    
    if request.sam2_result_id not in sam2_results:
        raise HTTPException(status_code=404, detail="SAM2 results not found")
    
    # Get data
    piv_analyzer = piv_sessions[request.piv_session_id]['analyzer']
    sam2_data = sam2_results[request.sam2_result_id]
    
    try:
        # Check if this is already a hybrid mask result
        if sam2_data.get('mask_type') == 'hybrid':
            # This is already a pre-generated hybrid mask
            mask_array = sam2_data['masks'][0]
            mask_meanings = sam2_data['regions']
            
        elif request.mask_type == "hybrid" and len(sam2_data['masks']) >= 2:
            # Create hybrid mask from tissue and graft masks
            tissue_mask = sam2_data['masks'][0]
            graft_mask = sam2_data['masks'][1]
            
            # Create hybrid mask
            config = request.mask_config or MaskConfig()
            mask_array = PIVAnalyzer.create_hybrid_mask(
                tissue_mask,
                graft_mask,
                erosion_iterations=config.erosion_iterations
            )
            
            mask_meanings = {
                1: "Background",
                2: "Healthy Tissue",
                3: "Graft Edge",
                4: "Graft Center",
                5: "Graft Inner Center",
                6: "Graft Core"
            }
        
        elif request.mask_type == "tissue":
            masks = sam2_data['masks']
            labels = sam2_data['labels']
            mask_array = masks[0].astype(int) + 1  # Shift to avoid 0
            mask_meanings = {1: "Background", 2: labels[0]}
        
        elif request.mask_type == "graft":
            masks = sam2_data['masks']
            labels = sam2_data['labels']
            if len(masks) > 1:
                mask_array = masks[1].astype(int) + 1
                mask_meanings = {1: "Background", 2: labels[1]}
            else:
                mask_array = masks[0].astype(int) + 1
                mask_meanings = {1: "Background", 2: labels[0]}
        
        else:
            raise HTTPException(
                status_code=400,
                detail="Invalid mask_type or insufficient masks"
            )
        
        # Flip mask to match PIV coordinate system
        # PIV has origin at bottom-left (y increases upward)
        # Image/mask has origin at top-left (y increases downward)
        mask_array = np.flipud(mask_array)
        
        # Perform analysis
        print(f"Running analysis with mask_array shape: {mask_array.shape}")
        print(f"Mask meanings: {mask_meanings}")
        analysis_results = piv_analyzer.analyze_with_masks(
            mask_array=mask_array,
            mask_meanings=mask_meanings
        )
        
        # Generate visualizations
        output_path = OUTPUT_DIR / request.sam2_result_id
        output_path.mkdir(parents=True, exist_ok=True)
        
        visualizations = VisualizationService.generate_all_visualizations(
            piv_analyzer=piv_analyzer,
            analysis_results=analysis_results,
            output_dir=str(output_path)
        )
        
        # Prepare region statistics
        region_stats = []
        for region_df, label in zip(analysis_results['regions'], analysis_results['labels']):
            # Handle empty regions
            if len(region_df) == 0:
                region_stats.append({
                    'label': label,
                    'num_points': 0,
                    'magnitude': {
                        'mean': 0.0,
                        'std': 0.0,
                        'min': 0.0,
                        'max': 0.0
                    },
                    'direction': {
                        'mean_degrees': 0.0,
                        'std_degrees': 0.0
                    }
                })
                continue
            
            mag = np.sqrt(region_df.u_avg**2 + region_df.v_avg**2)
            u, v = region_df.u_avg, region_df.v_avg
            
            # Calculate mean direction
            angles = np.arctan2(v, u)
            mean_angle = np.arctan2(v.mean(), u.mean())
            
            # Replace any remaining NaN with 0
            def safe_float(val):
                result = float(val)
                return 0.0 if np.isnan(result) or np.isinf(result) else result
            
            region_stats.append({
                'label': label,
                'num_points': len(region_df),
                'magnitude': {
                    'mean': safe_float(mag.mean()),
                    'std': safe_float(mag.std()),
                    'min': safe_float(mag.min()),
                    'max': safe_float(mag.max())
                },
                'direction': {
                    'mean_degrees': safe_float(np.degrees(mean_angle)),
                    'std_degrees': safe_float(np.degrees(angles.std()))
                }
            })
        
        return {
            "analysis_id": request.sam2_result_id,
            "mask_type": request.mask_type,
            "num_regions": analysis_results['num_regions'],
            "region_labels": analysis_results['labels'],
            "region_stats": region_stats,
            "visualizations": visualizations
        }
    
    except Exception as e:
        import traceback
        error_msg = traceback.format_exc()
        print(f"ERROR in run_analysis: {error_msg}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/results/{analysis_id}")
async def get_analysis_results(analysis_id: str):
    """Get stored analysis results"""
    
    output_path = OUTPUT_DIR / analysis_id
    
    if not output_path.exists():
        raise HTTPException(status_code=404, detail="Analysis results not found")
    
    # List available files
    files = list(output_path.glob("*"))
    
    return {
        "analysis_id": analysis_id,
        "files": [f.name for f in files]
    }


@router.get("/download/{analysis_id}/{filename}")
async def download_file(analysis_id: str, filename: str):
    """Download specific analysis file"""
    from fastapi.responses import FileResponse
    
    file_path = OUTPUT_DIR / analysis_id / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        path=str(file_path),
        filename=filename,
        media_type='application/octet-stream'
    )
