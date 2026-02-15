"""
Core package for Face Swap Application
Modular components for scalable and maintainable code
"""

# Make classes available at package level
from .config import Config
from .path_setup import setup_nvidia_paths
from .image_utils import read_image_unicode, save_image_high_quality, resize_image_for_display
from .resource_monitor import ResourceMonitor
from .models import ModelManager
from .face_processor import FaceProcessor

__all__ = [
    'Config',
    'setup_nvidia_paths',
    'read_image_unicode',
    'save_image_high_quality',
    'resize_image_for_display',
    'ResourceMonitor',
    'ModelManager',
    'FaceProcessor'
]
