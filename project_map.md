# Project Map: Whisper Batch Transcriber

## 1. 프로젝트 개요

Whisper Batch Transcriber는 `faster-whisper` 라이브러리를 사용하여 여러 개의 음성/영상 파일을 일괄적으로 텍스트 변환하는 데스크톱 애플리케이션입니다. 사용자는 파일을 추가하고, 출력 설정을 조정한 후, 변환 작업을 시작할 수 있습니다.

## 2. 디렉토리 구조

리팩토링 후 프로젝트는 관심사 분리(Separation of Concerns) 원칙에 따라 다음과 같은 모듈식 구조를 가집니다.

```
.
├── core/
│   ├── config.py       # 애플리케이션 설정 및 상수
│   └── models.py       # 데이터 모델 (예: QueueItem)
├── transcription/
│   └── worker.py       # 실제 음성 변환을 처리하는 백그라운드 작업자
├── ui/
│   ├── main_window.py  # 메인 애플리케이션 UI 창 및 이벤트 핸들러
│   └── styles.py       # UI 테마 및 스타일링
├── main.py             # 애플리케이션 진입점
├── requirements.txt    # Python 의존성 목록
├── run.bat             # Windows에서 애플리케이션 실행 스크립트
└── WhisperBatchTranscriber.spec # PyInstaller 빌드 설정
```

## 3. 파일 상세 설명

### `main.py`
- **역할**: 애플리케이션의 메인 진입점입니다.
- **기능**: `ui.main_window`에서 `App` 클래스를 임포트하고 실행하여 GUI를 시작합니다.

### `core/config.py`
- **역할**: 전역 설정, 상수 및 UI 테마 색상을 관리합니다.
- **주요 내용**:
  - `APP_NAME`, `CONFIG_FILE` 경로
  - Whisper 모델 목록 (`MODELS`), 장치 유형 (`DEVICES`), 계산 타입 (`COMPUTE_TYPES`)
  - 다크 모드 UI에 사용되는 색상 팔레트

### `core/models.py`
- **역할**: 애플리케이션에서 사용하는 데이터 구조를 정의합니다.
- **주요 내용**:
  - `QueueItem`: 파일 큐의 각 항목을 나타내는 `dataclass`. 입력/출력 경로, 상태, 진행률 정보를 가집니다.

### `transcription/worker.py`
- **역할**: CPU 또는 GPU를 많이 사용하는 음성 변환 작업을 별도의 스레드에서 처리합니다.
- **주요 클래스**: `TranscriptionWorker`
  - `run()`: 메인 작업 루프. 파일 큐를 순회하며 각 파일을 변환합니다.
  - `_get_or_load_model()`: Whisper 모델을 로드하고 캐싱합니다.
  - `_transcribe_one()`: 단일 파일을 변환하고 결과를 `.txt` 및 `.json` 파일로 저장합니다.
  - UI가 멈추지 않도록 모든 무거운 작업은 이 클래스 내에서 실행됩니다.

### `ui/main_window.py`
- **역할**: 애플리케이션의 메인 GUI 창을 생성하고 사용자 상호작용을 처리합니다.
- **주요 클래스**: `App (TkinterDnD.Tk 또는 tk.Tk)`
  - `_build_ui()`: `tkinter` 위젯을 사용하여 UI 레이아웃을 구성합니다.
  - **이벤트 핸들러**: `add_files`, `start_transcription`, `save_project` 등 버튼 클릭 및 UI 이벤트를 처리하는 메서드들.
  - `_on_drop_files()`: 외부 파일 드래그 앤 드롭을 처리합니다.
  - `_poll_ui_queue()`: `TranscriptionWorker` 스레드로부터 메시지를 주기적으로 확인하여 UI(진행률, 상태 등)를 업데이트합니다.

### `ui/styles.py`
- **역할**: 애플리케이션의 시각적 스타일을 정의합니다.
- **주요 함수**: `setup_dark_theme()`
  - `ttk.Style`을 사용하여 `tkinter` 위젯에 일관된 다크 테마를 적용합니다.

## 4. 주요 동작 흐름

1.  **애플리케이션 시작**:
    - `main.py`가 실행되면 `ui.main_window.App` 인스턴스가 생성됩니다.
    - `App` 클래스는 `_build_ui()`를 호출하여 메인 창을 그리고, `_load_config()`로 이전 설정을 불러옵니다.
    - `setup_dark_theme()`이 호출되어 UI에 다크 테마가 적용됩니다.

2.  **파일 추가 및 설정**:
    - 사용자가 "Add Files" 버튼을 클릭하면 `add_files()` 메서드가 실행되어 파일 선택 대화상자를 엽니다.
    - 선택된 파일들은 `QueueItem` 객체로 변환되어 `self.items` 리스트에 추가되고, `refresh_tree()`를 통해 화면의 파일 큐에 표시됩니다.
    - 사용자는 모델, 장치, 언어 등 변환 옵션을 UI에서 설정합니다.

3.  **변환 시작**:
    - "Start" 버튼을 클릭하면 `start_transcription()` 메서드가 호출됩니다.
    - `TranscriptionWorker`의 인스턴스가 현재 설정과 파일 큐를 전달받아 생성됩니다.
    - 새로운 백그라운드 스레드가 생성되고, 이 스레드에서 `TranscriptionWorker.run()` 메서드가 실행됩니다.

4.  **백그라운드 처리 및 UI 업데이트**:
    - `TranscriptionWorker`는 순차적으로 각 파일을 처리하며, `model.transcribe()`를 호출하여 실제 변환을 수행합니다.
    - 작업 진행 상황(예: 현재 파일, 진행률, 로그 메시지)은 `self.ui_queue` (스레드 안전 `queue`)를 통해 메인 UI 스레드로 전송됩니다.
    - `App` 클래스의 `_poll_ui_queue()` 메서드는 이 큐를 100ms마다 확인하여, 큐에 메시지가 있으면 UI 위젯(프로그레스 바, 상태 텍스트 등)을 업데이트합니다.
    - CUDA 라이브러리 로딩 실패와 같은 치명적인 오류가 발생하면, 작업자 스레드는 `show_error` 메시지를 큐에 넣어 사용자에게 알립니다.

5.  **작업 완료**:
    - 모든 파일의 변환이 끝나면 작업자 스레드는 "Idle" 상태 메시지를 보내고 종료됩니다.
    - 사용자는 결과를 확인하고 "Save Project" 버튼을 통해 현재 파일 큐와 설정을 저장할 수 있습니다.
