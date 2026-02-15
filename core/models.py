"""
AI Model management
Handles loading and configuration of face analysis and face swapping models
"""
import warnings
from insightface.app import FaceAnalysis
from insightface.model_zoo import get_model

# Suppress deprecation warnings
warnings.filterwarnings('ignore', category=FutureWarning, module='insightface')

class ModelManager:
    """Manage AI models for face detection and swapping"""
    
    def __init__(self, config):
        self.config = config
        self.face_analyzer = None
        self.face_swapper = None
        self.loaded = False
    
    def load_models(self, status_callback=None):
        """
        Load face analysis and face swapping models.
        
        Args:
            status_callback: Optional callback function(message) to report progress
            
        Returns:
            tuple: (face_analyzer, face_swapper) or (None, None) on error
        """
        try:
            # Configure GPU/CPU providers
            providers = self._get_providers()
            
            # Load face analysis model
            if status_callback:
                status_callback("Loading face analysis model...")
            
            model_name = self.config.get('model', 'name')
            detection_size = self.config.get('quality', 'detection_size')
            
            self.face_analyzer = FaceAnalysis(name=model_name, providers=providers)
            self.face_analyzer.prepare(ctx_id=0, det_size=(detection_size, detection_size))
            
            # Load face swapper model
            if status_callback:
                status_callback("Loading face swapper model...")
            
            swapper_model = self.config.get('model', 'swapper_model')
            self.face_swapper = get_model(swapper_model, download=True, providers=providers)
            
            self.loaded = True
            
            if status_callback:
                status_callback("Models loaded successfully!")
            
            return self.face_analyzer, self.face_swapper
            
        except Exception as e:
            error_msg = f"Error loading models: {str(e)}"
            if status_callback:
                status_callback(error_msg)
            print(error_msg)
            return None, None
    
    def _get_providers(self):
        """
        Get ONNX Runtime execution providers based on config.
        
        Returns:
            list: List of providers in priority order
        """
        if self.config.get('gpu', 'enabled'):
            # GPU configuration
            gpu_mem_limit_percent = self.config.get('gpu', 'memory_limit_percent') / 100
            gpu_total_memory_gb = self.config.get('gpu', 'total_gpu_memory_gb')
            device_id = self.config.get('gpu', 'device_id')
            
            cuda_options = {
                'device_id': device_id,
                'gpu_mem_limit': int(gpu_mem_limit_percent * 1024 * 1024 * 1024 * gpu_total_memory_gb)
            }
            
            return [
                ('CUDAExecutionProvider', cuda_options),
                'CPUExecutionProvider'  # Fallback to CPU
            ]
        else:
            # CPU only
            return ['CPUExecutionProvider']
    
    def is_loaded(self):
        """Check if models are loaded"""
        return self.loaded
    
    def get_analyzer(self):
        """Get face analyzer instance"""
        return self.face_analyzer
    
    def get_swapper(self):
        """Get face swapper instance"""
        return self.face_swapper
