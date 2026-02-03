# OpenClaw Whisper STT

A local Speech-to-Text server powered by [faster-whisper](https://github.com/SYSTRAN/faster-whisper), designed for use with [OpenClaw](https://github.com/openclaw/openclaw).

## Features

- 🚀 **Fast**: GPU-accelerated with CUDA support
- 🔒 **Private**: Runs entirely locally, no API calls
- 🎯 **Accurate**: Uses Whisper large-v3 by default
- 🔌 **Compatible**: OpenAI-compatible `/v1/audio/transcriptions` endpoint
- 🌍 **Multilingual**: Supports 99+ languages including Arabic dialects

## Requirements

- Python 3.10+
- NVIDIA GPU with CUDA support (recommended)
- ~4GB VRAM for large-v3 model

## Installation

```bash
# Clone the repository
git clone https://github.com/emadomedher/openclaw-whisper-stt.git
cd openclaw-whisper-stt

# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Start the server

```bash
python main.py
```

Or with custom settings:

```bash
WHISPER_MODEL=medium WHISPER_DEVICE=cuda WHISPER_COMPUTE_TYPE=float16 python main.py
```

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `WHISPER_MODEL` | `large-v3` | Model size: `tiny`, `base`, `small`, `medium`, `large-v2`, `large-v3` |
| `WHISPER_DEVICE` | `cuda` | Device: `cuda`, `cpu`, `auto` |
| `WHISPER_COMPUTE_TYPE` | `float16` | Compute type: `float16`, `int8`, `int8_float16` |

### API Endpoints

#### Health Check
```bash
curl http://localhost:8200/health
```

#### Transcribe Audio (OpenAI-compatible)
```bash
curl -X POST http://localhost:8200/v1/audio/transcriptions \
  -F "file=@audio.ogg" \
  -F "language=en"
```

#### Simple Transcription
```bash
curl -X POST http://localhost:8200/transcribe \
  -F "file=@audio.ogg"
```

### Response Formats

- `json` (default): `{"text": "transcribed text"}`
- `text`: Plain text
- `verbose_json`: Full details with segments, timestamps, confidence
- `srt`: SubRip subtitle format
- `vtt`: WebVTT subtitle format

## Systemd Service

Install as a system service:

```bash
sudo cp whisper-stt.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now whisper-stt
```

## OpenClaw Integration

This server provides a drop-in replacement for OpenAI's Whisper API. Configure OpenClaw to use `http://localhost:8200` as your STT endpoint.

## OpenClaw Skill

The `skill/` directory contains helper scripts for OpenClaw integration:

```bash
# Transcribe local file
./skill/transcribe.sh audio.ogg

# Transcribe with language hint
./skill/transcribe.sh audio.ogg ar

# Transcribe Matrix voice message
MATRIX_HOMESERVER=https://matrix.example.com \
MATRIX_ACCESS_TOKEN=syt_xxx \
./skill/transcribe-matrix.sh mxc://matrix.example.com/abc123
```

See [skill/SKILL.md](skill/SKILL.md) for full documentation.

## License

MIT License - see [LICENSE](LICENSE)
