"""
Configuration management for Face Swap Application
Handles loading and accessing settings from config.json
"""
import json
import os

class Config:
    """Load and manage configuration from config.json"""
    
    def __init__(self, config_file='config.json'):
        print(f"[DEBUG] Config.__init__() - Loading config from: {config_file}")
        self.config_file = config_file
        self.config = self.load_config()
    
    def load_config(self):
        """Load configuration from JSON file"""
        print(f"[DEBUG] Config.load_config() - Reading config file")
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    return json.load(f)
            else:
                print(f"Warning: {self.config_file} not found. Using default settings.")
                return self.get_defaults()
        except json.JSONDecodeError as e:
            print(f"Error parsing {self.config_file}: {e}")
            print("Using default settings.")
            return self.get_defaults()
        except Exception as e:
            print(f"Error loading config: {e}")
            return self.get_defaults()
    
    def get_defaults(self):
        """Return default configuration if config file is missing"""
        return {
            "gpu": {
                "enabled": True,
                "memory_limit_percent": 80,
                "total_gpu_memory_gb": 8,
                "device_id": 0
            },
            "quality": {
                "detection_size": "auto",
                "detection_size_min": 512,
                "detection_size_max": 1280,
                "det_thresh": 0.5,
                "face_enhancement": False,
                "jpeg_quality": 100,
                "jpeg_subsampling": 0,
                "jpeg_optimize": True,
                "png_compression": 3
            },
            "monitoring": {
                "show_per_image_stats": True,
                "show_detailed_breakdown": True,
                "print_summary": True
            },
            "ui": {
                "window_width": 1400,
                "window_height": 950,
                "source_canvas_width": 300,
                "source_canvas_height": 300,
                "target_canvas_width": 225,
                "target_canvas_height": 400,
                "target_thumbnail_width": 135,
                "target_thumbnail_height": 240,
                "result_thumbnail_width": 225,
                "result_thumbnail_height": 400
            },
            "model": {
                "name": "buffalo_l",
                "swapper_model": "inswapper_128.onnx"
            }
        }
    
    def get(self, *keys):
        """Get nested config value by keys
        
        Example:
            config.get('gpu', 'enabled') -> True
            config.get('quality', 'detection_size') -> 640
        """
        value = self.config
        for key in keys:
            if isinstance(value, dict):
                value = value.get(key, None)
            else:
                return None
            if value is None:
                return None
        return value
    
    def reload(self):
        """Reload configuration from file"""
        self.config = self.load_config()
        return self.config
