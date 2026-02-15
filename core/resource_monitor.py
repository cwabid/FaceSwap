"""
Resource monitoring and performance tracking
Tracks timing, memory usage, and generates performance reports
"""
import time
from datetime import datetime

# Try to import psutil for system monitoring
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False

class ResourceMonitor:
    """Monitor and track resource usage during face swapping"""
    
    def __init__(self):
        self.stats = []
        
    def start_tracking(self):
        """Start tracking for a new image"""
        return {
            'start_time': time.time(),
            'start_memory': self._get_memory_usage()
        }
    
    def record_stats(self, tracking_data, filename, detect_time, swap_time, 
                     faces_detected, resolution):
        """
        Record statistics for a processed image.
        
        Args:
            tracking_data: Dict from start_tracking()
            filename: Image filename
            detect_time: Time spent on face detection
            swap_time: Time spent on face swapping
            faces_detected: Number of faces found
            resolution: Image resolution as string "widthxheight"
        """
        total_time = time.time() - tracking_data['start_time']
        memory_used = self._get_memory_usage() - tracking_data['start_memory']
        
        stats = {
            'filename': filename,
            'total_time': total_time,
            'detect_time': detect_time,
            'swap_time': swap_time,
            'memory_mb': memory_used,
            'faces_detected': faces_detected,
            'resolution': resolution
        }
        
        self.stats.append(stats)
        return stats
    
    def _get_memory_usage(self):
        """Get current process memory usage in MB"""
        if PSUTIL_AVAILABLE:
            try:
                process = psutil.Process()
                return process.memory_info().rss / 1024 / 1024
            except:
                return 0
        return 0
    
    def get_stats(self):
        """Get all recorded statistics"""
        return self.stats
    
    def clear_stats(self):
        """Clear all recorded statistics"""
        self.stats = []
    
    def print_summary(self, total_images, skipped_count=0):
        """
        Print comprehensive resource usage summary.
        
        Args:
            total_images: Total number of images attempted
            skipped_count: Number of images that failed/were skipped
        """
        if not self.stats and skipped_count == 0:
            return
        
        print("\n" + "="*70)
        print("📊 RESOURCE USAGE SUMMARY")
        print("="*70)
        
        # Overall stats
        successful = len(self.stats)
        
        print(f"\n📈 BATCH OVERVIEW:")
        print(f"   Total Images:        {total_images}")
        print(f"   ✅ Successful:       {successful}")
        if skipped_count > 0:
            print(f"   ⚠️  Skipped/Failed:  {skipped_count}")
            print(f"   Success Rate:        {successful/total_images*100:.1f}%")
        
        if not self.stats:
            print("\n⚠️  No successful images to analyze")
            print("="*70 + "\n")
            return
        
        # Timing statistics
        total_time = sum(s['total_time'] for s in self.stats)
        avg_time = total_time / len(self.stats)
        max_time = max(s['total_time'] for s in self.stats)
        min_time = min(s['total_time'] for s in self.stats)
        
        print(f"\n⏱️  TIMING STATISTICS:")
        print(f"   Total Processing Time:  {total_time:.2f}s")
        print(f"   Average per Image:      {avg_time:.2f}s")
        print(f"   Fastest Image:          {min_time:.2f}s")
        print(f"   Slowest Image:          {max_time:.2f}s")
        
        # Time breakdown
        total_detect = sum(s['detect_time'] for s in self.stats)
        total_swap = sum(s['swap_time'] for s in self.stats)
        
        print(f"\n⚡ TIME BREAKDOWN:")
        print(f"   Face Detection:  {total_detect:.2f}s ({total_detect/total_time*100:.1f}%)")
        print(f"   Face Swapping:   {total_swap:.2f}s ({total_swap/total_time*100:.1f}%)")
        print(f"   Other (I/O):     {total_time-total_detect-total_swap:.2f}s ({(total_time-total_detect-total_swap)/total_time*100:.1f}%)")
        
        # Face detection stats
        total_faces = sum(s['faces_detected'] for s in self.stats)
        avg_faces = total_faces / len(self.stats)
        
        print(f"\n👤 FACE DETECTION:")
        print(f"   Total Faces Swapped:  {total_faces}")
        print(f"   Average per Image:    {avg_faces:.1f}")
        
        # Performance tips
        print(f"\n💡 PERFORMANCE TIPS:")
        if avg_time > 5:
            print("   • Processing is slow - GPU might not be enabled")
            print("   • Check for 'CUDAExecutionProvider' in startup messages")
            print("   • Expected GPU speed: 2-5s per image")
            print("   • Current speed: CPU-like (~30-60s per image)")
        elif avg_time < 2:
            print("   ✓ Excellent! GPU acceleration is working great!")
        else:
            print("   ✓ Good! GPU acceleration is active")
        
        # Skipped images info
        if skipped_count > 0:
            print(f"\n⚠️  SKIPPED IMAGES:")
            print(f"   {skipped_count} images failed to process")
            print(f"   Common causes:")
            print(f"   • Extreme face angles (profile shots)")
            print(f"   • Face occlusions (hands, objects covering face)")
            print(f"   • Face alignment mismatches")
            print(f"   • Very low quality/blurry images")
        
        # GPU info (if available)
        if PSUTIL_AVAILABLE:
            try:
                import GPUtil
                gpus = GPUtil.getGPUs()
                if gpus:
                    print(f"\n🎮 GPU INFO:")
                    for gpu in gpus:
                        print(f"   {gpu.name}")
                        print(f"   Memory Used: {gpu.memoryUsed}MB / {gpu.memoryTotal}MB ({gpu.memoryUtil*100:.1f}%)")
            except:
                pass
        
        print("\n" + "="*70)
        print(f"✅ Batch processing completed at {datetime.now().strftime('%H:%M:%S')}")
        print("="*70 + "\n")
