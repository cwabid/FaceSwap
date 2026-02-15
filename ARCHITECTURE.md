# Modular Architecture Documentation

## Overview

The Face Swap application has been refactored into a **modular, scalable architecture** with clear separation of concerns. Each component has a single responsibility, making the code easier to maintain, test, and extend.

---

## 📁 Project Structure

```
faceswap-test/
│
├── core/                          # Core business logic (new!)
│   ├── __init__.py               # Package initialization
│   ├── config.py                 # Configuration management
│   ├── path_setup.py             # NVIDIA CUDA path configuration
│   ├── image_utils.py            # Image processing utilities
│   ├── resource_monitor.py       # Performance tracking
│   ├── models.py                 # AI model management
│   └── face_processor.py         # Face swapping logic
│
├── swap_ui_v2.py                 # Main UI application (refactored)
├── swap_ui.py                    # Original monolithic version (backup)
├── config.json                   # Configuration file
│
└── Documentation/
    ├── README.md                 # Main documentation
    ├── RESOURCE_MONITORING.md    # Performance tracking guide
    └── ARCHITECTURE.md           # This file
```

---

## 🏗️ Architecture Design

### Layered Architecture

```
┌─────────────────────────────────────────────┐
│         UI Layer (swap_ui_v2.py)            │  ← User Interface
│  - Tkinter GUI                              │
│  - Event handling                           │
│  - User interactions                        │
└─────────────────┬───────────────────────────┘
                  │
┌─────────────────┴───────────────────────────┐
│         Business Logic Layer (core/)        │  ← Core Components
│  - FaceProcessor: Face swapping logic       │
│  - ModelManager: AI model management        │
│  - ResourceMonitor: Performance tracking    │
└─────────────────┬───────────────────────────┘
                  │
┌─────────────────┴───────────────────────────┐
│         Utility Layer (core/)               │  ← Helper Functions
│  - Config: Configuration management         │
│  - ImageUtils: Image processing             │
│  - PathSetup: Environment configuration     │
└─────────────────────────────────────────────┘
```

---

## 📦 Core Modules

### 1. `core/config.py` - Configuration Management

**Purpose:** Centralized configuration loading and access

**Key Features:**
- Loads settings from `config.json`
- Provides default values if config is missing
- Nested key access with `get()` method
- Reload configuration on-the-fly

**Usage:**
```python
from core import Config

config = Config()
gpu_enabled = config.get('gpu', 'enabled')
detection_size = config.get('quality', 'detection_size')
```

**Benefits:**
- ✅ Single source of truth for settings
- ✅ Easy to access anywhere in code
- ✅ Type-safe configuration access
- ✅ Graceful fallback to defaults

---

### 2. `core/path_setup.py` - NVIDIA Path Configuration

**Purpose:** Automatically configure NVIDIA CUDA libraries

**Key Features:**
- Adds cuDNN and cuBLAS to system PATH
- Must be called before importing AI libraries
- Prevents GPU DLL errors
- Provides visual feedback

**Usage:**
```python
from core import setup_nvidia_paths

# Call BEFORE importing insightface/onnxruntime
setup_nvidia_paths()
```

**Benefits:**
- ✅ No more manual PATH configuration
- ✅ No PowerShell script needed
- ✅ Automatic GPU setup
- ✅ Works across different environments

---

### 3. `core/image_utils.py` - Image Processing

**Purpose:** Image reading, saving, and manipulation utilities

**Key Functions:**
- `read_image_unicode()` - Read images with Unicode/emoji filenames
- `save_image_high_quality()` - Save with quality settings from config
- `resize_image_for_display()` - Resize for UI display
- `pil_to_cv2()` - Convert between PIL and OpenCV formats

**Usage:**
```python
from core import read_image_unicode, save_image_high_quality

# Read with Unicode support
image = read_image_unicode("photo_😅.jpg")

# Save with config quality
save_image_high_quality(image, "output.jpg", config)
```

**Benefits:**
- ✅ Handles Unicode filenames
- ✅ Consistent quality settings
- ✅ Format conversion utilities
- ✅ Reusable across application

---

