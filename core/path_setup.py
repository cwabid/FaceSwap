"""
NVIDIA CUDA Path Configuration
Automatically adds NVIDIA CUDA libraries to system PATH
"""
import os
import sys

def setup_nvidia_paths():
    """
    Auto-configure NVIDIA CUDA library paths to fix GPU DLL issues.
    This must be called before importing any ONNX Runtime or InsightFace modules.
    """
    print("[DEBUG] setup_nvidia_paths() - Configuring NVIDIA paths")
    script_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(f"[DEBUG] setup_nvidia_paths() - Script dir: {script_dir}")
    
    nvidia_paths = [
        os.path.join(script_dir, 'env', 'Lib', 'site-packages', 'nvidia', 'cudnn', 'bin'),
        os.path.join(script_dir, 'env', 'Lib', 'site-packages', 'nvidia', 'cublas', 'bin')
    ]
    
    paths_added = []
    for path in nvidia_paths:
        if os.path.exists(path) and path not in os.environ['PATH']:
            os.environ['PATH'] = path + os.pathsep + os.environ['PATH']
            paths_added.append(path)
    
    if paths_added:
        print("[DEBUG] setup_nvidia_paths() - Paths added to PATH")
        print("🎮 GPU Libraries configured:")
        for path in paths_added:
            lib_name = os.path.basename(os.path.dirname(path))
            print(f"   ✓ {lib_name}")
    else:
        print("[DEBUG] setup_nvidia_paths() - No new paths added (already configured or not found)")
    
    return len(paths_added) > 0
