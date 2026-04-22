import json
import traceback
from pathlib import Path
from typing import Optional

import av
from faster_whisper import WhisperModel

from core.models import QueueItem


class TranscriptionWorker:
    def __init__(self, ui_queue, model_var, device_var, compute_type_var, language_var,
                 initial_prompt_var, timestamps_var, items):
        self.ui_queue = ui_queue
        self.model_var = model_var
        self.device_var = device_var
        self.compute_type_var = compute_type_var
        self.language_var = language_var
        self.initial_prompt_var = initial_prompt_var
        self.timestamps_var = timestamps_var
        self.items = items
        self.stop_requested = False
        self.model_cache = {}

    def _get_or_load_model(self, model_name: str, device: str, compute_type: str):
        key = (model_name, device, compute_type)
        if key not in self.model_cache:
            self.ui_queue.put(("log", f"Loading model: model={model_name}, device={device}, compute_type={compute_type}"))
            self.model_cache[key] = WhisperModel(model_name, device=device, compute_type=compute_type)
        return self.model_cache[key]

    def run(self) -> None:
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

                self.ui_queue.put(("current_file", f"[{idx + 1}/{total_files}] {item.input_path}"))
                self.ui_queue.put(("item_status", idx, "Running"))
                self.ui_queue.put(("item_progress", idx, 0.0))

                try:
                    self._transcribe_one(model, item, idx, language, initial_prompt, include_timestamps, total_files,
                                         completed)
                    completed += 1
                    self.ui_queue.put(("item_status", idx, "Done"))
                    self.ui_queue.put(("item_progress", idx, 100.0))
                    self.ui_queue.put(("total_progress", completed / total_files * 100.0))
                    self.ui_queue.put(("log", f"Done: {item.output_path}"))
                except RuntimeError as exc:
                    self.ui_queue.put(("item_status", idx, "Error"))
                    if self._is_cuda_dll_error(exc):
                        self._report_cuda_error(exc)
                        break  # CUDA DLL 없으면 이후 파일도 동일 실패 → 전체 중단
                    else:
                        self.ui_queue.put(("log", f"Error: {item.input_path}\n{exc}\n{traceback.format_exc()}"))
                except Exception as exc:
                    self.ui_queue.put(("item_status", idx, "Error"))
                    self.ui_queue.put(("log", f"Error: {item.input_path}\n{exc}\n{traceback.format_exc()}"))

            self.ui_queue.put(("current_file", "Idle"))
        except RuntimeError as e:
            if self._is_cuda_dll_error(e):
                self._report_cuda_error(e)
            else:
                self.ui_queue.put(("log", f"Fatal error\n{e}\n{traceback.format_exc()}"))
            self.ui_queue.put(("current_file", "Idle"))
        except Exception as exc:
            self.ui_queue.put(("log", f"Fatal error\n{exc}\n{traceback.format_exc()}"))
            self.ui_queue.put(("current_file", "Idle"))

    @staticmethod
    def _is_cuda_dll_error(exc: Exception) -> bool:
        s = str(exc).lower()
        return any(k in s for k in ("cublas64", "cudnn64", "cufft64", "cannot be loaded", "not found"))

    def _report_cuda_error(self, exc: Exception) -> None:
        msg = (
            "CUDA 라이브러리 파일(cublas64_12.dll 등)을 불러올 수 없습니다.\n\n"
            "▶ 해결 방법\n"
            "1. CUDA Toolkit 12.x 설치\n"
            "   https://developer.nvidia.com/cuda-downloads\n\n"
            "2. 설치 후 PC 재시작\n\n"
            "3. 즉시 사용하려면:\n"
            "   Device → cpu, Compute Type → int8 로 변경 후 재시도"
        )
        # show_error 포맷: ("show_error", title, message) → rest = [title, message]
        self.ui_queue.put(("show_error", "CUDA 라이브러리 오류", msg))
        self.ui_queue.put(("log", f"[CUDA Error] {exc}"))

    def _transcribe_one(self, model, item: QueueItem, item_index: int, language: str, initial_prompt: Optional[str],
                        include_timestamps: bool, total_files: int, completed_files: int) -> None:
        duration = self._get_media_duration(item.input_path)
        segments, info = model.transcribe(
            item.input_path,
            language=None if language.lower() == "auto" else language,
            vad_filter=True,
            beam_size=5,
            best_of=5,
            temperature=(0.0, 0.2, 0.4, 0.6, 0.8, 1.0),
            log_prob_threshold=-1.0,
            compression_ratio_threshold=2.4,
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

    @staticmethod
    def _get_media_duration(path: str) -> Optional[float]:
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
