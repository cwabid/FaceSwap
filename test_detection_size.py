"""
Test script to check how detection_size affects face detection
"""
import sys
import os

# Setup paths
from core import setup_nvidia_paths
setup_nvidia_paths()

from core import Config, ModelManager, read_image_unicode
import cv2

def test_detection_sizes(image_path, sizes=[640, 1024, 1280]):
    """Test different detection sizes"""
    
    # Load image
    print(f"\n{'='*60}")
    print(f"Testing image: {image_path}")
    print(f"{'='*60}\n")
    
    img = read_image_unicode(image_path)
    if img is None:
        print(f"ERROR: Could not read image: {image_path}")
        return
    
    print(f"Image shape: {img.shape}")
    print(f"Image size: {img.shape[1]}x{img.shape[0]} (Width x Height)")
    print(f"Image type: {img.dtype}")
    
    for size in sizes:
        print(f"\n{'-'*60}")
        print(f"Testing detection_size: {size}")
        print(f"{'-'*60}")
        
        try:
            # Create config with this detection size
            config = Config()
            
            # Override detection size in memory
            if 'quality' not in config.config:
                config.config['quality'] = {}
            config.config['quality']['detection_size'] = size
            
            print(f"Creating ModelManager with detection_size={size}...")
            model_manager = ModelManager(config)
            
            print(f"Loading models...")
            analyzer, swapper = model_manager.load_models()
            
            if not analyzer:
                print(f"❌ Failed to load analyzer")
                continue
            
            print(f"Detecting faces with det_size=({size}, {size})...")
            faces = analyzer.get(img)
            
            if faces:
                print(f"✅ SUCCESS: Found {len(faces)} face(s)")
                for i, face in enumerate(faces, 1):
                    bbox = face.bbox
                    print(f"   Face {i}: bbox={bbox[:4]}, size={bbox[2]-bbox[0]:.1f}x{bbox[3]-bbox[1]:.1f}")
            else:
                print(f"❌ NO FACES FOUND with detection_size={size}")
                print(f"   This might mean:")
                print(f"   - Detection size too large for image")
                print(f"   - Face too small relative to detection size")
                print(f"   - Image quality issues")
            
        except Exception as e:
            print(f"❌ ERROR with detection_size={size}: {str(e)}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_detection_size.py <image_path>")
        print("\nThis will test detection_size values: 640, 1024, 1280")
        print("Example: python test_detection_size.py source.jpg")
        sys.exit(1)
    
    image_path = sys.argv[1]
    
    if not os.path.exists(image_path):
        print(f"ERROR: File not found: {image_path}")
        sys.exit(1)
    
    test_detection_sizes(image_path)
    
    print(f"\n{'='*60}")
    print("Test complete")
    print(f"{'='*60}\n")
