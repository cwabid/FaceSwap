# Auto-configure NVIDIA CUDA library paths (fixes GPU DLL issues)
import os
import sys

# Add NVIDIA CUDA libraries to PATH automatically
script_dir = os.path.dirname(os.path.abspath(__file__))
nvidia_paths = [
    os.path.join(script_dir, 'env', 'Lib', 'site-packages', 'nvidia', 'cudnn', 'bin'),
    os.path.join(script_dir, 'env', 'Lib', 'site-packages', 'nvidia', 'cublas', 'bin')
]

for path in nvidia_paths:
    if os.path.exists(path) and path not in os.environ['PATH']:
        os.environ['PATH'] = path + os.pathsep + os.environ['PATH']
        print(f"Added to PATH: {path}")

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import cv2
import threading
from insightface.app import FaceAnalysis
from insightface.model_zoo import get_model
import numpy as np
import warnings
import json
import time
from datetime import datetime

# Try to import psutil for GPU monitoring (optional)
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    print("Warning: psutil not installed. CPU/memory monitoring disabled.")
    print("Install with: pip install psutil")

# Suppress deprecation warnings from insightface
warnings.filterwarnings('ignore', category=FutureWarning, module='insightface')

class Config:
    """Load and manage configuration from config.json"""
    def __init__(self, config_file='config.json'):
        try:
            with open(config_file, 'r') as f:
                self.config = json.load(f)
        except FileNotFoundError:
            print(f"Warning: {config_file} not found. Using default settings.")
            self.config = self.get_defaults()
    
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
                "detection_size": 640,
                "jpeg_quality": 95,
                "jpeg_optimize": True,
                "png_compression": 3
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
        """Get nested config value by keys"""
        value = self.config
        for key in keys:
            value = value.get(key, None)
            if value is None:
                return None
        return value

class FaceSwapUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Face Swap Application - Batch Processing")
        
        # Load configuration
        self.config = Config()
        
        # Set window size from config
        window_width = self.config.get('ui', 'window_width')
        window_height = self.config.get('ui', 'window_height')
        self.root.geometry(f"{window_width}x{window_height}")
        
        # Variables
        self.src_path = None
        self.tgt_paths = []  # Multiple target images
        self.output_images = []  # Store output images with their names
        self.app = None
        self.swapper = None
        self.processing = False
        
        # Resource monitoring
        self.resource_stats = []  # Store stats for each image
        self.show_detailed_stats = True  # Show per-image stats
        
        # Initialize models in background
        self.models_loaded = False
        
        self.setup_ui()
        
        # Start loading models after UI is ready
        self.load_models_thread = threading.Thread(target=self.load_models, daemon=True)
        self.load_models_thread.start()
        
    def setup_ui(self):
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky="nsew")
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=0)
        main_frame.columnconfigure(1, weight=1)
        main_frame.columnconfigure(2, weight=2)
        main_frame.rowconfigure(2, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="Face Swap - Batch Processing", 
                               font=("Arial", 20, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=10)
        
        # Status label
        self.status_label = ttk.Label(main_frame, text="Loading models...", 
                                     font=("Arial", 10))
        self.status_label.grid(row=1, column=0, columnspan=3, pady=5)
        
        # LEFT: Source Image Section
        src_frame = ttk.LabelFrame(main_frame, text="Source Image (Face to Copy)", padding="10")
        src_frame.grid(row=2, column=0, padx=5, pady=5, sticky="nsew")
        
        src_width = self.config.get('ui', 'source_canvas_width')
        src_height = self.config.get('ui', 'source_canvas_height')
        self.src_canvas = tk.Canvas(src_frame, width=src_width, height=src_height, bg="gray")
        self.src_canvas.pack(pady=5)
        
        self.src_btn = ttk.Button(src_frame, text="Upload Source Image", 
                                  command=self.upload_source)
        self.src_btn.pack(pady=5)
        
        ttk.Label(src_frame, text="Upload the person's face\nyou want to copy", 
                 justify=tk.CENTER, foreground="gray").pack()
        
        # MIDDLE: Target Images Section
        tgt_frame = ttk.LabelFrame(main_frame, text="Target Images (Faces to Replace)", padding="10")
        tgt_frame.grid(row=2, column=1, padx=5, pady=5, sticky="nsew")
        
        # Target images canvas with scrollbar
        canvas_frame = ttk.Frame(tgt_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        scrollbar = ttk.Scrollbar(canvas_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Get canvas size from config (9:16 aspect ratio)
        tgt_width = self.config.get('ui', 'target_canvas_width')
        tgt_height = self.config.get('ui', 'target_canvas_height')
        self.tgt_canvas = tk.Canvas(canvas_frame, yscrollcommand=scrollbar.set, bg="white", width=tgt_width, height=tgt_height)
        self.tgt_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.tgt_canvas.yview)
        
        # Frame inside canvas for thumbnails
        self.tgt_frame_inner = ttk.Frame(self.tgt_canvas)
        self.tgt_window = self.tgt_canvas.create_window((0, 0), window=self.tgt_frame_inner, anchor="nw")
        
        self.tgt_frame_inner.bind("<Configure>", self.on_tgt_frame_configure)
        self.tgt_canvas.bind("<Configure>", self.on_tgt_canvas_configure)
        
        # Bind mouse wheel for scrolling
        self.tgt_canvas.bind("<Enter>", lambda e: self.tgt_canvas.bind_all("<MouseWheel>", self.on_tgt_mousewheel))
        self.tgt_canvas.bind("<Leave>", lambda e: self.tgt_canvas.unbind_all("<MouseWheel>"))
        
        btn_frame = ttk.Frame(tgt_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        
        self.add_tgt_btn = ttk.Button(btn_frame, text="Add Target Images", 
                                      command=self.add_target_images)
        self.add_tgt_btn.pack(side=tk.LEFT, padx=5)
        
        self.clear_tgt_btn = ttk.Button(btn_frame, text="Clear All", 
                                       command=self.clear_targets)
        self.clear_tgt_btn.pack(side=tk.LEFT, padx=5)
        
        self.count_label = ttk.Label(tgt_frame, text="0 images selected")
        self.count_label.pack(pady=5)
        
        # RIGHT: Output Gallery Section
        out_frame = ttk.LabelFrame(main_frame, text="Results", padding="10")
        out_frame.grid(row=2, column=2, padx=5, pady=5, sticky="nsew")
        
        # Create canvas with scrollbar for results
        canvas_frame = ttk.Frame(out_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        self.out_scrollbar = ttk.Scrollbar(canvas_frame)
        self.out_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.out_canvas = tk.Canvas(canvas_frame, yscrollcommand=self.out_scrollbar.set, bg="white")
        self.out_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.out_scrollbar.config(command=self.out_canvas.yview)
        
        # Frame inside canvas for results
        self.results_frame = ttk.Frame(self.out_canvas)
        self.canvas_window = self.out_canvas.create_window((0, 0), window=self.results_frame, anchor="nw")
        
        self.results_frame.bind("<Configure>", self.on_frame_configure)
        self.out_canvas.bind("<Configure>", self.on_canvas_configure)
        
        # Bind mouse wheel for scrolling
        self.out_canvas.bind("<Enter>", lambda e: self.out_canvas.bind_all("<MouseWheel>", self.on_out_mousewheel))
        self.out_canvas.bind("<Leave>", lambda e: self.out_canvas.unbind_all("<MouseWheel>"))
        
        # Save all button
        self.save_all_btn = ttk.Button(out_frame, text="Save All Results", 
                                       command=self.save_all_results, state=tk.DISABLED)
        self.save_all_btn.pack(pady=5)
        
        # Process Button
        self.process_btn = ttk.Button(main_frame, text="Start Batch Face Swap", 
                                     command=self.process_batch, state=tk.DISABLED)
        self.process_btn.grid(row=3, column=0, columnspan=3, pady=20, ipadx=50, ipady=10)
        
        # Progress
        progress_frame = ttk.Frame(main_frame)
        progress_frame.grid(row=4, column=0, columnspan=3, sticky="ew", padx=50)
        
        self.progress = ttk.Progressbar(progress_frame, mode='determinate')
        self.progress.pack(fill=tk.X, pady=5)
        
        self.progress_label = ttk.Label(progress_frame, text="")
        self.progress_label.pack()
    
    def on_frame_configure(self, event=None):
        """Update canvas scroll region"""
        self.out_canvas.configure(scrollregion=self.out_canvas.bbox("all"))
    
    def on_canvas_configure(self, event):
        """Resize frame to fit canvas width"""
        self.out_canvas.itemconfig(self.canvas_window, width=event.width)
    
    def on_tgt_frame_configure(self, event=None):
        """Update target canvas scroll region"""
        self.tgt_canvas.configure(scrollregion=self.tgt_canvas.bbox("all"))
    
    def on_tgt_canvas_configure(self, event):
        """Resize target frame to fit canvas width"""
        self.tgt_canvas.itemconfig(self.tgt_window, width=event.width)
    
    def on_tgt_mousewheel(self, event):
        """Handle mouse wheel scrolling for target canvas"""
        self.tgt_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    def on_out_mousewheel(self, event):
        """Handle mouse wheel scrolling for results canvas"""
        self.out_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    def load_models(self):
        """Load AI models in background"""
        try:
            # Configure GPU/CPU providers from config
            if self.config.get('gpu', 'enabled'):
                gpu_mem_limit_percent = self.config.get('gpu', 'memory_limit_percent') / 100
                gpu_total_memory_gb = self.config.get('gpu', 'total_gpu_memory_gb')
                device_id = self.config.get('gpu', 'device_id')
                
                cuda_options = {
                    'device_id': device_id,
                    'gpu_mem_limit': int(gpu_mem_limit_percent * 1024 * 1024 * 1024 * gpu_total_memory_gb)
                }
                providers = [
                    ('CUDAExecutionProvider', cuda_options),
                    'CPUExecutionProvider'  # Fallback
                ]
            else:
                providers = ['CPUExecutionProvider']
            
            self.status_label.config(text="Loading face analysis model...")
            model_name = self.config.get('model', 'name')
            detection_size = self.config.get('quality', 'detection_size')
            
            self.app = FaceAnalysis(name=model_name, providers=providers)
            self.app.prepare(ctx_id=0, det_size=(detection_size, detection_size))
            
            self.status_label.config(text="Loading face swapper model...")
            swapper_model = self.config.get('model', 'swapper_model')
            self.swapper = get_model(swapper_model, download=True, providers=providers)
            
            self.models_loaded = True
            self.status_label.config(text="Models loaded successfully! Ready to swap faces.")
            self.process_btn.config(state=tk.NORMAL)
        except Exception as e:
            self.status_label.config(text=f"Error loading models: {str(e)}")
            messagebox.showerror("Error", f"Failed to load models: {str(e)}")
    
    def upload_source(self):
        """Upload source image"""
        filepath = filedialog.askopenfilename(
            title="Select Source Image",
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp"), ("All files", "*.*")]
        )
        if filepath:
            self.src_path = filepath
            self.display_image(filepath, self.src_canvas)
            self.check_ready_to_process()
    
    def add_target_images(self):
        """Add multiple target images"""
        filepaths = filedialog.askopenfilenames(
            title="Select Target Images",
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp"), ("All files", "*.*")]
        )
        if filepaths:
            for filepath in filepaths:
                if filepath not in self.tgt_paths:
                    self.tgt_paths.append(filepath)
                    self.add_target_thumbnail(filepath)
            
            self.count_label.config(text=f"{len(self.tgt_paths)} images selected")
            self.check_ready_to_process()
    
    def add_target_thumbnail(self, filepath):
        """Add thumbnail for a target image"""
        try:
            # Load and resize image using config dimensions
            thumb_width = self.config.get('ui', 'target_thumbnail_width')
            thumb_height = self.config.get('ui', 'target_thumbnail_height')
            
            pil_image = Image.open(filepath)
            pil_image.thumbnail((thumb_width, thumb_height), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(pil_image)
            
            # Create frame for thumbnail
            thumb_frame = ttk.Frame(self.tgt_frame_inner, relief=tk.RAISED, borderwidth=1)
            thumb_frame.pack(side=tk.TOP, padx=5, pady=5, fill=tk.X)
            
            # Filename label
            filename = os.path.basename(filepath)
            name_label = ttk.Label(thumb_frame, text=filename, font=("Arial", 8), wraplength=150)
            name_label.pack(pady=2)
            
            # Image label
            img_label = tk.Label(thumb_frame, image=photo, bg="lightgray")
            img_label.image = photo
            img_label.pack(padx=2, pady=2)
            
            # Store reference
            if not hasattr(self, 'tgt_thumbnails'):
                self.tgt_thumbnails = {}
            self.tgt_thumbnails[filepath] = thumb_frame
            
            # Update scroll region
            self.tgt_frame_inner.update_idletasks()
            self.tgt_canvas.configure(scrollregion=self.tgt_canvas.bbox("all"))
            
        except Exception as e:
            print(f"Error loading thumbnail for {filepath}: {str(e)}")
    
    def clear_targets(self):
        """Clear all target images"""
        self.tgt_paths = []
        for widget in self.tgt_frame_inner.winfo_children():
            widget.destroy()
        self.count_label.config(text="0 images selected")
        self.check_ready_to_process()
    
    def display_image(self, path, canvas):
        """Display image on canvas"""
        try:
            image = Image.open(path)
            # Use source canvas size from config
            max_size = self.config.get('ui', 'source_canvas_width')
            image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(image)
            
            canvas.delete("all")
            center = max_size // 2
            canvas.create_image(center, center, image=photo, anchor=tk.CENTER)
            canvas.image = photo  # Keep a reference
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load image: {str(e)}")
    
    def check_ready_to_process(self):
        """Enable process button if source and at least one target are loaded"""
        if self.src_path and len(self.tgt_paths) > 0 and self.models_loaded and not self.processing:
            self.process_btn.config(state=tk.NORMAL)
        else:
            self.process_btn.config(state=tk.DISABLED)
    
    def process_batch(self):
        """Process batch face swap"""
        if not self.models_loaded:
            messagebox.showwarning("Warning", "Models are still loading. Please wait.")
            return
            
        if not self.src_path or len(self.tgt_paths) == 0:
            messagebox.showwarning("Warning", "Please upload source image and at least one target image.")
            return
        
        # Clear previous results
        for widget in self.results_frame.winfo_children():
            widget.destroy()
        self.output_images = []
        
        # Disable buttons during processing
        self.processing = True
        self.process_btn.config(state=tk.DISABLED)
        self.src_btn.config(state=tk.DISABLED)
        self.add_tgt_btn.config(state=tk.DISABLED)
        self.clear_tgt_btn.config(state=tk.DISABLED)
        self.save_all_btn.config(state=tk.DISABLED)
        
        self.progress['maximum'] = len(self.tgt_paths)
        self.progress['value'] = 0
        self.status_label.config(text="Starting batch processing...")
        
        # Run in thread to avoid freezing UI
        threading.Thread(target=self.run_batch_swap, daemon=True).start()
    
    def pil_to_cv2(self, pil_image):
        """Convert PIL image to OpenCV format"""
        open_cv_image = np.array(pil_image)
        if len(open_cv_image.shape) == 3:
            open_cv_image = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2BGR)
        return open_cv_image
    
    def read_image_unicode(self, filepath):
        """Read image with proper unicode support"""
        try:
            pil_image = Image.open(filepath)
            return self.pil_to_cv2(pil_image)
        except Exception as e:
            print(f"Error reading {filepath}: {str(e)}")
            return None
    
    def run_batch_swap(self):
        """Run batch face swap operation with resource monitoring"""
        try:
            # Clear previous stats
            self.resource_stats = []
            
            # Read and process source image once
            src = self.read_image_unicode(self.src_path)
            
            if src is None:
                self.root.after(0, lambda: messagebox.showerror("Error", 
                    f"Cannot read source image: {self.src_path}"))
                self.root.after(0, self.reset_ui)
                return
            
            # Detect face in source
            self.root.after(0, lambda: self.status_label.config(text="Detecting face in source image..."))
            src_faces = self.app.get(src)
            
            if not src_faces:
                self.root.after(0, lambda: messagebox.showerror("Error", 
                    "No face found in source image"))
                self.root.after(0, self.reset_ui)
                return
            
            # Select largest face from source
            src_face = max(src_faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
            
            # Process each target image
            for idx, tgt_path in enumerate(self.tgt_paths):
                filename = os.path.basename(tgt_path)
                self.root.after(0, lambda i=idx+1, f=filename: 
                    self.status_label.config(text=f"Processing {i}/{len(self.tgt_paths)}: {f}"))
                
                # Start resource monitoring
                start_time = time.time()
                start_memory = self.get_memory_usage()
                
                # Read target image with proper unicode support
                tgt = self.read_image_unicode(tgt_path)
                
                if tgt is None:
                    print(f"Warning: Cannot read {filename}, skipping...")
                    self.root.after(0, lambda: self.progress.step(1))
                    continue
                
                # Detect faces in target
                detect_start = time.time()
                tgt_faces = self.app.get(tgt)
                detect_time = time.time() - detect_start
                
                if not tgt_faces:
                    print(f"Warning: No face found in {filename}, skipping...")
                    self.root.after(0, lambda: self.progress.step(1))
                    continue
                
                # Swap faces with error handling
                swap_start = time.time()
                try:
                    out = tgt.copy()
                    for f in tgt_faces:
                        out = self.swapper.get(out, f, src_face, paste_back=True)
                    swap_time = time.time() - swap_start
                    
                    # Calculate resource usage
                    total_time = time.time() - start_time
                    end_memory = self.get_memory_usage()
                    memory_used = end_memory - start_memory
                    
                    # Store statistics
                    stats = {
                        'filename': filename,
                        'total_time': total_time,
                        'detect_time': detect_time,
                        'swap_time': swap_time,
                        'memory_mb': memory_used,
                        'faces_detected': len(tgt_faces),
                        'resolution': f"{tgt.shape[1]}x{tgt.shape[0]}"
                    }
                    self.resource_stats.append(stats)
                    
                    # Store result
                    self.output_images.append({
                        'image': out,
                        'filename': filename,
                        'original_path': tgt_path,
                        'stats': stats
                    })
                    
                    # Display result with checkmark and stats
                    self.root.after(0, lambda img=out, name=filename, st=stats: 
                        self.add_result_to_gallery(img, name, completed=True, stats=st))
                    
                except Exception as swap_error:
                    # Handle face swap errors (alignment, broadcast errors, etc.)
                    error_msg = str(swap_error)
                    print(f"⚠️  Error swapping faces in {filename}: {error_msg[:100]}")
                    
                    # Common errors
                    if "broadcast" in error_msg.lower():
                        print(f"   → Face alignment mismatch (common with extreme angles/occlusions)")
                    elif "shape" in error_msg.lower():
                        print(f"   → Face size/shape incompatibility")
                    else:
                        print(f"   → {error_msg}")
                    
                    print(f"   ⏭️  Skipping this image and continuing...\n")
                
                # Update progress regardless of success/failure
                self.root.after(0, lambda: self.progress.step(1))
                self.root.after(0, lambda i=idx+1: 
                    self.progress_label.config(text=f"Completed: {i}/{len(self.tgt_paths)}"))
            
            # All done - show summary with skipped count
            successful = len(self.output_images)
            skipped = len(self.tgt_paths) - successful
            avg_time = sum(s['total_time'] for s in self.resource_stats) / len(self.resource_stats) if self.resource_stats else 0
            
            if skipped > 0:
                summary = f"Batch complete! {successful}/{len(self.tgt_paths)} successful, {skipped} skipped | Avg: {avg_time:.2f}s"
            else:
                summary = f"Batch complete! {successful}/{len(self.tgt_paths)} images | Avg: {avg_time:.2f}s per image"
            
            self.root.after(0, lambda: self.status_label.config(text=summary))
            self.root.after(0, lambda: self.save_all_btn.config(state=tk.NORMAL if self.output_images else tk.DISABLED))
            self.root.after(0, lambda skp=skipped: self.print_resource_summary(skipped_count=skp))
            
        except Exception as e:
            error_msg = f"Batch processing failed: {str(e)}"
            print(f"Error: {error_msg}")
            self.root.after(0, lambda msg=error_msg: messagebox.showerror("Error", msg))
        finally:
            self.root.after(0, self.reset_ui)
    
    def add_result_to_gallery(self, image, filename, completed=False, stats=None):
        """Add a result image to the gallery with performance stats"""
        try:
            # Convert BGR to RGB
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(rgb_image)
            
            # Get result thumbnail size from config
            result_width = self.config.get('ui', 'result_thumbnail_width')
            result_height = self.config.get('ui', 'result_thumbnail_height')
            pil_image.thumbnail((result_width, result_height), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(pil_image)
            
            # Create frame for this result
            result_frame = ttk.Frame(self.results_frame, relief=tk.RAISED, borderwidth=2)
            result_frame.pack(fill=tk.X, padx=5, pady=5)
            
            # Header with checkmark
            header_frame = ttk.Frame(result_frame)
            header_frame.pack(fill=tk.X, padx=5, pady=5)
            
            checkmark = "✓ " if completed else ""
            name_label = ttk.Label(header_frame, text=f"{checkmark}{filename}", 
                                  font=("Arial", 10, "bold"), foreground="green" if completed else "black")
            name_label.pack(side=tk.LEFT)
            
            # Image label
            img_label = tk.Label(result_frame, image=photo, bg="white")
            img_label.image = photo  # Keep reference
            img_label.pack(pady=5)
            
            # Performance stats (if available and enabled)
            if stats and self.show_detailed_stats:
                stats_text = (f"⏱️ {stats['total_time']:.2f}s | "
                            f"👤 {stats['faces_detected']} faces | "
                            f"📏 {stats['resolution']}")
                stats_label = ttk.Label(result_frame, text=stats_text, 
                                       font=("Arial", 8), foreground="gray")
                stats_label.pack(pady=2)
                
                # Detailed breakdown (optional)
                details_text = f"Detection: {stats['detect_time']:.2f}s | Swap: {stats['swap_time']:.2f}s"
                details_label = ttk.Label(result_frame, text=details_text, 
                                         font=("Arial", 7), foreground="darkgray")
                details_label.pack(pady=1)
            
            # Save button for individual image
            save_btn = ttk.Button(result_frame, text="Save This Image", 
                                 command=lambda img=image, fn=filename: self.save_single_result(img, fn))
            save_btn.pack(pady=5)
            
            # Update scroll region
            self.results_frame.update_idletasks()
            self.out_canvas.configure(scrollregion=self.out_canvas.bbox("all"))
            
        except Exception as e:
            print(f"Error displaying result: {str(e)}")
    
    def reset_ui(self):
        """Re-enable UI elements after processing"""
        self.processing = False
        self.process_btn.config(state=tk.NORMAL if self.src_path and self.tgt_paths else tk.DISABLED)
        self.src_btn.config(state=tk.NORMAL)
        self.add_tgt_btn.config(state=tk.NORMAL)
        self.clear_tgt_btn.config(state=tk.NORMAL)
    
    def save_single_result(self, image, filename):
        """Save a single result image"""
        default_name = f"swapped_{filename}"
        filepath = filedialog.asksaveasfilename(
            title="Save Image",
            defaultextension=".jpg",
            initialfile=default_name,
            filetypes=[("JPEG", "*.jpg"), ("PNG", "*.png"), ("All files", "*.*")]
        )
        
        if filepath:
            try:
                # Get quality settings from config
                jpeg_quality = self.config.get('quality', 'jpeg_quality')
                jpeg_optimize = 1 if self.config.get('quality', 'jpeg_optimize') else 0
                png_compression = self.config.get('quality', 'png_compression')
                
                # High quality encoding based on file type
                if filepath.lower().endswith('.jpg') or filepath.lower().endswith('.jpeg'):
                    cv2.imwrite(filepath, image, [cv2.IMWRITE_JPEG_QUALITY, jpeg_quality, cv2.IMWRITE_JPEG_OPTIMIZE, jpeg_optimize])
                elif filepath.lower().endswith('.png'):
                    cv2.imwrite(filepath, image, [cv2.IMWRITE_PNG_COMPRESSION, png_compression])
                else:
                    cv2.imwrite(filepath, image)
                messagebox.showinfo("Success", f"Image saved successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save image: {str(e)}")
    
    def save_all_results(self):
        """Save all result images"""
        if not self.output_images:
            messagebox.showwarning("Warning", "No results to save.")
            return
        
        folder = filedialog.askdirectory(title="Select Folder to Save All Results")
        
        if folder:
            saved_count = 0
            try:
                # Get quality settings from config
                jpeg_quality = self.config.get('quality', 'jpeg_quality')
                jpeg_optimize = 1 if self.config.get('quality', 'jpeg_optimize') else 0
                png_compression = self.config.get('quality', 'png_compression')
                
                for item in self.output_images:
                    output_filename = f"swapped_{item['filename']}"
                    output_path = os.path.join(folder, output_filename)
                    
                    # High quality encoding based on file type
                    if output_path.lower().endswith('.jpg') or output_path.lower().endswith('.jpeg'):
                        cv2.imwrite(output_path, item['image'], [cv2.IMWRITE_JPEG_QUALITY, jpeg_quality, cv2.IMWRITE_JPEG_OPTIMIZE, jpeg_optimize])
                    elif output_path.lower().endswith('.png'):
                        cv2.imwrite(output_path, item['image'], [cv2.IMWRITE_PNG_COMPRESSION, png_compression])
                    else:
                        cv2.imwrite(output_path, item['image'], [cv2.IMWRITE_JPEG_QUALITY, jpeg_quality])
                    saved_count += 1
                
                messagebox.showinfo("Success", 
                    f"Successfully saved {saved_count} images to:\n{folder}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save images: {str(e)}")
    
    def get_memory_usage(self):
        """Get current process memory usage in MB"""
        if PSUTIL_AVAILABLE:
            try:
                process = psutil.Process()
                return process.memory_info().rss / 1024 / 1024  # Convert to MB
            except:
                return 0
        return 0
    
    def print_resource_summary(self, skipped_count=0):
        """Print detailed resource usage summary to console"""
        if not self.resource_stats and skipped_count == 0:
            return
        
        print("\n" + "="*70)
        print("📊 RESOURCE USAGE SUMMARY")
        print("="*70)
        
        # Overall stats
        successful = len(self.resource_stats)
        total_attempted = successful + skipped_count
        
        print(f"\n📈 BATCH OVERVIEW:")
        print(f"   Total Images:        {total_attempted}")
        print(f"   ✅ Successful:       {successful}")
        if skipped_count > 0:
            print(f"   ⚠️  Skipped/Failed:  {skipped_count}")
            print(f"   Success Rate:        {successful/total_attempted*100:.1f}%")
        
        if not self.resource_stats:
            print("\n⚠️  No successful images to analyze")
            print("="*70 + "\n")
            return
        
        total_time = sum(s['total_time'] for s in self.resource_stats)
        avg_time = total_time / len(self.resource_stats)
        max_time = max(s['total_time'] for s in self.resource_stats)
        min_time = min(s['total_time'] for s in self.resource_stats)
        
        print(f"\n⏱️  TIMING STATISTICS:")
        print(f"   Total Processing Time:  {total_time:.2f}s")
        print(f"   Average per Image:      {avg_time:.2f}s")
        print(f"   Fastest Image:          {min_time:.2f}s")
        print(f"   Slowest Image:          {max_time:.2f}s")
        
        # Detection vs swap time breakdown
        total_detect = sum(s['detect_time'] for s in self.resource_stats)
        total_swap = sum(s['swap_time'] for s in self.resource_stats)
        
        print(f"\n⚡ TIME BREAKDOWN:")
        print(f"   Face Detection:  {total_detect:.2f}s ({total_detect/total_time*100:.1f}%)")
        print(f"   Face Swapping:   {total_swap:.2f}s ({total_swap/total_time*100:.1f}%)")
        print(f"   Other (I/O):     {total_time-total_detect-total_swap:.2f}s ({(total_time-total_detect-total_swap)/total_time*100:.1f}%)")
        
        # Face detection stats
        total_faces = sum(s['faces_detected'] for s in self.resource_stats)
        avg_faces = total_faces / len(self.resource_stats)
        
        print(f"\n👤 FACE DETECTION:")
        print(f"   Total Faces Swapped:  {total_faces}")
        print(f"   Average per Image:    {avg_faces:.1f}")
        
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
        
        if skipped_count > 0:
            print(f"\n⚠️  SKIPPED IMAGES:")
            print(f"   {skipped_count} images failed to process")
            print(f"   Common causes:")
            print(f"   • Extreme face angles (profile shots)")
            print(f"   • Face occlusions (hands, objects covering face)")
            print(f"   • Face alignment mismatches")
            print(f"   • Very low quality/blurry images")
        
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

def main():
    root = tk.Tk()
    app = FaceSwapUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
