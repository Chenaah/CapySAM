"""
Main FastAPI application
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import video, sam2, piv, analysis

app = FastAPI(
    title="SAM2 PIV Analysis Platform",
    description="Web application for SAM2-based segmentation and PIV analysis",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(video.router, prefix="/api/video", tags=["video"])
app.include_router(sam2.router, prefix="/api/sam2", tags=["sam2"])
app.include_router(piv.router, prefix="/api/piv", tags=["piv"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["analysis"])


@app.get("/")
async def root():
    return {
        "message": "SAM2 PIV Analysis Platform API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