### 4. `core/resource_monitor.py` - Performance Tracking

**Purpose:** Track and report resource usage statistics

**Key Features:**
- Start/stop timing for each image
- Memory usage tracking
- Comprehensive performance reports
- Configurable verbosity

**Usage:**
```python
from core import ResourceMonitor

monitor = ResourceMonitor()

# Start tracking
tracking = monitor.start_tracking()

# ... process image ...

# Record stats
stats = monitor.record_stats(
    tracking, filename, detect_time, 
    swap_time, faces_detected, resolution
)

# Print summary
monitor.print_summary(total_images, skipped_count)
```

**Benefits:**
- ✅ Detailed performance insights
- ✅ Per-image statistics
- ✅ Optimization recommendations
- ✅ GPU usage tracking

---

### 5. `core/models.py` - AI Model Management

**Purpose:** Load and configure AI models for face detection and swapping

**Key Features:**
- GPU/CPU provider configuration
- Model loading with error handling
- Status callbacks for UI updates
- Memory limit management

**Usage:**
```python
from core import ModelManager

model_manager = ModelManager(config)

def status_callback(message):
    print(message)

analyzer, swapper = model_manager.load_models(status_callback)
```

**Benefits:**
- ✅ Centralized model management
- ✅ GPU configuration in one place
- ✅ Graceful error handling
- ✅ Easy to extend with new models

---

### 6. `core/face_processor.py` - Face Swapping Logic

**Purpose:** Core business logic for face detection and swapping

**Key Features:**
- Batch processing support
- Per-image error handling
- Progress callbacks for UI
- Detailed error messages

**Usage:**
```python
from core import FaceProcessor

processor = FaceProcessor(model_manager, resource_monitor)

def progress_callback(success, filename, image, stats, error_msg):
    if success:
        # Display result
        show_result(image, filename, stats)

results = processor.process_batch(
    source_path,
    target_paths,
    progress_callback
)
```

**Benefits:**
- ✅ Robust error handling
- ✅ Continues on errors
- ✅ Clear progress reporting
- ✅ Helpful error messages

---

## 🔄 Data Flow

### Processing Flow

```
1. User uploads images
        ↓
2. UI calls FaceProcessor.process_batch()
        ↓
3. FaceProcessor uses ModelManager for AI models
        ↓
4. FaceProcessor uses ImageUtils to read images
        ↓
5. Face detection → Face swapping → Error handling
        ↓
6. ResourceMonitor tracks performance
        ↓
7. Progress callbacks update UI
        ↓
8. Results displayed in UI
        ↓
9. ResourceMonitor prints summary
```

### Component Interactions

```
┌──────────────┐
│   swap_ui    │
└──────┬───────┘
       │ uses
       ├──────────────────────────────┐
       │                              │
       ▼                              ▼
┌──────────────┐              ┌──────────────┐
│FaceProcessor │◄─────uses────│ ModelManager │
└──────┬───────┘              └──────┬───────┘
       │ uses                        │ uses
       │                             │
       ▼                             ▼
┌──────────────┐              ┌──────────────┐
│ ImageUtils   │              │   Config     │
└──────────────┘              └──────────────┘
       ▲
       │ uses
       │
┌──────┴───────┐
│ResourceMonitor│
└──────────────┘
```

---

## 🎯 Benefits of Modular Design

### 1. **Separation of Concerns**
- Each module has ONE responsibility
- Easy to understand what each file does
- Changes in one module don't affect others

### 2. **Testability**
- Each module can be tested independently
- Mock dependencies for unit tests
- Easy to write test cases

### 3. **Maintainability**
- Bug fixes are isolated to specific modules
- Easy to find where to make changes
- Clear code organization

### 4. **Scalability**
- Easy to add new features
- Can replace modules without touching others
- Supports future enhancements

### 5. **Reusability**
- Core modules can be used in other projects
- Common utilities centralized
- No code duplication

---

## 🔮 Future Enhancements

### Easy to Add:

