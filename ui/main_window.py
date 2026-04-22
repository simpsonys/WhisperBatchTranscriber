import json
import queue
import threading
from dataclasses import asdict
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
import tkinter as tk
from typing import List, Optional

try:
    import ctranslate2
except ImportError:
    ctranslate2 = None

try:
    import tkinterdnd2
    from tkinterdnd2 import DND_FILES
    RootTk = tkinterdnd2.Tk
except ImportError:
    DND_FILES = None
    RootTk = tk.Tk

from core.config import (APP_NAME, BG_COLOR, COMPUTE_TYPES, CONFIG_FILE,
                           DEVICES, FIELD_BG, FG_COLOR, MODELS, ACCENT_COLOR)
from core.models import QueueItem
from transcription.worker import TranscriptionWorker
from ui.styles import setup_dark_theme


class App(RootTk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"🎙️ {APP_NAME}")
        self.geometry("1200x780")
        self.minsize(1080, 680)

        self.configure(bg=BG_COLOR)

        self.worker_thread: Optional[threading.Thread] = None
        self.transcription_worker: Optional[TranscriptionWorker] = None
        self.ui_queue: "queue.Queue[tuple]" = queue.Queue()
        self.items: List[QueueItem] = []

        setup_dark_theme()
        self._build_ui()
        self._load_config()
        # Windows 타이틀바 다크 모드 (Windows 10 빌드 18985+)
        try:
            self.update()
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            DWMWA_USE_IMMERSIVE_DARK_MODE = 20
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE,
                ctypes.byref(ctypes.c_int(1)), ctypes.sizeof(ctypes.c_int)
            )
        except Exception:
            pass
        self.after(100, self._poll_ui_queue)

    def _lf(self, parent, title: str) -> tk.LabelFrame:
        """회색 시스템 테마 없이 완전한 다크 LabelFrame 생성"""
        return tk.LabelFrame(
            parent, text=f"  {title}  ",
            bg=BG_COLOR, fg=ACCENT_COLOR,
            font=("Segoe UI", 9, "bold"),
            relief="solid", bd=1,
            padx=10, pady=8,
        )

    def _lbl(self, parent, text: str) -> tk.Label:
        return tk.Label(parent, text=text, bg=BG_COLOR, fg=FG_COLOR, font=("Segoe UI", 9))

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self.rowconfigure(3, weight=1)

        # ── Transcription Options ──────────────────────────────────────────
        top = self._lf(self, "⚙  Transcription Options")
        top.grid(row=0, column=0, sticky="nsew", padx=12, pady=(12, 6))
        for i in range(8):
            top.columnconfigure(i, weight=1)

        self._lbl(top, "Model").grid(row=0, column=0, sticky="w", padx=4, pady=6)
        self.model_var = tk.StringVar(value="medium")
        model_combo = ttk.Combobox(top, textvariable=self.model_var, values=MODELS, state="readonly", width=14)
        model_combo.grid(row=0, column=1, sticky="ew", padx=4, pady=6)

        self._lbl(top, "Device").grid(row=0, column=2, sticky="w", padx=4, pady=6)
        self.device_var = tk.StringVar(value="cpu")
        device_combo = ttk.Combobox(top, textvariable=self.device_var, values=DEVICES, state="readonly", width=8)
        device_combo.grid(row=0, column=3, sticky="ew", padx=4, pady=6)
        device_combo.bind("<<ComboboxSelected>>", self._on_device_changed)

        self._lbl(top, "Compute Type").grid(row=0, column=4, sticky="w", padx=4, pady=6)
        self.compute_type_var = tk.StringVar(value="int8")
        self.compute_type_combo = ttk.Combobox(top, textvariable=self.compute_type_var, state="readonly", width=14)
        self.compute_type_combo.grid(row=0, column=5, sticky="ew", padx=4, pady=6)

        self._lbl(top, "Language").grid(row=0, column=6, sticky="w", padx=4, pady=6)
        self.language_var = tk.StringVar(value="ko")
        lang_entry = ttk.Entry(top, textvariable=self.language_var, width=8)
        lang_entry.grid(row=0, column=7, sticky="ew", padx=4, pady=6)

        self._lbl(top, "Initial Prompt").grid(row=1, column=0, sticky="w", padx=4, pady=6)
        self.initial_prompt_var = tk.StringVar(value="")
        prompt_entry = ttk.Entry(top, textvariable=self.initial_prompt_var)
        prompt_entry.grid(row=1, column=1, columnspan=5, sticky="ew", padx=4, pady=6)

        self.timestamps_var = tk.BooleanVar(value=False)
        checkbox = tk.Checkbutton(
            top, text="Include timestamps in TXT",
            variable=self.timestamps_var,
            bg=BG_COLOR, fg=FG_COLOR,
            selectcolor=FIELD_BG,
            activebackground=BG_COLOR, activeforeground=ACCENT_COLOR,
            font=("Segoe UI", 9), borderwidth=0, highlightthickness=0,
            cursor="hand2",
        )
        checkbox.grid(row=1, column=6, columnspan=2, sticky="w", padx=4, pady=6)

        # ── Button row ────────────────────────────────────────────────────
        actions = tk.Frame(self, bg=BG_COLOR)
        actions.grid(row=1, column=0, sticky="ew", padx=12, pady=4)
        actions.columnconfigure(7, weight=1)

        ttk.Button(actions, text="Add Files",        command=self.add_files).grid(row=0, column=0, padx=3, pady=4)
        ttk.Button(actions, text="Remove",           command=self.remove_selected).grid(row=0, column=1, padx=3, pady=4)
        ttk.Button(actions, text="Set Output Folder",command=self.bulk_set_output_folder).grid(row=0, column=2, padx=3, pady=4)
        ttk.Button(actions, text="Auto Name",        command=self.auto_name_selected).grid(row=0, column=3, padx=3, pady=4)
        ttk.Button(actions, text="▶  Start",  style="Success.TButton", command=self.start_transcription).grid(row=0, column=4, padx=3, pady=4)
        ttk.Button(actions, text="⏹  Stop",   style="Danger.TButton",  command=self.stop_transcription).grid(row=0, column=5, padx=3, pady=4)
        ttk.Button(actions, text="Save Project", style="Primary.TButton", command=self.save_project).grid(row=0, column=6, padx=3, pady=4)
        ttk.Button(actions, text="Load Project", style="Primary.TButton", command=self.load_project).grid(row=0, column=7, sticky="e", padx=3, pady=4)

        # ── File Queue ────────────────────────────────────────────────────
        queue_frame = self._lf(self, "File Queue")
        queue_frame.grid(row=2, column=0, sticky="nsew", padx=12, pady=6)
        queue_frame.rowconfigure(0, weight=1)
        queue_frame.columnconfigure(0, weight=1)

        columns = ("input", "output", "status", "progress")
        self.tree = ttk.Treeview(queue_frame, columns=columns, show="headings", selectmode="extended", height=15)
        self.tree.heading("input",    text="Input File")
        self.tree.heading("output",   text="Output TXT")
        self.tree.heading("status",   text="Status")
        self.tree.heading("progress", text="Progress")
        self.tree.column("input",    width=380)
        self.tree.column("output",   width=380)
        self.tree.column("status",   width=130, anchor="center")
        self.tree.column("progress", width=110, anchor="center")
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<Double-1>", self.on_tree_double_click)

        self.tree.tag_configure("odd",  background=FIELD_BG)
        self.tree.tag_configure("even", background="#20272f")

        yscroll = ttk.Scrollbar(queue_frame, orient="vertical", command=self.tree.yview)
        yscroll.grid(row=0, column=1, sticky="ns", padx=(2, 0))
        self.tree.configure(yscrollcommand=yscroll.set)

        if DND_FILES is not None:
            self.tree.drop_target_register(DND_FILES)
            self.tree.dnd_bind('<<Drop>>', self._on_drop_files)

        # ── Bottom: status + progress + log ───────────────────────────────
        bottom = tk.Frame(self, bg=BG_COLOR)
        bottom.grid(row=3, column=0, sticky="nsew", padx=12, pady=(4, 12))
        bottom.columnconfigure(0, weight=1)
        bottom.rowconfigure(2, weight=1)

        status_frame = tk.Frame(bottom, bg=BG_COLOR)
        status_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        status_frame.columnconfigure(1, weight=1)
        tk.Label(status_frame, text="●", fg=ACCENT_COLOR, bg=BG_COLOR, font=("Segoe UI", 10)).grid(row=0, column=0, padx=(0, 6))
        self.current_file_var = tk.StringVar(value="Idle")
        tk.Label(status_frame, textvariable=self.current_file_var, fg=FG_COLOR, bg=BG_COLOR,
                 font=("Segoe UI", 9), anchor="w").grid(row=0, column=1, sticky="ew")

        self.total_progress = ttk.Progressbar(bottom, mode="determinate", length=300)
        self.total_progress.grid(row=1, column=0, sticky="ew", pady=(0, 6))

        self.log = tk.Text(
            bottom, wrap="word", height=10,
            bg=BG_COLOR, fg=FG_COLOR,
            insertbackground=FG_COLOR, selectbackground="#1f3452",
            relief="flat", borderwidth=0,
            font=("Consolas", 9), padx=10, pady=8,
        )
        self.log.grid(row=2, column=0, sticky="nsew")
        log_scroll = ttk.Scrollbar(bottom, orient="vertical", command=self.log.yview)
        log_scroll.grid(row=2, column=1, sticky="ns", padx=(2, 0))
        self.log.configure(yscrollcommand=log_scroll.set)

        self.log.tag_configure("error",   foreground="#f85149")
        self.log.tag_configure("success", foreground="#3fb950")
        self.log.tag_configure("accent",  foreground=ACCENT_COLOR)

        self._on_device_changed()

    def _on_device_changed(self, event=None) -> None:
        device = self.device_var.get()
        values = COMPUTE_TYPES.get(device, ["int8"])
        self.compute_type_combo["values"] = values
        if self.compute_type_var.get() not in values:
            self.compute_type_var.set(values[0])

    def log_message(self, message: str) -> None:
        self.log.insert("end", message + "\n")
        self.log.see("end")

    def add_files(self) -> None:
        paths = filedialog.askopenfilenames(
            title="Select audio/video files",
            filetypes=[("Media Files", "*.mp3 *.wav *.m4a *.aac *.flac *.ogg *.wma *.mp4 *.mkv *.mov"),
                       ("All Files", "*.*")],
        )
        if not paths:
            return
        self._add_paths_to_queue(paths)

    def _add_paths_to_queue(self, paths) -> None:
        """Add multiple file paths to the queue"""
        count = 0
        for path in paths:
            path_str = str(path).strip('{}')
            if Path(path_str).is_file():
                self.items.append(
                    QueueItem(input_path=path_str, output_path=str(Path(path_str).with_suffix(".txt"))))
                count += 1
        if count > 0:
            self.refresh_tree()
            self.log_message(f"Added {count} file(s).")

    def _on_drop_files(self, event) -> None:
        if not event.data:
            return
        paths = self.tk.splitlist(event.data)
        self._add_paths_to_queue(paths)

    def refresh_tree(self) -> None:
        self.tree.delete(*self.tree.get_children())
        for i, item in enumerate(self.items):
            tag = "even" if i % 2 == 0 else "odd"
            self.tree.insert("", "end", tags=(tag,),
                             values=(item.input_path, item.output_path, item.status, f"{item.progress:.0f}%"))

    def remove_selected(self) -> None:
        selected = set(self.tree.selection())
        if not selected:
            return
        kept = []
        for iid, item in zip(self.tree.get_children(), self.items):
            if iid not in selected:
                kept.append(item)
        self.items = kept
        self.refresh_tree()

    def auto_name_selected(self) -> None:
        selected_ids = set(self.tree.selection()) or set(self.tree.get_children())
        suffix = self.model_var.get().replace("/", "_")
        for iid, item in zip(self.tree.get_children(), self.items):
            if iid in selected_ids:
                p = Path(item.input_path)
                item.output_path = str(p.with_name(f"{p.stem}_{suffix}.txt"))
        self.refresh_tree()

    def bulk_set_output_folder(self) -> None:
        folder = filedialog.askdirectory(title="Select output folder")
        if not folder:
            return
        for item in self.items:
            item.output_path = str(Path(folder) / Path(item.output_path).name)
        self.refresh_tree()

    def on_tree_double_click(self, event) -> None:
        if self.tree.identify_region(event.x, event.y) != "cell":
            return
        row_id = self.tree.identify_row(event.y)
        column = self.tree.identify_column(event.x)
        if not row_id or column != "#2":
            return
        x, y, width, height = self.tree.bbox(row_id, column)
        value = self.tree.set(row_id, column)
        entry = ttk.Entry(self.tree)
        entry.insert(0, value)
        entry.place(x=x, y=y, width=width, height=height)
        entry.focus_set()

        def save_edit(event=None):
            idx = list(self.tree.get_children()).index(row_id)
            new_value = entry.get().strip()
            if new_value:
                self.items[idx].output_path = new_value
                self.refresh_tree()
            entry.destroy()

        entry.bind("<Return>", save_edit)
        entry.bind("<FocusOut>", save_edit)

    def start_transcription(self) -> None:
        if self.worker_thread and self.worker_thread.is_alive():
            messagebox.showwarning(APP_NAME, "Transcription is already running.")
            return
        if not self.items:
            messagebox.showwarning(APP_NAME, "No files in queue.")
            return

        self.total_progress.configure(mode="indeterminate")
        self.total_progress.start(15)
        self.current_file_var.set("Initializing and loading model... Please wait.")

        self.transcription_worker = TranscriptionWorker(
            self.ui_queue, self.model_var, self.device_var, self.compute_type_var,
            self.language_var, self.initial_prompt_var, self.timestamps_var, self.items
        )
        self.worker_thread = threading.Thread(target=self.transcription_worker.run, daemon=True)
        self.worker_thread.start()

    def stop_transcription(self) -> None:
        if self.transcription_worker:
            self.transcription_worker.stop_requested = True
            self.log_message("Stop requested. Current file will finish first.")

    def _poll_ui_queue(self) -> None:
        try:
            while True:
                kind, *rest = self.ui_queue.get_nowait()
                if kind == "log":
                    self.log_message(rest[0])
                elif kind == "current_file":
                    self.current_file_var.set(rest[0])
                if rest[0] == "Idle" and str(self.total_progress.cget("mode")) == "indeterminate":
                    self.total_progress.stop()
                    self.total_progress.configure(mode="determinate")
                elif kind == "item_status":
                    idx, status = rest
                    self.items[idx].status = status
                    self.refresh_tree()
                elif kind == "item_progress":
                    idx, progress = rest
                    self.items[idx].progress = progress
                    self.refresh_tree()
                if str(self.total_progress.cget("mode")) == "indeterminate":
                    self.total_progress.stop()
                    self.total_progress.configure(mode="determinate")
                elif kind == "show_error":
                    if len(rest) >= 2:
                        title, message = rest[:2]
                    else:
                        title = "Error"
                        message = rest[0] if rest else "Unknown Error"
                    messagebox.showerror(title, message)
                    if str(self.total_progress.cget("mode")) == "indeterminate":
                        self.total_progress.stop()
                        self.total_progress.configure(mode="determinate")
                elif kind == "total_progress":
                    if str(self.total_progress.cget("mode")) == "indeterminate":
                        self.total_progress.stop()
                        self.total_progress.configure(mode="determinate")
                    self.total_progress["value"] = rest[0]
        except queue.Empty:
            pass
        self.after(100, self._poll_ui_queue)

    def save_project(self) -> None:
        path = filedialog.asksaveasfilename(title="Save project", defaultextension=".json",
                                            filetypes=[("JSON Files", "*.json")])
        if not path:
            return
        payload = {
            "model": self.model_var.get(),
            "device": self.device_var.get(),
            "compute_type": self.compute_type_var.get(),
            "language": self.language_var.get(),
            "initial_prompt": self.initial_prompt_var.get(),
            "include_timestamps": self.timestamps_var.get(),
            "items": [asdict(item) for item in self.items],
        }
        Path(path).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        self.log_message(f"Project saved: {path}")
        self._save_config()

    def load_project(self) -> None:
        path = filedialog.askopenfilename(title="Load project", filetypes=[("JSON Files", "*.json")])
        if not path:
            return
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        self.model_var.set(payload.get("model", "medium"))
        self.device_var.set(payload.get("device", "cpu"))
        self._on_device_changed()
        self.compute_type_var.set(payload.get("compute_type", self.compute_type_var.get()))
        self.language_var.set(payload.get("language", "ko"))
        self.initial_prompt_var.set(payload.get("initial_prompt", ""))
        self.timestamps_var.set(payload.get("include_timestamps", False))
        self.items = [QueueItem(**item) for item in payload.get("items", [])]
        self.refresh_tree()
        self.log_message(f"Project loaded: {path}")
        self._save_config()

    def _save_config(self) -> None:
        payload = {
            "model": self.model_var.get(),
            "device": self.device_var.get(),
            "compute_type": self.compute_type_var.get(),
            "language": self.language_var.get(),
            "initial_prompt": self.initial_prompt_var.get(),
            "include_timestamps": self.timestamps_var.get(),
        }
        try:
            CONFIG_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _load_config(self) -> None:
        try:
            if CONFIG_FILE.exists():
                payload = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
                self.model_var.set(payload.get("model", "medium"))

                device = payload.get("device", "cpu")
                if device == "cuda" and ctranslate2 is not None:
                    try:
                        # Check if CUDA is actually available
                        if ctranslate2.get_cuda_device_count() == 0:
                            device = "cpu"
                            messagebox.showwarning("CUDA Mismatch",
                                                   "CUDA device was selected, but no compatible device was found. Defaulting to CPU.")
                    except Exception as e:
                        device = "cpu"
                        messagebox.showwarning("CUDA Not Found",
                                               f"CUDA device was selected, but the required libraries could not be loaded. Defaulting to CPU.\n\nError: {e}")
                elif device == "cuda" and ctranslate2 is None:
                    device = "cpu"
                    messagebox.showwarning("ctranslate2 Not Found",
                                           "CUDA device was selected, but the ctranslate2 library is missing. Defaulting to CPU.")


                self.device_var.set(device)
                self._on_device_changed()
                self.compute_type_var.set(payload.get("compute_type", self.compute_type_var.get()))
                self.language_var.set(payload.get("language", "ko"))
                self.initial_prompt_var.set(payload.get("initial_prompt", ""))
                self.timestamps_var.set(payload.get("include_timestamps", False))
        except Exception:
            pass

    def destroy(self) -> None:
        self._save_config()
        super().destroy()
