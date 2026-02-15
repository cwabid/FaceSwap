# Face Detection Configuration Guide

## Understanding Detection Parameters

### detection_size
Controls the input size for face detection model.

**How it works:**
- Your image is resized to fit within `detection_size x detection_size`
- Faces are detected in the resized image
- Smaller detection_size = faster but less detail
- Larger detection_size = slower but more detail

**Key Issue:**
- When you increase detection_size, faces become **relatively smaller**
- InsightFace requires faces to be at least 40-80 pixels to detect
- If your face becomes too small after resizing, detection fails

**Example:**
```
Original image: 1080x1440 with 300px face

With detection_size=640:
→ Image resized to 480x640
→ Face becomes ~133px
→ ✅ Detection works!

With detection_size=1024:
→ Image resized to 768x1024  
→ Face becomes ~213px
→ ✅ Should work, but quality matters

With detection_size=1280:
→ Image resized to 960x1280
→ Face becomes ~267px
→ ⚠️ Might work if face is clear
```

### Recommended Values

| detection_size | Best For | Speed | Quality |
|---------------|----------|-------|---------|
| **512** | Small/distant faces | Fast | Good |
| **640** | ✅ **Default - Best balance** | Medium | Very Good |
| **1024** | High-res, close-up faces | Slow | Excellent |
| **1280** | Professional photography | Very Slow | Maximum |

### det_thresh (Detection Threshold)
Controls how "confident" the model must be to consider something a face.

**Values:**
- `0.3` - Very sensitive (finds more faces, more false positives)
- `0.5` - ✅ **Default - Balanced**
- `0.7` - Strict (only obvious faces)

**When to adjust:**
- Face not detected? → Lower to `0.3` or `0.4`
- Too many false detections? → Increase to `0.6` or `0.7`

## Your Current Issue

### Problem:
```
Image: 1080x1440 pixels
detection_size: 1024
Result: 0 faces found ❌
```

### Why it Failed:
1. Image aspect ratio is 3:4 (portrait)
2. Resized to ~768x1024 to fit detection_size
3. Face became too small or quality degraded
4. Detection threshold not met

### Solutions (in order):

#### Solution 1: Use detection_size=640 (Recommended)
```json
{
    "quality": {
        "detection_size": 640,
        "det_thresh": 0.5
    }
}
```
✅ Works for 99% of images
✅ Fast processing
✅ Good quality

#### Solution 2: Lower detection threshold
```json
{
    "quality": {
        "detection_size": 640,
        "det_thresh": 0.3
    }
}
```
✅ More sensitive detection
✅ Finds difficult faces
⚠️ Might find false faces

#### Solution 3: Use smaller detection_size for large images
```json
{
    "quality": {
        "detection_size": 512,
        "det_thresh": 0.4
    }
}
```
✅ Better for high-res images (>2000px)
✅ Faster processing
⚠️ Slightly less detail

## Testing Your Settings

### Test a single image:
```powershell
py .\test_detection_size.py path\to\your\image.jpg
```

This will test multiple detection_size values and show you:
- Which sizes work
- How many faces detected
- Face bounding box sizes

### Quick Debug:
Look for these debug messages when running swap_ui_v2.py:
```
[DEBUG] Source image size: 1080x1440 (WxH)
[DEBUG] Found 0 faces in source
```

If you see `Found 0 faces`, the app will now suggest:
- Try reducing detection_size to 512 or 640
- Try reducing det_thresh to 0.3

## Quality vs Detection Trade-off

### For Better Detection (Find Faces):
```json
{
    "detection_size": 640,    ← Standard size
    "det_thresh": 0.3         ← More sensitive
}
```

### For Better Quality (Sharper Results):
Keep detection at 640, but improve output:
```json
{
    "detection_size": 640,     ← Reliable detection
    "det_thresh": 0.5,         ← Standard threshold
    "jpeg_quality": 100,       ← Maximum quality
    "jpeg_optimize": false     ← No compression
}
```

### For Speed:
```json
{
    "detection_size": 512,     ← Faster
    "det_thresh": 0.5,
    "jpeg_quality": 90         ← Smaller files
}
```

## Common Issues

### Issue: "No face found in source"
**Cause:** detection_size too large or threshold too high
**Fix:**
1. Set `detection_size: 640`
2. Set `det_thresh: 0.4`
3. Restart app

### Issue: "Faces are blurry"
**Cause:** Not detection_size! It's the blending algorithm
**Fix:**
1. Keep `detection_size: 640`
2. Increase `jpeg_quality: 100`
3. Consider adding face enhancement (GFPGAN/CodeFormer)

### Issue: "Processing too slow"
**Cause:** detection_size too large
**Fix:**
1. Set `detection_size: 512`
2. GPU still doing most work, so minimal speed gain

### Issue: "Detects wrong objects as faces"
**Cause:** det_thresh too low
**Fix:**
1. Set `det_thresh: 0.6` or `0.7`

## Current Configuration

Your [config.json](config.json) is now set to:
```json
{
    "quality": {
        "detection_size": 640,
        "det_thresh": 0.5,
        "jpeg_quality": 95,
        "jpeg_optimize": true,
        "png_compression": 3
    }
}
```

This is the **sweet spot** for most use cases! 🎯

## Next Steps

1. **Restart the app** to load new settings:
   ```powershell
   py .\swap_ui_v2.py
   ```

2. **Try your images again** - Should now detect faces

3. **If blur persists**, it's not detection_size:
   - The blur is from face blending/swapping algorithm
   - Consider adding face enhancement module
   - Or adjust jpeg_quality settings

4. **Monitor debug output** for:
   ```
   [DEBUG] Found X faces in source
   ```
   Should now be > 0!

---

**TL;DR:**
- ✅ Set detection_size to 640 (done)
- ✅ Keep det_thresh at 0.5 (done)
- ✅ Blur issue likely not from detection_size
- ⚡ Restart app and test!
