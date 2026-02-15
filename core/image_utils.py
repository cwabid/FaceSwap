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
    Uses PIL for JPEG to ensure maximum quality with proper subsampling control.
    
    Args:
        image: OpenCV image (BGR format)
        filepath: Output file path
        config: Config object with quality settings
    """
    jpeg_quality = config.get('quality', 'jpeg_quality') or 100
    png_compression = config.get('quality', 'png_compression') or 1
    
    print(f"[DEBUG] Saving to: {filepath}")
    print(f"[DEBUG] Quality settings - JPEG: {jpeg_quality}, PNG compression: {png_compression}")
    
    try:
        if filepath.lower().endswith(('.jpg', '.jpeg')):
            # Use PIL for JPEG to control subsampling (no chroma downsampling at quality 100)
            # Convert BGR to RGB for PIL
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(rgb_image)
            
            # Save with maximum quality and no subsampling (4:4:4)
            # At quality >= 95, PIL automatically uses 4:4:4 subsampling
            pil_image.save(filepath, 'JPEG', quality=jpeg_quality, subsampling=0, optimize=False)
            print(f"[DEBUG] Saved JPEG with quality={jpeg_quality}, subsampling=0 (4:4:4)")
            
        elif filepath.lower().endswith('.png'):
            # Use PIL for PNG
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(rgb_image)
            pil_image.save(filepath, 'PNG', compress_level=png_compression)
            print(f"[DEBUG] Saved PNG with compression={png_compression}")
            
        else:
            # Default to high-quality JPEG
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(rgb_image)
            pil_image.save(filepath, 'JPEG', quality=jpeg_quality, subsampling=0)
            
        return True
    except Exception as e:
        print(f"[DEBUG] Error saving with PIL: {str(e)}")
        print(f"[DEBUG] Falling back to OpenCV save...")
        
        # Fallback to OpenCV if PIL fails
        try:
            if filepath.lower().endswith(('.jpg', '.jpeg')):
                cv2.imwrite(filepath, image, [cv2.IMWRITE_JPEG_QUALITY, jpeg_quality])
            elif filepath.lower().endswith('.png'):
                cv2.imwrite(filepath, image, [cv2.IMWRITE_PNG_COMPRESSION, png_compression])
            else:
                cv2.imwrite(filepath, image, [cv2.IMWRITE_JPEG_QUALITY, jpeg_quality])
            print(f"[DEBUG] Saved successfully with OpenCV fallback")
            return True
        except Exception as e2:
            print(f"Error saving image {filepath}: {str(e2)}")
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
    print(f"[DEBUG] resize_image_for_display() - Resizing to max: {max_width}x{max_height}")
    if isinstance(image, np.ndarray):
        # Convert OpenCV to PIL
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(rgb)
    else:
        pil_image = image
    
    pil_image.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
    return pil_image
