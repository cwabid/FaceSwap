# Face Swap Configuration Guide

## config.json

This file contains all the configurable parameters for the Face Swap application.

### GPU Settings
```json
"gpu": {
  "enabled": true,              // Set to false to use CPU only
  "memory_limit_percent": 80,   // Use 80% of GPU memory (prevents crashes)
  "total_gpu_memory_gb": 8,     // Your GPU's total memory in GB
  "device_id": 0                // GPU device ID (0 for first GPU)
}
```

### Quality Settings
```json
"quality": {
  "detection_size": 640,        // Face detection resolution (higher = better quality, slower)
  "jpeg_quality": 95,           // JPEG output quality (0-100, 95 recommended)
  "jpeg_optimize": true,        // Enable JPEG optimization
  "png_compression": 3          // PNG compression level (0-9, 3 is balanced)
}
```

### UI Settings
```json
"ui": {
  "window_width": 1400,         // Main window width
  "window_height": 950,         // Main window height
  "source_canvas_width": 300,   // Source image preview size
  "source_canvas_height": 300,
  "target_canvas_width": 225,   // Target images panel width (9:16 ratio)
  "target_canvas_height": 400,  // Target images panel height
  "target_thumbnail_width": 135, // Target thumbnail size
  "target_thumbnail_height": 240,
  "result_thumbnail_width": 225, // Result preview size
  "result_thumbnail_height": 400
}
```

### Model Settings
```json
"model": {
  "name": "buffalo_l",          // Face analysis model name
  "swapper_model": "inswapper_128.onnx" // Face swapper model file
}
```

## How to Use

1. Edit `config.json` to change any settings
2. Save the file
3. Restart the application for changes to take effect

## Common Adjustments

### To reduce GPU usage (if getting crashes):
- Change `memory_limit_percent` to 60 or 70

### To improve quality (slower):
- Increase `detection_size` to 1024
- Set `jpeg_quality` to 98 or 100

### To improve speed (lower quality):
- Decrease `detection_size` to 320 or 480
- Set `jpeg_quality` to 85 or 90

### To disable GPU (use CPU only):
- Set `enabled` to false in the GPU section

### For different aspect ratios:
- Adjust the width/height values in the UI section
- Maintain the same aspect ratio for consistent display
