"""
Drag and Drop Handler - Enables file drag-and-drop on Windows.
Uses tkinterdnd2 if available, otherwise falls back to a polling approach.
"""

import os
import sys
import tkinter as tk


def setup_drag_drop(widget, callback, file_types=None):
    """
    Set up drag and drop for a widget.
    
    On Windows without tkinterdnd2, we use a workaround with 
    the Windows shell integration.
    
    Args:
        widget: The tkinter widget to enable drop on
        callback: Function(file_path) called when a file is dropped
        file_types: List of allowed extensions (e.g., ['.wav', '.mp3'])
    """
    try:
        # Try tkinterdnd2 first
        import tkinterdnd2
        
        widget.drop_target_register(tkinterdnd2.DND_FILES)
        
        def on_drop(event):
            files = widget.tk.splitlist(event.data)
            for f in files:
                f = f.strip('{}')  # Windows paths with spaces
                if file_types:
                    ext = os.path.splitext(f)[1].lower()
                    if ext in file_types:
                        callback(f)
                else:
                    callback(f)
        
        widget.dnd_bind('<<Drop>>', on_drop)
        return True
        
    except ImportError:
        # Fallback: No native drag-drop, rely on file browser buttons
        # The UI already has browse buttons as fallback
        return False


class FileDropTarget:
    """
    A visual drop target that accepts files via browse dialog.
    Acts as a fallback when native DnD is not available.
    """
    
    def __init__(self, parent, label_text, file_types, callback):
        self.callback = callback
        self.file_types = file_types
        self.parent = parent
    
    def browse(self):
        """Open file browser dialog."""
        from tkinter import filedialog
        
        filetypes = []
        if self.file_types:
            ext_str = " ".join(f"*{ext}" for ext in self.file_types)
            filetypes.append(("Supported Files", ext_str))
        filetypes.append(("All Files", "*.*"))
        
        path = filedialog.askopenfilename(filetypes=filetypes)
        if path:
            self.callback(path)
            return path
        return None
    
    def browse_multiple(self):
        """Open file browser for multiple files."""
        from tkinter import filedialog
        
        filetypes = []
        if self.file_types:
            ext_str = " ".join(f"*{ext}" for ext in self.file_types)
            filetypes.append(("Supported Files", ext_str))
        filetypes.append(("All Files", "*.*"))
        
        paths = filedialog.askopenfilenames(filetypes=filetypes)
        results = []
        for path in paths:
            if path:
                self.callback(path)
                results.append(path)
        return results
