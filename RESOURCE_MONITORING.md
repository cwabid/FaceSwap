# Resource Monitoring & Performance Tracking

## What's New?

Your face swap app now includes:
1. **Auto-fixed GPU setup** - No more PowerShell scripts needed!
2. **Per-image performance tracking** - See stats for each processed image
3. **Detailed resource summary** - Comprehensive performance report after batch completion

---

## 🚀 Quick Start (No More Scripts!)

Just run the app normally:

```powershell
cd "E:\WORK\CLIENTS\Dalton Hewitt\FaceSwap\faceswap-test"
.\env\Scripts\Activate.ps1
py .\swap_ui.py
```

**The app now automatically:**
- ✅ Adds NVIDIA CUDA libraries to PATH
- ✅ Configures GPU acceleration
- ✅ Tracks resource usage per image
- ✅ Shows performance stats

---

## 📊 What You'll See

### 1. Per-Image Stats (In UI)

Each result now shows:
- **⏱️ Processing Time** - Total time to process this image
- **👤 Faces Detected** - Number of faces found and swapped
- **📏 Resolution** - Image dimensions
- **Detailed Breakdown** - Detection time vs swap time

Example:
```
✓ photo1.jpg
⏱️ 2.45s | 👤 2 faces | 📏 1920x1080
Detection: 0.32s | Swap: 1.89s
```

### 2. Summary Statistics (In Console)

After batch completion, you'll see:

```
======================================================================
📊 RESOURCE USAGE SUMMARY
======================================================================

⏱️  TIMING STATISTICS:
   Total Processing Time:  12.34s
   Images Processed:       5
   Average per Image:      2.47s
   Fastest Image:          2.12s
   Slowest Image:          3.01s

⚡ TIME BREAKDOWN:
   Face Detection:  1.85s (15.0%)
   Face Swapping:   9.12s (73.9%)
   Other (I/O):     1.37s (11.1%)

👤 FACE DETECTION:
   Total Faces Swapped:  8
   Average per Image:    1.6

💡 PERFORMANCE TIPS:
   ✓ Good! GPU acceleration is active

======================================================================
✅ Batch processing completed at 15:30:45
======================================================================
```

---

## ⚙️ Configuration

Edit [config.json](config.json) to control monitoring:

```json
"monitoring": {
    "show_per_image_stats": true,      // Show stats under each result image
    "show_detailed_breakdown": true,   // Show detection/swap time split
    "print_summary": true              // Print summary to console after batch
}
```

**To disable stats display:**
```json
"monitoring": {
    "show_per_image_stats": false,
    "show_detailed_breakdown": false,
    "print_summary": true  // Keep summary for performance analysis
}
```

---

## 🎯 How to Optimize Performance

### If Average Time > 5 seconds per image:

**Problem:** GPU not being used (CPU mode)

**Check:**
1. Look for `CUDAExecutionProvider` in startup messages
2. If you see `CPUExecutionProvider` only, GPU failed to initialize

**Fix:**
- Verify CUDA 12.6 installed: `nvcc --version`
- Check cuDNN installed: `pip list | findstr cudnn`
- Restart PowerShell after CUDA installation

### If Average Time 2-5 seconds:

**✓ Perfect!** GPU is working well.

**To speed up more:**
1. Lower detection size (finds faces faster, slightly less accurate):
   ```json
   "detection_size": 480  // From 640 or 1080
   ```

2. Reduce GPU memory limit if crashes occur:
   ```json
   "memory_limit_percent": 60  // From 80
   ```

### If you want MAXIMUM QUALITY:

```json
{
    "quality": {
        "detection_size": 1024,    // Higher = better face detection
        "jpeg_quality": 98,         // Higher = better output quality
        "jpeg_optimize": true,
        "png_compression": 1        // Lower = less compression
    },
    "gpu": {
        "memory_limit_percent": 90  // Use more GPU if no crashes
    }
}
```

**Trade-off:** Slower processing, but best quality!

### If you want MAXIMUM SPEED:

```json
{
    "quality": {
        "detection_size": 480,     // Lower = faster detection
        "jpeg_quality": 85,         // Lower = faster saving
        "jpeg_optimize": false
    }
}
```

