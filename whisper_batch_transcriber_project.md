# Whisper Batch Transcriber Project

아래는 Windows용 batch transcription GUI 프로젝트 전체본이다.

---

## `app.py`

```python
import json
import queue
import threading
import traceback
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Optional

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

try:
    import av
except Exception:
    av = None

from faster_whisper import WhisperModel

APP_NAME = "Whisper Batch Transcriber"
CONFIG_FILE = Path.home() / ".whisper_batch_transcriber.json"

MODELS = ["tiny", "base", "small", "medium", "large-v3", "large-v3-turbo"]
DEVICES = ["cpu", "cuda"]
COMPUTE_TYPES = {
    "cpu": ["int8", "int8_float32", "float32"],
    "cuda": ["float16", "int8_float16", "int8"],
}


@dataclass
class QueueItem:
    input_path: str
    output_path: str
    status: str = "Queued"
    progress: float = 0.0


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_NAME)
        self.geometry("1200x760")
        self.minsize(1080, 680)

        self.worker_thread: Optional[threading.Thread] = None
        self.stop_requested = False
        self.ui_queue: "queue.Queue[tuple]" = queue.Queue()
        self.items: List[QueueItem] = []
        self.model_cache = {}

        self._build_ui()
        self._load_config()
        self.after(100, self._poll_ui_queue)

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self.rowconfigure(3, weight=1)

        top = ttk.LabelFrame(self, text="Transcription Options")
        top.grid(row=0, column=0, sticky="nsew", padx=10, pady=(10, 6))
        for i in range(8):
            top.columnconfigure(i, weight=1)

        ttk.Label(top, text="Model").grid(row=0, column=0, sticky="w", padx=8, pady=8)
        self.model_var = tk.StringVar(value="medium")
        ttk.Combobox(top, textvariable=self.model_var, values=MODELS, state="readonly").grid(
            row=0, column=1, sticky="ew", padx=8, pady=8
        )

        ttk.Label(top, text="Device").grid(row=0, column=2, sticky="w", padx=8, pady=8)
        self.device_var = tk.StringVar(value="cpu")
        device_combo = ttk.Combobox(top, textvariable=self.device_var, values=DEVICES, state="readonly")
        device_combo.grid(row=0, column=3, sticky="ew", padx=8, pady=8)
        device_combo.bind("<<ComboboxSelected>>", self._on_device_changed)

        ttk.Label(top, text="Compute Type").grid(row=0, column=4, sticky="w", padx=8, pady=8)
        self.compute_type_var = tk.StringVar(value="int8")
        self.compute_type_combo = ttk.Combobox(top, textvariable=self.compute_type_var, state="readonly")
        self.compute_type_combo.grid(row=0, column=5, sticky="ew", padx=8, pady=8)

        ttk.Label(top, text="Language").grid(row=0, column=6, sticky="w", padx=8, pady=8)
        self.language_var = tk.StringVar(value="ko")
        ttk.Entry(top, textvariable=self.language_var).grid(row=0, column=7, sticky="ew", padx=8, pady=8)

        ttk.Label(top, text="Initial Prompt").grid(row=1, column=0, sticky="w", padx=8, pady=8)
        self.initial_prompt_var = tk.StringVar(value="")
        ttk.Entry(top, textvariable=self.initial_prompt_var).grid(row=1, column=1, columnspan=5, sticky="ew", padx=8, pady=8)

        self.timestamps_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text="Include timestamps in TXT", variable=self.timestamps_var).grid(
            row=1, column=6, columnspan=2, sticky="w", padx=8, pady=8
        )

        actions = ttk.Frame(self)
        actions.grid(row=1, column=0, sticky="ew", padx=10, pady=6)
        actions.columnconfigure(7, weight=1)

        ttk.Button(actions, text="Add Files", command=self.add_files).grid(row=0, column=0, padx=(0, 6))
        ttk.Button(actions, text="Remove Selected", command=self.remove_selected).grid(row=0, column=1, padx=6)
        ttk.Button(actions, text="Set Output Folder", command=self.bulk_set_output_folder).grid(row=0, column=2, padx=6)
        ttk.Button(actions, text="Auto Name", command=self.auto_name_selected).grid(row=0, column=3, padx=6)
        ttk.Button(actions, text="Start", command=self.start_transcription).grid(row=0, column=4, padx=6)
        ttk.Button(actions, text="Stop After Current", command=self.stop_transcription).grid(row=0, column=5, padx=6)
        ttk.Button(actions, text="Save Project", command=self.save_project).grid(row=0, column=6, padx=6)
        ttk.Button(actions, text="Load Project", command=self.load_project).grid(row=0, column=7, sticky="e")

        queue_frame = ttk.LabelFrame(self, text="File Queue")
        queue_frame.grid(row=2, column=0, sticky="nsew", padx=10, pady=6)
        queue_frame.rowconfigure(0, weight=1)
        queue_frame.columnconfigure(0, weight=1)

        columns = ("input", "output", "status", "progress")
        self.tree = ttk.Treeview(queue_frame, columns=columns, show="headings", selectmode="extended")
        self.tree.heading("input", text="Input File")
        self.tree.heading("output", text="Output TXT")
        self.tree.heading("status", text="Status")
        self.tree.heading("progress", text="Progress")
        self.tree.column("input", width=380)
        self.tree.column("output", width=380)
        self.tree.column("status", width=120, anchor="center")
        self.tree.column("progress", width=100, anchor="center")
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<Double-1>", self.on_tree_double_click)

        yscroll = ttk.Scrollbar(queue_frame, orient="vertical", command=self.tree.yview)
        yscroll.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=yscroll.set)

        bottom = ttk.Frame(self)
        bottom.grid(row=3, column=0, sticky="nsew", padx=10, pady=(6, 10))
        bottom.columnconfigure(0, weight=1)
        bottom.rowconfigure(2, weight=1)

        self.current_file_var = tk.StringVar(value="Idle")
        ttk.Label(bottom, textvariable=self.current_file_var).grid(row=0, column=0, sticky="w")

        self.total_progress = ttk.Progressbar(bottom, mode="determinate")
        self.total_progress.grid(row=1, column=0, sticky="ew", pady=(6, 8))

        self.log = tk.Text(bottom, wrap="word", height=14)
        self.log.grid(row=2, column=0, sticky="nsew")
        log_scroll = ttk.Scrollbar(bottom, orient="vertical", command=self.log.yview)
        log_scroll.grid(row=2, column=1, sticky="ns")
        self.log.configure(yscrollcommand=log_scroll.set)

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
            filetypes=[("Media Files", "*.mp3 *.wav *.m4a *.aac *.flac *.ogg *.wma *.mp4 *.mkv *.mov"), ("All Files", "*.*")],
        )
        if not paths:
            return
        for path in paths:
            self.items.append(QueueItem(input_path=path, output_path=str(Path(path).with_suffix(".txt"))))
        self.refresh_tree()
        self.log_message(f"Added {len(paths)} file(s).")

    def refresh_tree(self) -> None:
        self.tree.delete(*self.tree.get_children())
        for item in self.items:
            self.tree.insert("", "end", values=(item.input_path, item.output_path, item.status, f"{item.progress:.0f}%"))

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

        self.stop_requested = False
        self.total_progress["value"] = 0
        self.worker_thread = threading.Thread(target=self._worker_main, daemon=True)
        self.worker_thread.start()

    def stop_transcription(self) -> None:
        self.stop_requested = True
        self.log_message("Stop requested. Current file will finish first.")

    def _get_or_load_model(self, model_name: str, device: str, compute_type: str):
        key = (model_name, device, compute_type)
        if key not in self.model_cache:
            self.ui_queue.put(("log", f"Loading model: model={model_name}, device={device}, compute_type={compute_type}"))
            self.model_cache[key] = WhisperModel(model_name, device=device, compute_type=compute_type)
        return self.model_cache[key]

    def _worker_main(self) -> None:
        try:
            model = self._get_or_load_model(
                self.model_var.get().strip(),
                self.device_var.get().strip(),
                self.compute_type_var.get().strip(),
            )
            language = self.language_var.get().strip() or "ko"
            initial_prompt = self.initial_prompt_var.get().strip() or None
            include_timestamps = self.timestamps_var.get()

            total_files = len(self.items)
            completed = 0

            for idx, item in enumerate(self.items):
                if self.stop_requested:
                    self.ui_queue.put(("log", "Stopped before next file."))
                    break

                self.ui_queue.put(("current_file", f"[{idx+1}/{total_files}] {item.input_path}"))
                self.ui_queue.put(("item_status", idx, "Running"))
                self.ui_queue.put(("item_progress", idx, 0.0))

                try:
                    self._transcribe_one(model, item, idx, language, initial_prompt, include_timestamps, total_files, completed)
                    completed += 1
                    self.ui_queue.put(("item_status", idx, "Done"))
                    self.ui_queue.put(("item_progress", idx, 100.0))
                    self.ui_queue.put(("total_progress", completed / total_files * 100.0))
                    self.ui_queue.put(("log", f"Done: {item.output_path}"))
                except Exception as exc:
                    self.ui_queue.put(("item_status", idx, "Error"))
                    self.ui_queue.put(("log", f"Error: {item.input_path}\n{exc}\n{traceback.format_exc()}"))

            self.ui_queue.put(("current_file", "Idle"))
        except Exception as exc:
            self.ui_queue.put(("log", f"Fatal error\n{exc}\n{traceback.format_exc()}"))
            self.ui_queue.put(("current_file", "Idle"))

    def _transcribe_one(self, model, item: QueueItem, item_index: int, language: str, initial_prompt: Optional[str], include_timestamps: bool, total_files: int, completed_files: int) -> None:
        duration = self._get_media_duration(item.input_path)
        segments, info = model.transcribe(
            item.input_path,
            language=None if language.lower() == "auto" else language,
            vad_filter=True,
            beam_size=5,
            best_of=5,
            temperature=0.0,
            condition_on_previous_text=True,
            initial_prompt=initial_prompt,
        )

        output_path = Path(item.output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with output_path.open("w", encoding="utf-8", newline="\n") as f:
            for seg in segments:
                text = seg.text.strip()
                if not text:
                    continue
                if include_timestamps:
                    f.write(f"[{self._fmt_ts(seg.start)} - {self._fmt_ts(seg.end)}] {text}\n")
                else:
                    f.write(text + "\n")

                if duration and duration > 0:
                    file_pct = min(100.0, max(0.0, float(seg.end) / duration * 100.0))
                    total_pct = ((completed_files + (file_pct / 100.0)) / total_files) * 100.0
                    self.ui_queue.put(("item_progress", item_index, file_pct))
                    self.ui_queue.put(("total_progress", total_pct))

        meta = {
            "input_path": item.input_path,
            "output_path": item.output_path,
            "detected_language": getattr(info, "language", None),
            "language_probability": getattr(info, "language_probability", None),
            "duration": getattr(info, "duration", duration),
        }
        output_path.with_suffix(".json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    def _get_media_duration(self, path: str) -> Optional[float]:
        if av is None:
            return None
        try:
            with av.open(path) as container:
                if container.duration:
                    return float(container.duration / 1_000_000)
        except Exception:
            return None
        return None

    @staticmethod
    def _fmt_ts(seconds: float) -> str:
        ms = int(round(max(0.0, seconds) * 1000))
        h = ms // 3_600_000
        ms %= 3_600_000
        m = ms // 60_000
        ms %= 60_000
        s = ms // 1000
        ms %= 1000
        return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"

    def _poll_ui_queue(self) -> None:
        try:
            while True:
                kind, *rest = self.ui_queue.get_nowait()
                if kind == "log":
                    self.log_message(rest[0])
                elif kind == "current_file":
                    self.current_file_var.set(rest[0])
                elif kind == "item_status":
                    idx, status = rest
                    self.items[idx].status = status
                    self.refresh_tree()
                elif kind == "item_progress":
                    idx, progress = rest
                    self.items[idx].progress = progress
                    self.refresh_tree()
                elif kind == "total_progress":
                    self.total_progress["value"] = rest[0]
        except queue.Empty:
            pass
        self.after(100, self._poll_ui_queue)

    def save_project(self) -> None:
        path = filedialog.asksaveasfilename(title="Save project", defaultextension=".json", filetypes=[("JSON Files", "*.json")])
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
                self.device_var.set(payload.get("device", "cpu"))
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


if __name__ == "__main__":
    app = App()
    app.mainloop()
```