1. **Video Processing** - New `core/video_processor.py`
2. **Multiple Source Support** - Modify `FaceProcessor`
3. **Cloud Storage** - New `core/cloud_storage.py`
4. **Database Integration** - New `core/database.py`
5. **REST API** - New `api/` folder with endpoints
6. **CLI Interface** - New `cli.py` using core modules
7. **Batch Scheduling** - New `core/scheduler.py`
8. **Plugin System** - New `plugins/` folder

### Example: Adding Video Support

```python
# New file: core/video_processor.py
from core import FaceProcessor, read_image_unicode
import cv2

class VideoProcessor:
    def __init__(self, face_processor):
        self.face_processor = face_processor
    
    def process_video(self, source_path, video_path, output_path):
        # Extract frames
        # Process each frame with face_processor
        # Reassemble video
        pass
```

---

## 📝 Code Conventions

### Module Guidelines:

1. **One class per file** (except utilities)
2. **Descriptive names** that explain purpose
3. **Docstrings** for all public methods
4. **Type hints** where beneficial
5. **Error handling** with helpful messages

### Naming Conventions:

- **Files:** `snake_case.py`
- **Classes:** `PascalCase`
- **Functions/Methods:** `snake_case()`
- **Constants:** `UPPER_CASE`
- **Private methods:** `_leading_underscore()`

---

## 🧪 Testing Strategy

### Unit Tests (Future):

```python
tests/
├── test_config.py              # Test Config class
├── test_image_utils.py         # Test image functions
├── test_resource_monitor.py    # Test monitoring
├── test_models.py              # Test model loading
└── test_face_processor.py      # Test face swapping
```

### Integration Tests:

- Test UI → FaceProcessor interaction
- Test FaceProcessor → ModelManager interaction
- End-to-end batch processing tests

---

## 🚀 Migration Guide

### For Developers:

**Old (Monolithic):**
```python
# Everything in one file
class FaceSwapUI:
    def load_models(self):
        # 100 lines of code
    
    def process_image(self):
        # 200 lines of code
    
    # ... 800+ lines total
```

**New (Modular):**
```python
# Organized into modules
from core import ModelManager, FaceProcessor

class FaceSwapUI:
    def __init__(self):
        self.model_manager = ModelManager(config)
        self.face_processor = FaceProcessor(...)
    
    # UI code only - 50 lines
```

### Running the New Version:

```powershell
# Same command, new architecture!
.\env\Scripts\Activate.ps1
py .\swap_ui_v2.py
```

---

## 📊 Comparison

| Aspect | Old (Monolithic) | New (Modular) |
|--------|------------------|---------------|
| **Lines per file** | 800+ | 100-300 |
| **Testability** | Difficult | Easy |
| **Maintainability** | Hard to navigate | Clear structure |
| **Reusability** | Copy-paste | Import modules |
| **Scalability** | Limited | Highly scalable |
| **Debugging** | Hard to isolate | Easy to isolate |
| **Team collaboration** | Merge conflicts | Clean boundaries |

---

## 🛠️ Development Workflow

### Adding a New Feature:

1. **Identify which module** it belongs to
2. **Create new function/class** in appropriate module
3. **Write tests** for new functionality
4. **Update UI** to use new feature
5. **Update documentation**

### Example: Adding Face Filter

```python
# 1. Add to core/face_processor.py
def apply_filter(self, image, filter_type):
    # Filter logic
    pass

# 2. Add to swap_ui_v2.py
def apply_filter_button_click(self):
    filtered = self.face_processor.apply_filter(
        self.current_image, 
        self.selected_filter
    )
    self.display_result(filtered)
```

---

## 📚 Additional Resources

- **Code Comments:** Each module has detailed docstrings
- **README.md:** User-facing documentation  
- **RESOURCE_MONITORING.md:** Performance tracking guide
- **TROUBLESHOOTING.md:** Common issues and solutions

---

## ✅ Quick Start Checklist

- [ ] Read this architecture document
- [ ] Explore `core/` folder structure
- [ ] Run `py swap_ui_v2.py` to test
- [ ] Check console for modular initialization messages
- [ ] Process a batch to see new structure in action

---

**The modular architecture makes the codebase professional, scalable, and maintainable!** 🚀

Future you (and your team) will thank you for this clean structure!
