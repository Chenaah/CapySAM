"""
Application configuration
"""
import os
from pathlib import Path

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"

# SAM2 configuration
SAM2_CHECKPOINT_DIR = BASE_DIR.parent.parent / "checkpoints"
SAM2_CONFIG_DIR = BASE_DIR.parent.parent / "sam2" / "configs" / "sam2.1"

# Available SAM2 models
SAM2_MODELS = {
    "tiny": {
        "checkpoint": SAM2_CHECKPOINT_DIR / "sam2.1_hiera_tiny.pt",
        "config": "configs/sam2.1/sam2.1_hiera_t.yaml"
    },
    "small": {
        "checkpoint": SAM2_CHECKPOINT_DIR / "sam2.1_hiera_small.pt",
        "config": "configs/sam2.1/sam2.1_hiera_s.yaml"
    },
    "base_plus": {
        "checkpoint": SAM2_CHECKPOINT_DIR / "sam2.1_hiera_base_plus.pt",
        "config": "configs/sam2.1/sam2.1_hiera_b+.yaml"
    },
    "large": {
        "checkpoint": SAM2_CHECKPOINT_DIR / "sam2.1_hiera_large.pt",
        "config": "configs/sam2.1/sam2.1_hiera_l.yaml"
    }
}

# File upload limits
MAX_VIDEO_SIZE = 500 * 1024 * 1024  # 500MB
MAX_PIV_SIZE = 50 * 1024 * 1024     # 50MB

# Session settings
SESSION_TIMEOUT = 3600  # 1 hour

# Create directories
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
