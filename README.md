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
