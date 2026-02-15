"""
Main UI Application for Face Swap
Refactored modular version using core components
"""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import os
import threading

# Setup NVIDIA paths before importing AI libraries
from core import setup_nvidia_paths
setup_nvidia_paths()

# Import core modules
from core import (
    Config,
    ModelManager,
    ResourceMonitor,
    FaceProcessor,
    read_image_unicode,
    save_image_high_quality,
    resize_image_for_display
)

class FaceSwapUI:
    """Main UI application for batch face swapping"""
    
    def __init__(self, root):
        print("[DEBUG] FaceSwapUI.__init__() - Initializing UI")
        self.root = root
        self.root.title("Face Swap Application - Batch Processing")
        
        # Load configuration
        print("[DEBUG] FaceSwapUI.__init__() - Loading configuration...")
        self.config = Config()
        
        # Set window size from config
        window_width = self.config.get('ui', 'window_width')
        window_height = self.config.get('ui', 'window_height')
        print(f"[DEBUG] FaceSwapUI.__init__() - Window size: {window_width}x{window_height}")
        self.root.geometry(f"{window_width}x{window_height}")
        
        # Initialize core components
        print("[DEBUG] FaceSwapUI.__init__() - Initializing core components...")
        self.model_manager = ModelManager(self.config)
        self.resource_monitor = ResourceMonitor()
        self.face_processor = None  # Created after models load
        print("[DEBUG] FaceSwapUI.__init__() - Core components initialized")
        
        # UI state
        self.src_path = None
        self.tgt_paths = []
        self.output_images = []
        self.processing = False
        self.models_loaded = False
        
        # Setup UI
        print("[DEBUG] FaceSwapUI.__init__() - Setting up UI...")
        self.setup_ui()
        
        # Load models in background
        print("[DEBUG] FaceSwapUI.__init__() - Starting model loading thread...")
        self.load_models_thread = threading.Thread(target=self.load_models, daemon=True)
        self.load_models_thread.start()
    
    def setup_ui(self):
        """Build the user interface"""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky="nsew")
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=0)  # Source column
        main_frame.columnconfigure(1, weight=1)  # Targets column
        main_frame.columnconfigure(2, weight=2)  # Results column
        main_frame.rowconfigure(2, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="Face Swap - Batch Processing", 
                               font=("Arial", 20, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=10)
        
        # Status label
        self.status_label = ttk.Label(main_frame, text="Loading models...", 
                                     font=("Arial", 10))
        self.status_label.grid(row=1, column=0, columnspan=3, pady=5)
        
        # Setup three panels
        self._setup_source_panel(main_frame)
        self._setup_targets_panel(main_frame)
        self._setup_results_panel(main_frame)
        
        # Process button
        self.process_btn = ttk.Button(main_frame, text="Start Batch Face Swap", 
                                     command=self.process_batch, state=tk.DISABLED)
        self.process_btn.grid(row=3, column=0, columnspan=3, pady=10)
        
        # Progress bar
        self.progress = ttk.Progressbar(main_frame, length=400, mode='determinate')
        self.progress.grid(row=4, column=0, columnspan=3, pady=5)
        
        # Progress label
        self.progress_label = ttk.Label(main_frame, text="", font=("Arial", 9))
        self.progress_label.grid(row=5, column=0, columnspan=3)
    
    def _setup_source_panel(self, parent):
        """Setup source image panel"""
        src_frame = ttk.LabelFrame(parent, text="Source Image (Face to Copy)", padding="10")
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
    
    def _setup_targets_panel(self, parent):
        """Setup target images panel with scrolling"""
        tgt_frame = ttk.LabelFrame(parent, text="Target Images (Faces to Replace)", padding="10")
        tgt_frame.grid(row=2, column=1, padx=5, pady=5, sticky="nsew")
        
        # Canvas with scrollbar
        canvas_frame = ttk.Frame(tgt_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        scrollbar = ttk.Scrollbar(canvas_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        tgt_width = self.config.get('ui', 'target_canvas_width')
        tgt_height = self.config.get('ui', 'target_canvas_height')
        
        self.tgt_canvas = tk.Canvas(canvas_frame, width=tgt_width, height=tgt_height, 
                                    yscrollcommand=scrollbar.set, bg="lightgray")
        self.tgt_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.tgt_canvas.yview)
        
        # Frame inside canvas for thumbnails
        self.tgt_frame_inner = ttk.Frame(self.tgt_canvas)
        self.tgt_canvas.create_window((0, 0), window=self.tgt_frame_inner, anchor="nw")
        
        # Mouse wheel scrolling
        self.tgt_canvas.bind("<MouseWheel>", self._on_tgt_mousewheel)
        
        # Buttons
        btn_frame = ttk.Frame(tgt_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        
        self.add_tgt_btn = ttk.Button(btn_frame, text="Add Target Images", 
                                     command=self.add_target_images)
        self.add_tgt_btn.pack(side=tk.LEFT, padx=2)
        
        self.clear_tgt_btn = ttk.Button(btn_frame, text="Clear All", 
                                       command=self.clear_targets)
        self.clear_tgt_btn.pack(side=tk.LEFT, padx=2)
        
        # Count label
        self.count_label = ttk.Label(tgt_frame, text="0 images selected", 
                                     font=("Arial", 9), foreground="gray")
        self.count_label.pack(pady=2)
        
        self.tgt_thumbnails = {}
    
    def _setup_results_panel(self, parent):
        """Setup results panel with scrolling"""
        out_frame = ttk.LabelFrame(parent, text="Results", padding="10")
        out_frame.grid(row=2, column=2, padx=5, pady=5, sticky="nsew")
        
        # Canvas with scrollbar
        canvas_frame = ttk.Frame(out_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        scrollbar = ttk.Scrollbar(canvas_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        result_width = self.config.get('ui', 'result_thumbnail_width')
        result_height = self.config.get('ui', 'result_thumbnail_height')
        
        self.out_canvas = tk.Canvas(canvas_frame, width=result_width * 2, 
                                    height=result_height, 
                                    yscrollcommand=scrollbar.set, bg="white")
        self.out_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.out_canvas.yview)
        
        # Frame inside canvas for results
        self.results_frame = ttk.Frame(self.out_canvas)
        self.out_canvas.create_window((0, 0), window=self.results_frame, anchor="nw")
        
        # Mouse wheel scrolling
        self.out_canvas.bind("<MouseWheel>", self._on_out_mousewheel)
        
        # Save all button
        self.save_all_btn = ttk.Button(out_frame, text="Save All Results", 
                                      command=self.save_all_results, state=tk.DISABLED)
        self.save_all_btn.pack(pady=5)
    
    def _on_tgt_mousewheel(self, event):
        """Handle mouse wheel scrolling for targets canvas"""
        self.tgt_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    
    def _on_out_mousewheel(self, event):
        """Handle mouse wheel scrolling for results canvas"""
        self.out_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    
    def load_models(self):
        """Load AI models in background thread"""
        print("[DEBUG] FaceSwapUI.load_models() - Loading models in background thread")
        def update_status(message):
            print(f"[DEBUG] FaceSwapUI.load_models() - Status update: {message}")
            self.root.after(0, lambda: self.status_label.config(text=message))
        
        print("[DEBUG] FaceSwapUI.load_models() - Calling model_manager.load_models()...")
        analyzer, swapper = self.model_manager.load_models(status_callback=update_status)
        print(f"[DEBUG] FaceSwapUI.load_models() - Models loaded: analyzer={analyzer is not None}, swapper={swapper is not None}")
        
        if analyzer and swapper:
            self.face_processor = FaceProcessor(self.model_manager, self.resource_monitor)
            self.models_loaded = True
            self.root.after(0, lambda: self.process_btn.config(state=tk.NORMAL if self.src_path and self.tgt_paths else tk.DISABLED))
        else:
            self.root.after(0, lambda: messagebox.showerror("Error", "Failed to load models"))
    
    def upload_source(self):
        """Upload source image"""
        filepath = filedialog.askopenfilename(
            title="Select Source Image",
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp"), ("All files", "*.*")]
        )
        if filepath:
            self.src_path = filepath
            self._display_image(filepath, self.src_canvas)
            self._check_ready_to_process()
    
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
                    self._add_target_thumbnail(filepath)
            
            self.count_label.config(text=f"{len(self.tgt_paths)} images selected")
            self._check_ready_to_process()
    
    def _add_target_thumbnail(self, filepath):
        """Add thumbnail for a target image"""
        try:
            thumb_width = self.config.get('ui', 'target_thumbnail_width')
            thumb_height = self.config.get('ui', 'target_thumbnail_height')
            
            pil_image = Image.open(filepath)
            pil_image.thumbnail((thumb_width, thumb_height), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(pil_image)
            
            thumb_frame = ttk.Frame(self.tgt_frame_inner, relief=tk.RAISED, borderwidth=1)
            thumb_frame.pack(side=tk.TOP, padx=5, pady=5, fill=tk.X)
            
            filename = os.path.basename(filepath)
            name_label = ttk.Label(thumb_frame, text=filename, font=("Arial", 8), wraplength=150)
            name_label.pack(pady=2)
            
            img_label = tk.Label(thumb_frame, image=photo, bg="lightgray")
            img_label.image = photo
            img_label.pack(padx=2, pady=2)
            
            self.tgt_thumbnails[filepath] = thumb_frame
            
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
        self._check_ready_to_process()
    
    def _display_image(self, path, canvas):
        """Display image on canvas"""
        try:
            image = Image.open(path)
            max_size = self.config.get('ui', 'source_canvas_width')
            image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(image)
            
            canvas.delete("all")
            center = max_size // 2
            canvas.create_image(center, center, image=photo, anchor=tk.CENTER)
            canvas.image = photo
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load image: {str(e)}")
    
    def _check_ready_to_process(self):
        """Enable process button if ready"""
        if self.src_path and self.tgt_paths and self.models_loaded and not self.processing:
            self.process_btn.config(state=tk.NORMAL)
        else:
            self.process_btn.config(state=tk.DISABLED)
    
    def process_batch(self):
        """Start batch face swap processing"""
        if not self.models_loaded:
            messagebox.showwarning("Warning", "Models are still loading. Please wait.")
            return
        
        if not self.src_path or not self.tgt_paths:
            messagebox.showwarning("Warning", "Please upload source image and at least one target image.")
            return
        
        # Clear previous results
        for widget in self.results_frame.winfo_children():
            widget.destroy()
        self.output_images = []
        self.resource_monitor.clear_stats()
        
        # Disable buttons during processing
        self.processing = True
        self.process_btn.config(state=tk.DISABLED)
        self.src_btn.config(state=tk.DISABLED)
        self.add_tgt_btn.config(state=tk.DISABLED)
        self.clear_tgt_btn.config(state=tk.DISABLED)
        
        # Setup progress
        self.progress['maximum'] = len(self.tgt_paths)
        self.progress['value'] = 0
        self.progress_label.config(text=f"Starting batch processing...")
        
        # Run in thread
        process_thread = threading.Thread(target=self._run_batch_swap, daemon=True)
        process_thread.start()
    
    def _run_batch_swap(self):
        """Run batch face swap in background thread"""
        def progress_callback(success, filename, image, stats, error_msg):
            """Callback for each processed image"""
            if success:
                # Store result
                self.output_images.append({
                    'image': image,
                    'filename': filename,
                    'stats': stats
                })
                # Display result
                self.root.after(0, lambda: self._add_result_to_gallery(image, filename, stats))
            
            # Update progress
            self.root.after(0, lambda: self.progress.step(1))
            self.root.after(0, lambda i=self.progress['value']+1: 
                self.progress_label.config(text=f"Processed: {int(i)}/{len(self.tgt_paths)}"))
        
        # Process batch using FaceProcessor
        results = self.face_processor.process_batch(
            self.src_path,
            self.tgt_paths,
            progress_callback=progress_callback
        )
        
        # Show summary
        successful = len(results['successful'])
        skipped = len(results['failed'])
        
        if skipped > 0:
            summary = f"Batch complete! {successful}/{len(self.tgt_paths)} successful, {skipped} skipped"
        else:
            summary = f"Batch complete! {successful}/{len(self.tgt_paths)} images processed"
        
        self.root.after(0, lambda: self.status_label.config(text=summary))
        self.root.after(0, lambda: self.save_all_btn.config(state=tk.NORMAL if self.output_images else tk.DISABLED))
        
        # Print resource summary if enabled
        if self.config.get('monitoring', 'print_summary'):
            self.resource_monitor.print_summary(len(self.tgt_paths), skipped)
        
        # Reset UI
        self.root.after(0, self._reset_ui)
    
    def _add_result_to_gallery(self, image, filename, stats):
        """Add result image to gallery with stats"""
        try:
            import cv2
            # Convert BGR to RGB
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(rgb_image)
            
            result_width = self.config.get('ui', 'result_thumbnail_width')
            result_height = self.config.get('ui', 'result_thumbnail_height')
            pil_image.thumbnail((result_width, result_height), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(pil_image)
            
            result_frame = ttk.Frame(self.results_frame, relief=tk.RAISED, borderwidth=2)
            result_frame.pack(fill=tk.X, padx=5, pady=5)
            
            # Header with checkmark
            header_frame = ttk.Frame(result_frame)
            header_frame.pack(fill=tk.X, padx=5, pady=5)
            
            name_label = ttk.Label(header_frame, text=f"✓ {filename}", 
                                  font=("Arial", 10, "bold"), foreground="green")
            name_label.pack(side=tk.LEFT)
            
            # Image
            img_label = tk.Label(result_frame, image=photo, bg="white")
            img_label.image = photo
            img_label.pack(pady=5)
            
            # Stats (if enabled)
            if self.config.get('monitoring', 'show_per_image_stats') and stats:
                stats_text = (f"⏱️ {stats['total_time']:.2f}s | "
                            f"👤 {stats['faces_detected']} faces | "
                            f"📏 {stats['resolution']}")
                stats_label = ttk.Label(result_frame, text=stats_text, 
                                       font=("Arial", 8), foreground="gray")
                stats_label.pack(pady=2)
                
                if self.config.get('monitoring', 'show_detailed_breakdown'):
                    details_text = f"Detection: {stats['detect_time']:.2f}s | Swap: {stats['swap_time']:.2f}s"
                    details_label = ttk.Label(result_frame, text=details_text, 
                                             font=("Arial", 7), foreground="darkgray")
                    details_label.pack(pady=1)
            
            # Save button
            save_btn = ttk.Button(result_frame, text="Save This Image", 
                                 command=lambda img=image, fn=filename: self._save_single_result(img, fn))
            save_btn.pack(pady=5)
            
            self.results_frame.update_idletasks()
            self.out_canvas.configure(scrollregion=self.out_canvas.bbox("all"))
            
        except Exception as e:
            print(f"Error displaying result: {str(e)}")
    
    def _reset_ui(self):
        """Re-enable UI elements after processing"""
        self.processing = False
        self.process_btn.config(state=tk.NORMAL if self.src_path and self.tgt_paths else tk.DISABLED)
        self.src_btn.config(state=tk.NORMAL)
        self.add_tgt_btn.config(state=tk.NORMAL)
        self.clear_tgt_btn.config(state=tk.NORMAL)
    
    def _save_single_result(self, image, filename):
        """Save a single result image"""
        default_name = f"swapped_{filename}"
        filepath = filedialog.asksaveasfilename(
            title="Save Image",
            defaultextension=".jpg",
            initialfile=default_name,
            filetypes=[("JPEG", "*.jpg"), ("PNG", "*.png"), ("All files", "*.*")]
        )
        
        if filepath:
            if save_image_high_quality(image, filepath, self.config):
                messagebox.showinfo("Success", "Image saved successfully!")
            else:
                messagebox.showerror("Error", "Failed to save image")
    
    def save_all_results(self):
        """Save all result images"""
        if not self.output_images:
            messagebox.showwarning("Warning", "No results to save.")
            return
        
        folder = filedialog.askdirectory(title="Select Folder to Save All Results")
        
        if folder:
            saved_count = 0
            try:
                for item in self.output_images:
                    output_filename = f"swapped_{item['filename']}"
                    output_path = os.path.join(folder, output_filename)
                    
                    if save_image_high_quality(item['image'], output_path, self.config):
                        saved_count += 1
                
                messagebox.showinfo("Success", 
                    f"Successfully saved {saved_count} images to:\n{folder}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save images: {str(e)}")

def main():
    """Main application entry point"""
    root = tk.Tk()
    app = FaceSwapUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
