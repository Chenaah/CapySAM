"""
PIV file upload and data routes
"""
from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
import uuid
from app.config import UPLOAD_DIR, MAX_PIV_SIZE
from app.services.piv_service import PIVAnalyzer

router = APIRouter()

# Store PIV data in memory
piv_sessions = {}


@router.post("/upload")
async def upload_piv(file: UploadFile = File(...)):
    """Upload PIV data file"""
    
    # Check file size
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)
    
    if file_size > MAX_PIV_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {MAX_PIV_SIZE / (1024*1024)}MB"
        )
    
    # Generate session ID
    session_id = str(uuid.uuid4())
    
    # Save file
    piv_path = UPLOAD_DIR / f"{session_id}_{file.filename}"
    with piv_path.open("wb") as buffer:
        buffer.write(await file.read())
    
    try:
        # Load PIV data
        df = PIVAnalyzer.load_piv_from_file(str(piv_path))
        
        # Create analyzer
        analyzer = PIVAnalyzer(df)
        
        # Store in session
        piv_sessions[session_id] = {
            'analyzer': analyzer,
            'path': str(piv_path),
            'filename': file.filename
        }
        
        return {
            "session_id": session_id,
            "filename": file.filename,
            "num_points": len(df),
            "data_range": {
                "x": [float(analyzer.xmin), float(analyzer.xmax)],
                "y": [float(analyzer.ymin), float(analyzer.ymax)]
            },
            "preview": df.head(10).to_dict(orient='records')
        }
    
    except Exception as e:
        # Cleanup on error
        piv_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{session_id}/info")
async def get_piv_info(session_id: str):
    """Get PIV data information"""
    
    if session_id not in piv_sessions:
        raise HTTPException(status_code=404, detail="PIV session not found")
    
    analyzer = piv_sessions[session_id]['analyzer']
    
    return {
        "num_points": len(analyzer.df),
        "data_range": {
            "x": [float(analyzer.xmin), float(analyzer.xmax)],
            "y": [float(analyzer.ymin), float(analyzer.ymax)]
        },
        "mag_range": [
            float(analyzer.df.mag_calc.min()),
            float(analyzer.df.mag_calc.max())
        ],
        "mag_stats": {
            "mean": float(analyzer.df.mag_calc.mean()),
            "std": float(analyzer.df.mag_calc.std()),
            "median": float(analyzer.df.mag_calc.median())
        }
    }


@router.delete("/{session_id}")
async def delete_piv_session(session_id: str):
    """Clean up PIV session"""
    
    if session_id not in piv_sessions:
        raise HTTPException(status_code=404, detail="PIV session not found")
    
    # Cleanup
    session_data = piv_sessions[session_id]
    piv_path = Path(session_data['path'])
    piv_path.unlink(missing_ok=True)
    
    # Remove from sessions
    del piv_sessions[session_id]
    
    return {"message": "PIV session deleted successfully"}
