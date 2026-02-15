"""
Face processing and swapping logic
Core business logic for detecting and swapping faces
"""
import time
from core.image_utils import read_image_unicode

class FaceProcessor:
    """Handle face detection and swapping operations"""
    
    def __init__(self, model_manager, resource_monitor):
        print("[DEBUG] FaceProcessor.__init__() - Initializing face processor")
        self.model_manager = model_manager
        self.resource_monitor = resource_monitor
        self.face_analyzer = model_manager.get_analyzer()
        self.face_swapper = model_manager.get_swapper()
        self.current_detection_size = None  # Track current detection size
        print(f"[DEBUG] FaceProcessor.__init__() - Analyzer: {self.face_analyzer is not None}, Swapper: {self.face_swapper is not None}")
    
    def process_batch(self, source_path, target_paths, progress_callback=None):
        """
        Process multiple target images with a single source face.
        
        Args:
            source_path: Path to source image
            target_paths: List of target image paths
            progress_callback: Optional callback(success, filename, image, stats, error_msg)
            
        Returns:
            dict: Results with 'successful', 'failed', and 'results' lists
        """
        print(f"[DEBUG] FaceProcessor.process_batch() - Source: {source_path}, Targets: {len(target_paths)} images")
        results = {
            'successful': [],
            'failed': [],
            'results': []
        }
        
        # Load and detect face in source
        print(f"[DEBUG] FaceProcessor.process_batch() - Reading source image...")
        src_image = read_image_unicode(source_path)
        if src_image is None:
            print(f"[DEBUG] FaceProcessor.process_batch() - ERROR: Cannot read source image")
            if progress_callback:
                progress_callback(False, source_path, None, None, "Cannot read source image")
            return results
        
        print(f"[DEBUG] FaceProcessor.process_batch() - Source image shape: {src_image.shape}")
        print(f"[DEBUG] FaceProcessor.process_batch() - Source image size: {src_image.shape[1]}x{src_image.shape[0]} (WxH)")
        print(f"[DEBUG] FaceProcessor.process_batch() - Image resolution: {src_image.shape[1] * src_image.shape[0] / 1_000_000:.1f} megapixels")
        
        # Calculate dynamic detection size based on image dimensions
        detection_size = self._calculate_detection_size(src_image)
        print(f"[DEBUG] FaceProcessor.process_batch() - Dynamic detection_size: {detection_size}")
        
        # Re-prepare analyzer if detection size changed
        self._prepare_analyzer_for_size(detection_size)
        
        print(f"[DEBUG] FaceProcessor.process_batch() - Detecting faces in source...")
        
        try:
            src_faces = self.face_analyzer.get(src_image)
            print(f"[DEBUG] FaceProcessor.process_batch() - Found {len(src_faces) if src_faces else 0} faces in source")
            
            if not src_faces:
                print(f"[DEBUG] FaceProcessor.process_batch() - TIP: Tried detection_size={detection_size}, consider adjusting det_thresh")
        except Exception as e:
            print(f"[DEBUG] FaceProcessor.process_batch() - ERROR during face detection: {str(e)}")
            if progress_callback:
                progress_callback(False, source_path, None, None, f"Face detection error: {str(e)}")
            return results
        
        if not src_faces:
            print(f"[DEBUG] FaceProcessor.process_batch() - ERROR: No face found in source")
            if progress_callback:
                progress_callback(False, source_path, None, None, "No face found in source")
            return results
        
        # Select largest face from source
        src_face = max(src_faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
        print(f"[DEBUG] FaceProcessor.process_batch() - Selected largest face from source")
        
        # Process each target image
        print(f"[DEBUG] FaceProcessor.process_batch() - Processing {len(target_paths)} target images...")
        for idx, target_path in enumerate(target_paths, 1):
            print(f"[DEBUG] FaceProcessor.process_batch() - Processing target {idx}/{len(target_paths)}")
            result = self._process_single_target(
                src_face, 
                target_path,
                progress_callback
            )
            
            if result['success']:
                results['successful'].append(target_path)
                results['results'].append(result)
            else:
                results['failed'].append(target_path)
        
        return results
    
    def _process_single_target(self, src_face, target_path, progress_callback=None):
        """
        Process a single target image with error handling.
        
        Returns:
            dict: Result with 'success', 'image', 'filename', 'stats', 'error'
        """
        import os
        filename = os.path.basename(target_path)
        print(f"[DEBUG] FaceProcessor._process_single_target() - Processing: {filename}")
        
        # Start tracking resources
        tracking = self.resource_monitor.start_tracking()
        
        try:
            # Read target image
            target_image = read_image_unicode(target_path)
            if target_image is None:
                error_msg = f"Cannot read image"
                print(f"Warning: {error_msg} - {filename}")
                if progress_callback:
                    progress_callback(False, filename, None, None, error_msg)
                return {'success': False, 'filename': filename, 'error': error_msg}
            
            # Calculate dynamic detection size for this target image
            print(f"[DEBUG] FaceProcessor._process_single_target() - Target image shape: {target_image.shape}")
            print(f"[DEBUG] FaceProcessor._process_single_target() - Target image size: {target_image.shape[1]}x{target_image.shape[0]} (WxH)")
            detection_size = self._calculate_detection_size(target_image)
            print(f"[DEBUG] FaceProcessor._process_single_target() - Dynamic detection_size for target: {detection_size}")
            
            # Re-prepare analyzer for this detection size
            self._prepare_analyzer_for_size(detection_size)
            
            # Detect faces in target
            detect_start = time.time()
            print(f"[DEBUG] FaceProcessor._process_single_target() - Detecting faces in target...")
            target_faces = self.face_analyzer.get(target_image)
            detect_time = time.time() - detect_start
            print(f"[DEBUG] FaceProcessor._process_single_target() - Found {len(target_faces) if target_faces else 0} faces in {detect_time:.3f}s")
            
            if not target_faces:
                error_msg = "No face found"
                print(f"Warning: {error_msg} in {filename}")
                if progress_callback:
                    progress_callback(False, filename, None, None, error_msg)
                return {'success': False, 'filename': filename, 'error': error_msg}
            
            # Swap faces with error handling
            swap_start = time.time()
            print(f"[DEBUG] FaceProcessor._process_single_target() - Swapping faces...")
            output_image = target_image.copy()
            
            for idx, face in enumerate(target_faces, 1):
                print(f"[DEBUG] FaceProcessor._process_single_target() - Swapping face {idx}/{len(target_faces)}")
                output_image = self.face_swapper.get(output_image, face, src_face, paste_back=True)
            
            swap_time = time.time() - swap_start
            print(f"[DEBUG] FaceProcessor._process_single_target() - Swap completed in {swap_time:.3f}s")
            
            # Record statistics
            resolution = f"{target_image.shape[1]}x{target_image.shape[0]}"
            stats = self.resource_monitor.record_stats(
                tracking,
                filename,
                detect_time,
                swap_time,
                len(target_faces),
                resolution
            )
            
            # Success callback
            if progress_callback:
                progress_callback(True, filename, output_image, stats, None)
            
            return {
                'success': True,
                'filename': filename,
                'image': output_image,
                'stats': stats,
                'original_path': target_path
            }
            
        except Exception as e:
            # Handle face swap errors (alignment, broadcast errors, etc.)
            error_msg = str(e)
            print(f"⚠️  Error swapping faces in {filename}: {error_msg[:100]}")
            
            # Provide helpful error context
            if "broadcast" in error_msg.lower():
                print(f"   → Face alignment mismatch (common with extreme angles/occlusions)")
            elif "shape" in error_msg.lower():
                print(f"   → Face size/shape incompatibility")
            
            print(f"   ⏭️  Skipping this image and continuing...\n")
            
            if progress_callback:
                progress_callback(False, filename, None, None, error_msg)
            
            return {'success': False, 'filename': filename, 'error': error_msg}
    
    def _calculate_detection_size(self, image):
        """
        Calculate optimal detection size based on image dimensions.
        
        Args:
            image: OpenCV image (numpy array)
            
        Returns:
            int: Optimal detection size
        """
        from core.config import Config
        config = Config()
        
        detection_size_setting = config.get('quality', 'detection_size')
        
        # If set to a specific number, use it
        if isinstance(detection_size_setting, int):
            print(f"[DEBUG] FaceProcessor._calculate_detection_size() - Using fixed size: {detection_size_setting}")
            return detection_size_setting
        
        # Auto mode: calculate based on image dimensions
        height, width = image.shape[:2]
        max_dim = max(width, height)
        min_dim = min(width, height)
        
        # Get limits from config
        min_size = config.get('quality', 'detection_size_min') or 512
        max_size = config.get('quality', 'detection_size_max') or 1280
        
        # Strategy: Use a size that keeps faces at reasonable scale
        # For images with max_dim >= 1000px, use a fraction
        # For smaller images, use the image's smallest dimension
        
        if max_dim <= 800:
            # Small images: use their actual size (or min_size)
            optimal = max(min_dim, min_size)
        elif max_dim <= 1500:
            # Medium images: use 60-70% of max dimension
            optimal = int(max_dim * 0.65)
        else:
            # Large images: use 50-60% to keep faces detectable
            optimal = int(max_dim * 0.55)
        
        # Clamp to min/max bounds
        optimal = max(min_size, min(optimal, max_size))
        
        # Round to nearest 64 for better performance (GPU optimization)
        optimal = ((optimal + 31) // 64) * 64
        
        print(f"[DEBUG] FaceProcessor._calculate_detection_size() - Image: {width}x{height}, Calculated: {optimal}")
        print(f"[DEBUG] FaceProcessor._calculate_detection_size() - Min: {min_size}, Max: {max_size}")
        
        return optimal
    
    def _prepare_analyzer_for_size(self, detection_size):
        """
        Re-prepare analyzer if detection size changed.
        
        Args:
            detection_size: Desired detection size
        """
        if self.current_detection_size == detection_size:
            print(f"[DEBUG] FaceProcessor._prepare_analyzer_for_size() - Already prepared with size {detection_size}, skipping")
            return
        
        print(f"[DEBUG] FaceProcessor._prepare_analyzer_for_size() - Preparing analyzer with det_size=({detection_size}, {detection_size})")
        
        try:
            self.face_analyzer.prepare(ctx_id=0, det_size=(detection_size, detection_size))
            self.current_detection_size = detection_size
            print(f"[DEBUG] FaceProcessor._prepare_analyzer_for_size() - Successfully prepared with size {detection_size}")
        except Exception as e:
            print(f"[DEBUG] FaceProcessor._prepare_analyzer_for_size() - ERROR: {str(e)}")
            print(f"[DEBUG] FaceProcessor._prepare_analyzer_for_size() - Will use existing analyzer configuration")
