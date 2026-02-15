"""
Face processing and swapping logic
Core business logic for detecting and swapping faces
"""
import time
from core.image_utils import read_image_unicode

class FaceProcessor:
    """Handle face detection and swapping operations"""
    
    def __init__(self, model_manager, resource_monitor):
        self.model_manager = model_manager
        self.resource_monitor = resource_monitor
        self.face_analyzer = model_manager.get_analyzer()
        self.face_swapper = model_manager.get_swapper()
    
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
        results = {
            'successful': [],
            'failed': [],
            'results': []
        }
        
        # Load and detect face in source
        src_image = read_image_unicode(source_path)
        if src_image is None:
            if progress_callback:
                progress_callback(False, source_path, None, None, "Cannot read source image")
            return results
        
        src_faces = self.face_analyzer.get(src_image)
        if not src_faces:
            if progress_callback:
                progress_callback(False, source_path, None, None, "No face found in source")
            return results
        
        # Select largest face from source
        src_face = max(src_faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
        
        # Process each target image
        for target_path in target_paths:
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
            
            # Detect faces in target
            detect_start = time.time()
            target_faces = self.face_analyzer.get(target_image)
            detect_time = time.time() - detect_start
            
            if not target_faces:
                error_msg = "No face found"
                print(f"Warning: {error_msg} in {filename}")
                if progress_callback:
                    progress_callback(False, filename, None, None, error_msg)
                return {'success': False, 'filename': filename, 'error': error_msg}
            
            # Swap faces with error handling
            swap_start = time.time()
            output_image = target_image.copy()
            
            for face in target_faces:
                output_image = self.face_swapper.get(output_image, face, src_face, paste_back=True)
            
            swap_time = time.time() - swap_start
            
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
