"""
Video upload and frame extraction routes
"""
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from pathlib import Path
import uuid
import shutil
from app.config import UPLOAD_DIR, MAX_VIDEO_SIZE
from app.services.video_service import VideoProcessor

router = APIRouter()

# Store video processors in memory (in production, use Redis or similar)
video_sessions = {}


@router.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    """Upload video file"""
    
    # Check file size
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)
    
    if file_size > MAX_VIDEO_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {MAX_VIDEO_SIZE / (1024*1024)}MB"
        )
    
    # Generate session ID
    session_id = str(uuid.uuid4())
    
    # Save file
    video_path = UPLOAD_DIR / f"{session_id}_{file.filename}"
    with video_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Create video processor
    try:
        processor = VideoProcessor(str(video_path))
        video_info = processor.get_video_info()
        
        # Store in session
        video_sessions[session_id] = {
            'processor': processor,
            'path': str(video_path),
            'filename': file.filename
        }
        
        return {
            "session_id": session_id,
            "filename": file.filename,
            "video_info": video_info
        }
    
    except Exception as e:
        # Cleanup on error
        video_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{session_id}/info")
async def get_video_info(session_id: str):
    """Get video metadata"""
    
    if session_id not in video_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    processor = video_sessions[session_id]['processor']
    info = processor.get_video_info()
    
    return info


@router.get("/{session_id}/frame/{frame_index}")
async def get_frame(session_id: str, frame_index: int, channel: str = None):
    """Extract specific frame from video"""
    
    if session_id not in video_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    processor = video_sessions[session_id]['processor']
    
    try:
        frame_base64 = processor.extract_frame_base64(frame_index, channel)
        
        return {
            "frame_index": frame_index,
            "channel": channel,
            "image": frame_base64
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{session_id}/thumbnails")
async def get_thumbnails(session_id: str, count: int = 10):
    """Get thumbnail previews from video"""
    
    if session_id not in video_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    processor = video_sessions[session_id]['processor']
    
    try:
        thumbnails = processor.get_frame_thumbnails(count)
        return {"thumbnails": thumbnails}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{session_id}")
async def delete_session(session_id: str):
    """Clean up video session"""
    
    if session_id not in video_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Cleanup
    session_data = video_sessions[session_id]
    processor = session_data['processor']
    processor.release()
    
    # Delete file
    video_path = Path(session_data['path'])
    video_path.unlink(missing_ok=True)
    
    # Remove from sessions
    del video_sessions[session_id]
    
    return {"message": "Session deleted successfully"}