---

## `requirements.txt`

```txt
faster-whisper>=1.2.0
av>=16.0.0
pyinstaller>=6.15.0
```

---

## `build_exe.bat`

```bat
@echo off
setlocal

if not exist .venv (
  py -3.11 -m venv .venv
)

call .venv\Scripts\activate.bat
python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements.txt

pyinstaller --noconfirm --clean --windowed --name WhisperBatchTranscriber app.py

echo.
echo Build complete. EXE is under dist\WhisperBatchTranscriber\
pause
```

---

## `build_exe_gpu_notes.txt`

```txt
GPU build/runtime notes
=======================

1. The EXE itself can be built with PyInstaller normally.
2. CUDA runtime is NOT automatically solved by packaging.
3. For CUDA execution with faster-whisper / CTranslate2 on Windows, runtime DLLs still need to be available.
4. In practice, the simplest path is:
   - install NVIDIA driver
   - install CUDA 12 runtime/toolkit if needed
   - install cuDNN 9 runtime if needed
   - or install matching NVIDIA pip packages into the environment and patch PATH at runtime
5. For first validation, always test CPU mode first.
```

---

## `README.md`

```md
# Whisper Batch Transcriber GUI

Windows용 Python/Tkinter 기반 batch transcription GUI 프로젝트다.

## 지원 기능

- audio/video 파일 여러 개 선택
- queue 기반 순차 처리
- model 선택: tiny / base / small / medium / large-v3 / large-v3-turbo
- device 선택: cpu / cuda
- compute type 선택
- language 지정 (`ko`, `en`, `auto` 등)
- output txt 파일명 개별 수정
- output folder 일괄 변경
- progress 표시
- log 표시
- project save/load
- txt 출력 + metadata json 저장

## 실행

```bash
python app.py
```

## EXE 빌드

```bash
build_exe.bat
```

빌드 결과:

```text
dist\\WhisperBatchTranscriber\\WhisperBatchTranscriber.exe
```

## 주의

### 1) 첫 실행 시 모델 다운로드
`medium`, `large-v3` 같은 model은 Hugging Face에서 처음 다운로드된다.

### 2) GPU 사용
GPU는 EXE packaging 문제보다 runtime DLL 문제가 더 크다.
CPU 먼저 검증하고, 이후 CUDA/cuDNN runtime을 맞추는 게 낫다.

### 3) 진행률
진행률은 media duration 대비 현재 segment end timestamp 기준의 추정치다.
완벽한 frame-level progress는 아니다.

## 추천

- 안정성 우선: `cpu + medium`
- 품질 우선: `cuda + large-v3`
- 첫 GPU 검증: `cuda + medium + float16`
```

