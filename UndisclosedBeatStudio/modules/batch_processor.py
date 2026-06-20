"""
Batch Processor - Handles batch video rendering and bulk operations.
"""

import os
import time
import threading
from pathlib import Path
from typing import List, Callable, Optional


class BatchProcessor:
    """Processes multiple audio files into videos sequentially."""
    
    def __init__(self, settings, video_engine_class):
        self.settings = settings
        self.VideoEngineClass = video_engine_class
        self.queue = []
        self.is_running = False
        self.should_cancel = False
        self.current_index = 0
        self.total_count = 0
        self.results = []
    
    def add_files(self, file_paths: List[str]):
        """Add audio files to the batch queue."""
        for path in file_paths:
            if os.path.exists(path) and path.lower().endswith('.wav'):
                self.queue.append(path)
    
    def add_folder(self, folder_path: str):
        """Add all WAV files from a folder."""
        if os.path.isdir(folder_path):
            wav_files = sorted(Path(folder_path).glob("*.wav"))
            self.queue.extend([str(f) for f in wav_files])
    
    def clear_queue(self):
        """Clear the batch queue."""
        self.queue = []
    
    def get_queue(self):
        """Get current queue."""
        return self.queue.copy()
    
    def remove_from_queue(self, index: int):
        """Remove item from queue by index."""
        if 0 <= index < len(self.queue):
            self.queue.pop(index)
    
    def cancel(self):
        """Cancel the current batch operation."""
        self.should_cancel = True
    
    def process(self, image_path: str, output_dir: str,
                progress_callback: Optional[Callable] = None,
                item_callback: Optional[Callable] = None,
                complete_callback: Optional[Callable] = None,
                **render_kwargs):
        """
        Process all files in the queue.
        
        Args:
            image_path: Cover image to use for all videos
            output_dir: Directory to save output videos
            progress_callback: Function(overall_progress, status_text)
            item_callback: Function(index, filename, status) called per item
            complete_callback: Function(results) called when done
            **render_kwargs: Additional arguments passed to render_video
        """
        if not self.queue:
            if complete_callback:
                complete_callback([])
            return
        
        self.is_running = True
        self.should_cancel = False
        self.total_count = len(self.queue)
        self.current_index = 0
        self.results = []
        
        os.makedirs(output_dir, exist_ok=True)
        
        engine = self.VideoEngineClass(self.settings)
        naming_template = self.settings.get("naming_template", "{BeatTitle} [Type Beat]")
        
        for i, audio_path in enumerate(self.queue):
            if self.should_cancel:
                self.results.append({"file": audio_path, "status": "cancelled"})
                continue
            
            self.current_index = i
            filename = Path(audio_path).stem
            output_name = naming_template.replace("{BeatTitle}", filename) + ".mp4"
            output_path = os.path.join(output_dir, output_name)
            
            if item_callback:
                item_callback(i, filename, "rendering")
            
            if progress_callback:
                overall = i / self.total_count
                progress_callback(overall, f"Rendering {i+1}/{self.total_count}: {filename}")
            
            try:
                def per_item_progress(p, s):
                    if progress_callback:
                        overall = (i + p) / self.total_count
                        progress_callback(overall, f"[{i+1}/{self.total_count}] {filename}: {s}")
                
                engine.render_video(
                    audio_path=audio_path,
                    image_path=image_path,
                    output_path=output_path,
                    progress_callback=per_item_progress,
                    beat_title=filename,
                    **render_kwargs
                )
                
                self.results.append({
                    "file": audio_path,
                    "output": output_path,
                    "status": "success"
                })
                
                if item_callback:
                    item_callback(i, filename, "complete")
                    
            except Exception as e:
                self.results.append({
                    "file": audio_path,
                    "status": "error",
                    "error": str(e)
                })
                if item_callback:
                    item_callback(i, filename, f"error: {str(e)[:50]}")
        
        self.is_running = False
        
        if progress_callback:
            progress_callback(1.0, f"Batch complete: {self._count_success()}/{self.total_count} successful")
        
        if complete_callback:
            complete_callback(self.results)
    
    def process_async(self, image_path: str, output_dir: str, **kwargs):
        """Run batch processing in a background thread."""
        thread = threading.Thread(
            target=self.process,
            args=(image_path, output_dir),
            kwargs=kwargs,
            daemon=True
        )
        thread.start()
        return thread
    
    def _count_success(self):
        """Count successful renders."""
        return sum(1 for r in self.results if r.get("status") == "success")
    
    def get_results_summary(self):
        """Get a summary of batch results."""
        success = self._count_success()
        errors = sum(1 for r in self.results if r.get("status") == "error")
        cancelled = sum(1 for r in self.results if r.get("status") == "cancelled")
        
        return {
            "total": self.total_count,
            "success": success,
            "errors": errors,
            "cancelled": cancelled,
            "results": self.results
        }
