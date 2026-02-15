"""
Image processing utilities
Handles image reading, conversion, and manipulation with Unicode support
"""
import cv2
import numpy as np
from PIL import Image

def pil_to_cv2(pil_image):
    """Convert PIL Image to OpenCV format (BGR)"""
    rgb_image = np.array(pil_image)
    if len(rgb_image.shape) == 2:  # Grayscale
        return cv2.cvtColor(rgb_image, cv2.COLOR_GRAY2BGR)
    elif rgb_image.shape[2] == 4:  # RGBA
        return cv2.cvtColor(rgb_image, cv2.COLOR_RGBA2BGR)
    else:  # RGB
        return cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR)

def read_image_unicode(filepath):
    """
    Read image with Unicode/emoji filename support.
    cv2.imread fails with Unicode characters, so we use PIL first.
    
    Args:
        filepath: Path to image file (supports Unicode/emoji)
        
    Returns:
        numpy.ndarray: Image in BGR format (OpenCV compatible)
    """
    try:
        # Use PIL to read (supports Unicode)
        pil_image = Image.open(filepath)
        # Convert to OpenCV format
        return pil_to_cv2(pil_image)
    except Exception as e:
        print(f"Error reading image {filepath}: {str(e)}")
        return None

def save_image_high_quality(image, filepath, config):
    """
    Save image with high quality settings from config.
    
    Args:
        image: OpenCV image (BGR format)
        filepath: Output file path
        config: Config object with quality settings
    """
    jpeg_quality = config.get('quality', 'jpeg_quality') or 95
    jpeg_optimize = 1 if config.get('quality', 'jpeg_optimize') else 0
    png_compression = config.get('quality', 'png_compression') or 3
    
    try:
        if filepath.lower().endswith(('.jpg', '.jpeg')):
            cv2.imwrite(filepath, image, [
                cv2.IMWRITE_JPEG_QUALITY, jpeg_quality,
                cv2.IMWRITE_JPEG_OPTIMIZE, jpeg_optimize
            ])
        elif filepath.lower().endswith('.png'):
            cv2.imwrite(filepath, image, [
                cv2.IMWRITE_PNG_COMPRESSION, png_compression
            ])
        else:
            # Default to JPEG for unknown extensions
            cv2.imwrite(filepath, image, [
                cv2.IMWRITE_JPEG_QUALITY, jpeg_quality
            ])
        return True
    except Exception as e:
        print(f"Error saving image {filepath}: {str(e)}")
        return False

def resize_image_for_display(image, max_width, max_height):
    """
    Resize image to fit within max dimensions while maintaining aspect ratio.
    
    Args:
        image: PIL Image or OpenCV image
        max_width: Maximum width
        max_height: Maximum height
        
    Returns:
        PIL.Image: Resized image
    """
    if isinstance(image, np.ndarray):
        # Convert OpenCV to PIL
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(rgb)
    else:
        pil_image = image
    
    pil_image.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
    return pil_image
