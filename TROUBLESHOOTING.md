# Common Errors & Solutions

## Broadcast Shape Error

### Error Message:
```
Error: operands could not be broadcast together with shapes (8978,) (9248,)
```

### What it means:
The face swapping model couldn't align the source face with the target face due to geometry mismatch. This is **normal** and happens with certain images.

### Common Causes:
1. **Extreme Face Angles** - Profile shots (side view) or faces at sharp angles
2. **Face Occlusions** - Hands, objects, or hair covering parts of the face
3. **Poor Face Quality** - Very blurry, pixelated, or low-resolution faces
4. **Unusual Face Geometry** - Unusual expressions, extreme close-ups, or distorted faces

### Solution:
✅ **The app now automatically skips problematic images and continues!**

You'll see:
```
⚠️  Error swapping faces in problematic_image.jpg: ...
   → Face alignment mismatch (common with extreme angles/occlusions)
   ⏭️  Skipping this image and continuing...
```

### Tips to Reduce Skipped Images:

1. **Use frontal or semi-frontal faces** in target images
   - ✅ Good: Front view, slight angle (up to 45°)
   - ❌ Avoid: Complete profile shots (90° side view)

2. **Ensure faces are clearly visible**
   - ✅ Good: Clear, unobstructed face
   - ❌ Avoid: Hands on face, sunglasses, masks

3. **Use decent quality images**
   - ✅ Good: Sharp, well-lit images
   - ❌ Avoid: Very blurry or dark images

4. **Try different source faces**
   - Sometimes the source-target combination just doesn't work
   - Try a different source image with similar angle/pose

---

## GPU Not Working (Still Using CPU)

### Symptoms:
```
Applied providers: ['CPUExecutionProvider']
Processing is very slow (30-60s per image)
```

### Check GPU Status:

```powershell
# 1. Check CUDA installed
nvcc --version
# Should show: release 12.6

# 2. Check cuDNN installed
pip list | findstr cudnn
# Should show: nvidia-cudnn-cu12

# 3. Check onnxruntime-gpu
pip list | findstr onnxruntime
# Should show: onnxruntime-gpu (NOT just onnxruntime)
```

### Solutions:

**If nvcc not found:**
```
Install CUDA 12.6 from:
https://developer.nvidia.com/cuda-12-6-0-download-archive
Then restart computer
```

**If cuDNN missing:**
```powershell
pip install nvidia-cudnn-cu12
```

**If wrong onnxruntime:**
```powershell
pip uninstall onnxruntime onnxruntime-gpu
pip install onnxruntime-gpu
```

**After fixes:**
- Close all PowerShell windows
- Open new PowerShell
- Run app again
- Look for: `Applied providers: ['CUDAExecutionProvider']`

---

## No Face Found

### Error:
```
Warning: No face found in image.jpg, skipping...
```

### Causes & Solutions:

**1. Face too small**
- Increase detection size in config.json:
  ```json
  "detection_size": 1024  // From 640
  ```

**2. Face at extreme angle**
- Use more frontal images
- Detection works best with faces looking at camera

**3. Face partially hidden**
- Ensure face is clearly visible
- Remove obstructions

**4. Image corrupted**
- Try re-saving image
- Convert to JPG/PNG
- Check file isn't damaged

---

## Out of Memory (GPU)

### Error:
```
CUDA out of memory
```

### Solutions:

**1. Reduce GPU memory limit:**
```json
"gpu": {
    "memory_limit_percent": 60  // Lower from 80
}
```

**2. Lower detection size:**
```json
"quality": {
    "detection_size": 480  // Lower from 640
}
```

**3. Process smaller batches:**
- Upload 5-10 images at a time instead of 50

**4. Close other GPU apps:**
- Close games, video editors, Chrome with hardware acceleration

---

## Slow Processing (Even with GPU)

### If avg time > 5s per image:

**1. Verify GPU is active:**
- Check for `CUDAExecutionProvider` at startup
- If only `CPUExecutionProvider`, GPU isn't working

**2. Check GPU usage:**
- Open Task Manager → Performance → GPU
- Should show 50-90% usage when processing
- If low (<10%), GPU isn't being used

**3. Update drivers:**
- Download latest NVIDIA drivers
- Restart after installation

---

## Unicode Filename Errors

### Error:
```
Cannot read image: emoji_😅.jpg
```

### Solution:
✅ **Already fixed!** App now handles emoji filenames.

If still having issues:
- Rename files to remove special characters
- Use only letters, numbers, underscores: `photo_1.jpg`

---

## Module Not Found

### Error:
```
ModuleNotFoundError: No module named 'insightface'
```

### Solution:

**Make sure environment is activated:**
```powershell
cd "E:\WORK\CLIENTS\Dalton Hewitt\FaceSwap\faceswap-test"
.\env\Scripts\Activate.ps1
# Should see (env) in prompt
```

**Then reinstall:**
```powershell
pip install insightface opencv-python Pillow numpy onnxruntime-gpu nvidia-cudnn-cu12
```

---

## Image Saving Fails

### Error:
```
Failed to save image: Permission denied
```

### Solutions:

1. **Choose different save location** - Not system folders
2. **Close image if open** - Close the file in preview/viewer
3. **Check disk space** - Ensure enough free space
4. **Use different filename** - Avoid special characters

---

## Performance Not Improving

### Expected Performance:

| Setup | Time per Image |
|-------|---------------|
| CPU only | 30-60s |
| GPU (old) | 5-10s |
| GPU (RTX 2060+) | 2-5s |
| GPU (RTX 3070+) | 1-3s |

### If not seeing improvement:

1. **Verify GPU specs:**
   ```powershell
   nvidia-smi
   # Check GPU model and memory
   ```

2. **Check config:**
   ```json
   "gpu": {"enabled": true}  // Must be true
   ```

3. **Monitor GPU during processing:**
   - Task Manager → Performance → GPU
   - Should show high usage when processing

---

## Best Practices

### For Maximum Success Rate:

1. ✅ Use clear, frontal face images
2. ✅ Ensure good lighting
3. ✅ Use high resolution (at least 720p)
4. ✅ Avoid extreme angles/occlusions
5. ✅ Process similar poses together

### For Maximum Speed:

```json
{
    "gpu": {"enabled": true, "memory_limit_percent": 80},
    "quality": {"detection_size": 480}
}
```

### For Maximum Quality:

```json
{
    "gpu": {"enabled": true, "memory_limit_percent": 90},
    "quality": {"detection_size": 1024, "jpeg_quality": 98}
}
```

---

## Still Having Issues?

1. **Check console output** - Detailed error messages there
2. **Read resource summary** - Shows performance tips
3. **Try different images** - Some source/target combos don't work
4. **Restart app** - Clears memory, reloads models

## Success Indicators

✅ **GPU Working:**
- `Applied providers: ['CUDAExecutionProvider']`
- Processing: 2-5s per image
- GPU usage in Task Manager: 50-90%

✅ **Good Processing:**
- Most images succeed
- Clear error messages for skipped images
- Resource summary shows stats

✅ **Ready to Go:**
- "Models loaded successfully!" message
- Can upload source and targets
- "Start Batch Face Swap" button enabled