**Trade-off:** Faster processing, slightly lower quality!

---

## 📈 Understanding the Stats

### Processing Time Breakdown:

```
Total Time = Detection + Swapping + I/O
```

- **Detection (15-25%)** - Finding faces in the image
  - *To speed up:* Lower `detection_size`
  
- **Swapping (70-80%)** - AI model generating swapped faces
  - *To speed up:* Use GPU (should already be enabled)
  
- **I/O (5-15%)** - Reading/writing files
  - *To speed up:* Use SSD, process from local disk not network

### Typical Performance:

| Hardware | Detection Size | Avg Time | Quality |
|----------|----------------|----------|---------|
| CPU (i7) | 640 | 30-45s | Good |
| GPU (RTX 2060) | 640 | 3-5s | Good |
| GPU (RTX 3070) | 640 | 2-3s | Good |
| GPU (RTX 3070) | 1024 | 4-6s | Excellent |
| GPU (RTX 4090) | 1024 | 2-3s | Excellent |

---

## 🔍 Troubleshooting

### Stats not showing?

Check config:
```json
"monitoring": {
    "show_per_image_stats": true
}
```

### No summary printed?

- Check console/terminal output (not just UI)
- Ensure batch completed successfully
- Check config: `"print_summary": true`

### GPU still not working?

Run these checks:

```powershell
# 1. Check CUDA version
nvcc --version  # Should show 12.6

# 2. Check cuDNN installed
pip list | findstr cudnn  # Should show nvidia-cudnn-cu12

# 3. Check onnxruntime-gpu
pip list | findstr onnxruntime  # Should show onnxruntime-gpu

# 4. Run the app and look for this line:
# Good: Applied providers: ['CUDAExecutionProvider']
# Bad:  Applied providers: ['CPUExecutionProvider']
```

---

## 💾 Install psutil for Enhanced Monitoring (Optional)

For more detailed system stats:

```powershell
pip install psutil gputil
```

**Adds:**
- CPU usage per image
- RAM usage tracking
- GPU memory utilization
- GPU temperature (if supported)

---

## 📝 Sample Workflow

1. **Start app:**
   ```powershell
   .\env\Scripts\Activate.ps1
   py .\swap_ui.py
   ```

2. **Verify GPU:**
   Look for `CUDAExecutionProvider` in console output

3. **Process batch:**
   - Upload source
   - Add target images (10-20 images)
   - Click "Start Batch Face Swap"

4. **Monitor progress:**
   - Watch per-image stats appear under each result
   - Check progress bar (Completed: 5/10)

5. **Review summary:**
   - Check console for detailed breakdown
   - Note average time per image
   - Adjust config if needed

6. **Save results:**
   - "Save This Image" for individual
   - "Save All Results" for batch

---

## 🎛️ Recommended Configurations

### Balanced (Default):
```json
{
    "gpu": {"memory_limit_percent": 80},
    "quality": {"detection_size": 640, "jpeg_quality": 95}
}
```
**Best for:** Most users, good speed + quality balance

### Quality Focus:
```json
{
    "gpu": {"memory_limit_percent": 90},
    "quality": {"detection_size": 1024, "jpeg_quality": 98}
}
```
**Best for:** Professional work, social media content

### Speed Focus:
```json
{
    "gpu": {"memory_limit_percent": 70},
    "quality": {"detection_size": 480, "jpeg_quality": 90}
}
```
**Best for:** Testing, preview, large batches

---

## Key Improvements

### Before:
- ❌ Had to run PowerShell script every time
- ❌ No performance feedback
- ❌ Couldn't optimize settings

### After:
- ✅ Auto-configures NVIDIA libraries
- ✅ Per-image performance stats
- ✅ Detailed breakdown (detection/swap/I/O)
- ✅ Performance tips and optimization hints
- ✅ Configurable stats display

---

## Questions?

Check:
- [README.md](README.md) - Full documentation
- [CONFIG_README.md](CONFIG_README.md) - Configuration guide
- Console output - Real-time stats and errors

Enjoy your optimized face swap workflow! 🚀
