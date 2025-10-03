import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import threading
import os
from transcriber import KazakhTranscriber

try:
    from gemini_summarizer import GeminiSummarizer
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    DND_AVAILABLE = True
except ImportError:
    DND_AVAILABLE = False

try:
    from ttkthemes import ThemedStyle
    THEMES_AVAILABLE = True
except ImportError:
    THEMES_AVAILABLE = False

class KazakhSTTApp:
    def __init__(self, root):
        self.root = root
        self.root.title("TG: @taktoPython")
        self.root.geometry("1000x800")
        self.root.resizable(True, True)
        self.root.minsize(600, 500)
        
        self.transcriber = None
        self.summarizer = None
        self.current_file = None
        
        if THEMES_AVAILABLE:
            self.style = ThemedStyle(root)
            self.style.set_theme("arc")
        
        self.setup_styles()
        
        self.setup_ui()
        self.setup_drag_drop()
        self.load_model()
        self.load_summarizer()
    
    def setup_styles(self):
        if not THEMES_AVAILABLE:
            return
        
        self.style.configure("Primary.TButton",
                            font=('Segoe UI', 10, 'bold'),
                            padding=10)
        
        self.style.configure("Secondary.TButton",
                            font=('Segoe UI', 9),
                            padding=8)
        
        self.style.configure("Accent.TButton",
                            font=('Segoe UI', 9, 'bold'),
                            padding=8)
        
        self.style.configure("Custom.Horizontal.TProgressbar",
                            troughcolor='#e0e0e0',
                            background='#2196F3')
        
        self.style.configure("Title.TLabel",
                            font=('Segoe UI', 12, 'bold'))
        
        self.style.configure("Status.TLabel",
                            font=('Segoe UI', 9),
                            padding=10)

    def setup_ui(self):
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(3, weight=1)
        
        input_frame = ttk.Labelframe(main_frame, text="🎤 Audio Input", padding="15")
        input_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 15))
        input_frame.columnconfigure(1, weight=1)
        
        ttk.Label(input_frame, text="Audio File Path:", style="Title.TLabel").grid(row=0, column=0, sticky=tk.W, pady=(0, 10))
        
        file_frame = ttk.Frame(input_frame)
        file_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        file_frame.columnconfigure(0, weight=1)
        
        self.file_path_var = tk.StringVar()
        self.file_path_entry = ttk.Entry(file_frame, textvariable=self.file_path_var, font=('Segoe UI', 10))
        self.file_path_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))
        self.file_path_entry.bind('<Return>', self.validate_manual_path)
        self.file_path_entry.bind('<FocusOut>', self.validate_manual_path)
        
        self.browse_button = ttk.Button(file_frame, text="📁 Browse", command=self.browse_file, style="Secondary.TButton")
        self.browse_button.grid(row=0, column=1, padx=(0, 0))
        
        self.file_info_var = tk.StringVar()
        drag_hint = " • Drag & Drop files here" if DND_AVAILABLE else ""
        self.file_info_var.set(f"Paste file path or click Browse{drag_hint} • Supports: WAV, MP3, M4A, FLAC")
        self.file_info_label = ttk.Label(file_frame, textvariable=self.file_info_var, foreground="gray", font=('Segoe UI', 9))
        self.file_info_label.grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=(5, 0))
        
        separator1 = ttk.Separator(main_frame, orient='horizontal')
        separator1.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        
        self.transcribe_button = ttk.Button(main_frame, text="🎤 Transcribe", command=self.transcribe_audio, state="disabled", style="Primary.TButton")
        self.transcribe_button.grid(row=2, column=0, columnspan=2, pady=15)
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, maximum=100, style="Custom.Horizontal.TProgressbar")
        self.progress_bar.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 15))
        
        output_frame = ttk.Labelframe(main_frame, text="📄 Transcription Output", padding="15")
        output_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 15))
        output_frame.columnconfigure(0, weight=1)
        output_frame.rowconfigure(0, weight=1)
        
        text_inner = ttk.Frame(output_frame)
        text_inner.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        text_inner.columnconfigure(0, weight=1)
        text_inner.rowconfigure(0, weight=1)
        
        self.text_area = tk.Text(text_inner, wrap=tk.WORD, height=15, font=('Consolas', 10), bg='#f8f9fa', relief='solid', bd=1)
        scrollbar = ttk.Scrollbar(text_inner, orient="vertical", command=self.text_area.yview)
        self.text_area.configure(yscrollcommand=scrollbar.set)
        
        self.text_area.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        button_frame = ttk.Frame(output_frame)
        button_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(15, 0))
        
        self.copy_button = ttk.Button(button_frame, text="📋 Copy", command=self.copy_text, state="disabled", style="Secondary.TButton")
        self.copy_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.save_button = ttk.Button(button_frame, text="💾 Save", command=self.save_text, state="disabled", style="Secondary.TButton")
        self.save_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.summarize_button = ttk.Button(button_frame, text="✨ Summarize", command=self.summarize_text, state="disabled", style="Accent.TButton")
        self.summarize_button.pack(side=tk.LEFT)
        
        separator2 = ttk.Separator(main_frame, orient='horizontal')
        separator2.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        
        self.status_var = tk.StringVar()
        self.status_var.set("Ready")
        self.status_label = ttk.Label(main_frame, textvariable=self.status_var, style="Status.TLabel", relief="solid", padding="10 5")
        self.status_label.grid(row=6, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
    
    def setup_drag_drop(self):
        if DND_AVAILABLE:
            self.root.drop_target_register(DND_FILES)
            self.root.dnd_bind('<<Drop>>', self.on_file_drop)
            self.root.dnd_bind('<<DragEnter>>', self.on_drag_enter)
            self.root.dnd_bind('<<DragLeave>>', self.on_drag_leave)
    
    def on_drag_enter(self, event):
        self.file_info_var.set("🎯 Drop audio file here...")
        try:
            self.root.configure(bg="#e3f2fd")
            self.root.configure(relief="solid", bd=2)
        except tk.TclError:
            self.root.configure(bg="#b3e5fc")
    
    def on_drag_leave(self, event):
        drag_hint = " • Drag & Drop files here" if DND_AVAILABLE else ""
        self.file_info_var.set(f"Paste file path or click Browse{drag_hint} • Supports: WAV, MP3, M4A, FLAC")
        try:
            self.root.configure(bg="SystemButtonFace")
            self.root.configure(relief="flat", bd=0)
        except tk.TclError:
            self.root.configure(bg="#f0f0f0")
    
    def on_file_drop(self, event):
        files = self.root.tk.splitlist(event.data)
        if files:
            file_path = files[0]
            
            if os.path.isfile(file_path):
                supported_extensions = ['.wav', '.mp3', '.m4a', '.flac']
                file_ext = os.path.splitext(file_path.lower())[1]
                
                if file_ext in supported_extensions:
                    self.set_selected_file(file_path)
                    self.file_info_var.set(f"✅ File dropped: {os.path.basename(file_path)}")
                else:
                    self.file_info_var.set(f"❌ Unsupported format: {file_ext} • Use: WAV, MP3, M4A, FLAC")
            else:
                self.file_info_var.set("❌ Invalid file dropped")
        
        try:
            self.root.configure(bg="SystemButtonFace")
            self.root.configure(relief="flat", bd=0)
        except tk.TclError:
            self.root.configure(bg="#f0f0f0")
    
    def load_model(self):
        self.status_var.set("Loading model...")
        self.progress_var.set(0)
        
        def load_thread():
            try:
                self.transcriber = KazakhTranscriber()
                self.root.after(0, self.model_loaded)
            except Exception as e:
                error_msg = f"Failed to load model: {str(e)}"
                self.root.after(0, lambda msg=error_msg: self.show_error(msg))
        
        threading.Thread(target=load_thread, daemon=True).start()
    
    def model_loaded(self):
        self.status_var.set("Model loaded. Ready to transcribe.")
        self.status_label.configure(foreground="green")
        self.progress_var.set(0)
        self.progress_bar.configure(mode='determinate')
    
    def browse_file(self):
        filetypes = [
            ("Audio Files", "*.wav *.mp3 *.m4a *.flac"),
            ("WAV Audio", "*.wav"),
            ("MP3 Audio", "*.mp3"),
            ("M4A Audio", "*.m4a"),
            ("FLAC Audio", "*.flac")
        ]
        
        initial_dir = None
        if self.current_file and os.path.exists(os.path.dirname(self.current_file)):
            initial_dir = os.path.dirname(self.current_file)
        elif os.path.exists(os.path.expanduser("~/Downloads")):
            initial_dir = os.path.expanduser("~/Downloads")
        else:
            initial_dir = os.path.expanduser("~")
        
        filename = filedialog.askopenfilename(
            title="Select Audio File",
            filetypes=filetypes,
            initialdir=initial_dir,
            initialfile=""
        )
        
        if filename:
            self.set_selected_file(filename)
    
    def validate_manual_path(self, event=None):
        path = self.file_path_var.get().strip()
        if path and os.path.isfile(path):
            supported_extensions = ['.wav', '.mp3', '.m4a', '.flac']
            file_ext = os.path.splitext(path.lower())[1]
            
            if file_ext in supported_extensions:
                self.set_selected_file(path)
            else:
                self.file_info_var.set(f"❌ Unsupported format: {file_ext} • Use: WAV, MP3, M4A, FLAC")
                self.current_file = None
                self.transcribe_button.config(state="disabled")
        elif path:
            self.file_info_var.set("❌ File not found • Check the path and try again")
            self.current_file = None
            self.transcribe_button.config(state="disabled")
    
    def set_selected_file(self, filepath):
        self.current_file = filepath
        self.file_path_var.set(filepath)
        
        filename = os.path.basename(filepath)
        file_size = os.path.getsize(filepath)
        size_mb = file_size / (1024 * 1024)
        
        self.file_info_var.set(f"✅ {filename} ({size_mb:.1f} MB)")
        self.transcribe_button.config(state="normal")
    
    def transcribe_audio(self):
        if not self.current_file or not self.transcriber:
            if not self.transcriber:
                self.show_error("Model not loaded yet. Please wait for model to load.")
            return
        
        self.transcribe_button.config(state="disabled")
        self.copy_button.config(state="disabled")
        self.save_button.config(state="disabled")
        self.text_area.delete(1.0, tk.END)
        self.progress_var.set(0)
        self.status_var.set("Transcribing...")
        
        def transcribe_thread():
            try:
                def progress_callback(progress):
                    self.root.after(0, lambda p=progress: self.progress_var.set(p))
                
                result = self.transcriber.transcribe(self.current_file, progress_callback)
                self.root.after(0, lambda r=result: self.transcription_complete(r))
            except Exception as e:
                error_msg = str(e)
                self.root.after(0, lambda msg=error_msg: self.transcription_error(msg))
        
        threading.Thread(target=transcribe_thread, daemon=True).start()
    
    def transcription_complete(self, text):
        self.text_area.delete(1.0, tk.END)
        self.text_area.insert(1.0, text)
        self.progress_var.set(100)
        self.status_var.set("Transcription complete")
        
        self.transcribe_button.config(state="normal")
        self.copy_button.config(state="normal")
        self.save_button.config(state="normal")
        
        if GEMINI_AVAILABLE and self.summarizer and self.summarizer.is_available():
            self.summarize_button.config(state="normal")
    
    def transcription_error(self, error_msg):
        self.show_error(f"Transcription failed: {error_msg}")
        self.progress_var.set(0)
        self.status_var.set("Ready")
        self.status_label.configure(foreground="red")
        self.transcribe_button.config(state="normal")
        self.progress_bar.configure(mode='determinate')
    
    def copy_text(self):
        text = self.text_area.get(1.0, tk.END).strip()
        if text:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            self.status_var.set("Text copied to clipboard")
            self.status_label.configure(foreground="green")
    
    def save_text(self):
        text = self.text_area.get(1.0, tk.END).strip()
        if not text:
            return
        
        filename = filedialog.asksaveasfilename(
            title="Save Transcription",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(text)
                self.status_var.set(f"Text saved to {os.path.basename(filename)}")
                self.status_label.configure(foreground="green")
            except Exception as e:
                self.show_error(f"Failed to save file: {str(e)}")
    
    def load_summarizer(self):
        if not GEMINI_AVAILABLE:
            return
        
        def load_thread():
            try:
                self.summarizer = GeminiSummarizer()
                self.root.after(0, self.summarizer_loaded)
            except Exception as e:
                error_msg = f"Failed to load Gemini summarizer: {str(e)}"
                self.root.after(0, lambda msg=error_msg: print(msg))
        
        threading.Thread(target=load_thread, daemon=True).start()
    
    def summarizer_loaded(self):
        if self.summarizer and self.summarizer.is_available():
            pass
        else:
            pass
    
    def summarize_text(self):
        if not self.summarizer or not self.summarizer.is_available():
            self.prompt_for_api_key()
            return
        
        current_text = self.text_area.get(1.0, tk.END).strip()
        if not current_text:
            self.show_error("No text to summarize")
            return
        
        self.summarize_button.config(state="disabled")
        self.progress_var.set(0)
        self.status_var.set("Generating summary...")
        
        def summarize_thread():
            try:
                if any(char in current_text for char in 'әғқңөұүһіё'):
                    language = "kk"
                elif any(char in current_text for char in 'ыъьэ'):
                    language = "ru"
                else:
                    language = "kk"
                
                result = self.summarizer.summarize_transcript(current_text, language)
                self.root.after(0, lambda r=result: self.summarization_complete(r))
            except Exception as e:
                error_msg = str(e)
                self.root.after(0, lambda msg=error_msg: self.summarization_error(msg))
        
        threading.Thread(target=summarize_thread, daemon=True).start()
    
    def summarization_complete(self, result):
        """Called when summarization is complete"""
        self.progress_var.set(100)
        self.progress_bar.configure(mode='determinate')
        
        if result['success']:
            # Create a new window to show the summary
            summary_window = tk.Toplevel(self.root)
            summary_window.title("✨ AI Summary")
            summary_window.geometry("1000x800")
            summary_window.minsize(500, 400)
            summary_window.resizable(True, True)
            
            # Apply theme to summary window
            if THEMES_AVAILABLE:
                summary_style = ThemedStyle(summary_window)
                summary_style.set_theme("arc")
            
            # Main frame
            main_frame = ttk.Frame(summary_window, padding="20")
            main_frame.pack(fill=tk.BOTH, expand=True)
            
            # Title
            title_label = ttk.Label(main_frame, text="AI Generated Summary", font=('Segoe UI', 14, 'bold'), style="Title.TLabel")
            title_label.pack(pady=(0, 15))
            
            # Summary text area
            text_frame = ttk.Frame(main_frame)
            text_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
            
            summary_text = tk.Text(text_frame, wrap=tk.WORD, font=('Segoe UI', 11), bg='#f8f9fa', relief='solid', bd=1)
            scrollbar = ttk.Scrollbar(text_frame, orient="vertical", command=summary_text.yview)
            summary_text.configure(yscrollcommand=scrollbar.set)
            
            summary_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            
            # Insert summary
            summary_text.insert(1.0, result['summary'])
            summary_text.config(state="disabled")
            
            button_frame = ttk.Frame(main_frame)
            button_frame.pack(pady=15)
            
            def copy_summary():
                summary_window.clipboard_clear()
                summary_window.clipboard_append(result['summary'])
                self.status_var.set("Summary copied to clipboard")
                self.status_label.configure(foreground="green")
            
            copy_btn = ttk.Button(button_frame, text="📋 Copy Summary", command=copy_summary, style="Secondary.TButton")
            copy_btn.pack(side=tk.LEFT, padx=(0, 10))
            
            close_btn = ttk.Button(button_frame, text="❌ Close", command=summary_window.destroy, style="Secondary.TButton")
            close_btn.pack(side=tk.LEFT)
            
            stats = f"Summary generated ({result.get('word_count_summary', 0)} words from {result.get('word_count_original', 0)})"
            self.status_var.set(stats)
            self.status_label.configure(foreground="green")
            
        else:
            self.show_error(f"Summarization failed: {result['error']}")
            self.status_var.set("Ready")
        
        self.summarize_button.config(state="normal")
    
    def summarization_error(self, error_msg):
        self.show_error(f"Summarization failed: {error_msg}")
        self.progress_var.set(0)
        self.status_var.set("Ready")
        self.status_label.configure(foreground="red")
        self.summarize_button.config(state="normal")
        self.progress_bar.configure(mode='determinate')
    
    def show_error(self, message):
        messagebox.showerror("Error", message)
    
    def prompt_for_api_key(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("API Key Required")
        dialog.geometry("500x300")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Center the dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (dialog.winfo_screenheight() // 2) - (300 // 2)
        dialog.geometry(f"500x300+{x}+{y}")
        
        main_frame = ttk.Frame(dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        title_label = ttk.Label(main_frame, text="Google Gemini API Key Required", font=('Segoe UI', 12, 'bold'))
        title_label.pack(pady=(0, 10))
        
        info_text = """To use the AI summarization feature, you need a Google Gemini API key.

1. Visit: https://makersuite.google.com/app/apikey
2. Create a free API key
3. Paste it below and click Save

Your API key will be saved locally for future use."""
        
        info_label = ttk.Label(main_frame, text=info_text, wraplength=450, justify=tk.LEFT)
        info_label.pack(pady=(0, 15))
        
        ttk.Label(main_frame, text="API Key:").pack(anchor=tk.W)
        
        api_key_var = tk.StringVar()
        api_key_entry = ttk.Entry(main_frame, textvariable=api_key_var, width=60, show="*")
        api_key_entry.pack(fill=tk.X, pady=(5, 15))
        api_key_entry.focus()
        
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        def save_key():
            api_key = api_key_var.get().strip()
            if not api_key:
                messagebox.showerror("Error", "Please enter an API key")
                return
            
            if len(api_key) < 20:
                messagebox.showerror("Error", "Invalid API key format")
                return
            
            # Save to config.ini in the same directory as the executable
            import sys
            if getattr(sys, 'frozen', False):
                # Running as exe
                app_dir = os.path.dirname(sys.executable)
            else:
                # Running as script
                app_dir = os.path.dirname(os.path.abspath(__file__))
            
            config_path = os.path.join(app_dir, "config.ini")
            
            try:
                import configparser
                config = configparser.ConfigParser()
                config['API'] = {'GOOGLE_API_KEY': api_key}
                
                with open(config_path, 'w', encoding='utf-8') as f:
                    config.write(f)
                
                # Reload summarizer with new key
                if GEMINI_AVAILABLE:
                    from gemini_summarizer import GeminiSummarizer
                    self.summarizer = GeminiSummarizer(config_path)
                    
                    if self.summarizer.is_available():
                        messagebox.showinfo("Success", "API key saved successfully!\nSummarization feature is now available.")
                        dialog.destroy()
                        # Try summarization again
                        self.summarize_text()
                    else:
                        messagebox.showerror("Error", "Invalid API key. Please check and try again.")
                else:
                    messagebox.showerror("Error", "Gemini library not available")
                    
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save API key: {str(e)}")
        
        def cancel():
            dialog.destroy()
        
        save_btn = ttk.Button(button_frame, text="Save & Use", command=save_key)
        save_btn.pack(side=tk.RIGHT, padx=(5, 0))
        
        cancel_btn = ttk.Button(button_frame, text="Cancel", command=cancel)
        cancel_btn.pack(side=tk.RIGHT)
        
        # Bind Enter key to save
        api_key_entry.bind('<Return>', lambda e: save_key())

def main():
    if DND_AVAILABLE:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()
    
    if THEMES_AVAILABLE:
        style = ThemedStyle(root)
        style.set_theme("arc")
    
    app = KazakhSTTApp(root)
    try:
        root.mainloop()
    except KeyboardInterrupt:
        root.quit()

if __name__ == "__main__":
    main()