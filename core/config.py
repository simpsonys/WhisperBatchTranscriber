from pathlib import Path

APP_NAME = "Whisper Batch Transcriber"
VERSION = "0.1.0"
CONFIG_FILE = Path.home() / ".whisper_batch_transcriber.json"

MODELS = ["tiny", "base", "small", "medium", "large-v3", "large-v3-turbo"]
DEVICES = ["cpu", "cuda"]
COMPUTE_TYPES = {
    "cpu": ["int8", "int8_float32", "float32"],
    "cuda": ["float16", "int8_float16", "int8"],
}

# === Refined Dark Theme Color Palette ===
BG_COLOR = "#0d1117"        # 메인 배경 (딥 블랙)
PANEL_BG = "#161b22"        # 패널/카드 배경
FG_COLOR = "#e6edf3"        # 기본 텍스트
FG_MUTED = "#8b949e"        # 보조 텍스트
FIELD_BG = "#1c2128"        # 입력 필드 배경
FIELD_FG = "#e6edf3"
BORDER_COLOR = "#30363d"    # 테두리

# Accent
ACCENT_COLOR = "#58a6ff"    # 메인 포인트 (파랑)
ACCENT_PURPLE = "#a371f7"   # 보조 포인트 (보라)

# Buttons
BUTTON_BG = "#21262d"       # 기본 버튼
BUTTON_FG = "#cdd9e5"
BTN_SUCCESS_BG = "#1a4731"  # Start
BTN_SUCCESS_FG = "#3fb950"
BTN_SUCCESS_ACTIVE = "#2ea043"
BTN_DANGER_BG = "#3d1c1c"   # Stop
BTN_DANGER_FG = "#f85149"
BTN_DANGER_ACTIVE = "#da3633"
BTN_PRIMARY_BG = "#1f3452"  # Load/Save
BTN_PRIMARY_FG = "#58a6ff"
BTN_PRIMARY_ACTIVE = "#388bfd"
