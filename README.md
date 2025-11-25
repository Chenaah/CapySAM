# SAM2 PIV Analysis Web Application

A full-stack web application for interactive SAM2-based segmentation and Particle Image Velocimetry (PIV) analysis.

## Features

- 🎥 **Video Upload & Frame Selection**: Upload videos and select specific frames for analysis
- 🎯 **Interactive Bounding Box Drawing**: Draw bounding boxes with mouse/touch to define regions of interest
- 🤖 **SAM2 Segmentation**: Automated segmentation using Meta's Segment Anything Model 2
- 📊 **PIV Analysis**: Analyze particle flow patterns with mask-based region analysis
- 📈 **Rich Visualizations**: Quiver plots, polar rose diagrams, magnitude distributions
- 🔄 **Real-time Processing**: Live feedback during segmentation and analysis

## Architecture

### Backend (FastAPI + Python)
- **Video Processing**: Frame extraction with OpenCV
- **SAM2 Integration**: GPU-accelerated segmentation
- **PIV Analysis**: Mask-based flow analysis with matplotlib
- **API**: RESTful endpoints for all operations

### Frontend (React)
- **Interactive Canvas**: Konva.js for bounding box drawing
- **Responsive UI**: Modern design with styled-components
- **File Upload**: Drag-and-drop video and PIV file upload
- **Results Gallery**: Display all visualization outputs

## Prerequisites

- Docker & Docker Compose (with NVIDIA Container Toolkit for GPU support)
- OR:
  - Python 3.10+
  - Node.js 18+
  - NVIDIA GPU with CUDA 11.8+ (recommended)

## Quick Start with Docker

### 1. Build and Run

```bash
cd /home/chen/LAB/sam2/webapp
docker-compose up --build
```

### 2. Access the Application

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Manual Setup (Development)

### Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm start
```

Access at http://localhost:3000

## Usage Workflow

1. **Upload Video**: Drag and drop your video file (MP4, MOV, AVI)
2. **Select Frames**: 
   - Use sliders to select red channel frame (for graft visualization)
   - Select brightfield frame (for tissue visualization)
   - Choose color channels
3. **Draw Bounding Boxes**:
   - Draw boxes around regions of interest (graft, tissue)
   - Label each box appropriately
4. **Run SAM2 Segmentation**: Click to generate masks
5. **Upload PIV Data**: Upload your PIV results file (space-separated text)
6. **Run Analysis**: Execute PIV analysis with mask regions
7. **View Results**: 
   - Quiver plots showing flow vectors
   - Polar rose diagrams for directional analysis
   - Magnitude distributions
   - Region statistics

## API Endpoints

### Video
- `POST /api/video/upload` - Upload video file
- `GET /api/video/{session_id}/frame/{frame_index}` - Extract frame
- `GET /api/video/{session_id}/thumbnails` - Get thumbnail previews

### SAM2
- `POST /api/sam2/segment` - Run segmentation with bounding boxes
- `GET /api/sam2/results/{result_id}` - Get segmentation results

### PIV
- `POST /api/piv/upload` - Upload PIV data file
- `GET /api/piv/{session_id}/info` - Get PIV data info

### Analysis
- `POST /api/analysis/run` - Run full PIV analysis
- `GET /api/analysis/results/{analysis_id}` - Get analysis results
- `GET /api/analysis/download/{analysis_id}/{filename}` - Download result files

## Configuration

### Backend (`backend/app/config.py`)
- SAM2 model selection (tiny, small, base_plus, large)
- File size limits
- Upload/output directories

### Frontend (`frontend/package.json`)
- API proxy configuration
- Build settings

## GPU Support

The application is configured to use NVIDIA GPUs for SAM2 inference. Ensure:
1. NVIDIA drivers installed
2. NVIDIA Container Toolkit installed for Docker
3. CUDA 11.8+ compatible GPU

CPU fallback is automatic if GPU is unavailable.

## Troubleshooting

### Docker GPU Issues
```bash
# Test GPU access in Docker
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi
```

### Backend Import Errors
Ensure SAM2 is properly installed:
```bash
cd /home/chen/LAB/sam2
pip install -e .
```

### Frontend Build Errors
Clear npm cache:
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
```

## File Structure

```
webapp/
├── backend/
│   ├── app/
│   │   ├── routes/          # API endpoints
│   │   ├── services/        # Business logic
│   │   ├── utils/           # Helper functions
│   │   ├── config.py        # Configuration
│   │   └── main.py          # FastAPI app
│   ├── uploads/             # Temporary uploads
│   ├── outputs/             # Analysis results
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── services/        # API client
│   │   ├── App.js          # Main app
│   │   └── index.js        # Entry point
│   ├── public/
│   ├── package.json
│   └── Dockerfile
└── docker-compose.yml
```

## Development

### Adding New Visualizations
1. Add visualization function in `backend/app/services/visualization_service.py`
2. Update analysis endpoint in `backend/app/routes/analysis.py`
3. Add UI component in `frontend/src/components/`

### Customizing Masks
Edit `PIVAnalyzer.create_hybrid_mask()` in `backend/app/services/piv_service.py` to adjust erosion parameters.

## License

This application uses SAM2 from Meta AI Research. See parent directory for license information.

## Acknowledgments

- Meta AI Research for SAM2
- PIV analysis methodology from the original notebook

## Support

For issues or questions, please check:
- FastAPI docs: http://localhost:8000/docs
- Console logs in browser DevTools
- Backend logs: `docker-compose logs backend`
