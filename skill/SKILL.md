# Whisper STT Skill

Local speech-to-text transcription using faster-whisper.

## Prerequisites

- Whisper STT server running at `http://localhost:8200`
- See main README for installation

## Usage

### Transcribe Audio File

```bash
./skill/transcribe.sh /path/to/audio.ogg
```

### Transcribe with Language Hint

```bash
./skill/transcribe.sh /path/to/audio.ogg ar  # Arabic
./skill/transcribe.sh /path/to/audio.ogg en  # English
```

### Transcribe Matrix Voice Message

```bash
./skill/transcribe-matrix.sh <mxc://server/media_id> [language]
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `WHISPER_URL` | `http://localhost:8200` | Whisper server URL |
| `MATRIX_HOMESERVER` | - | Matrix homeserver URL |
| `MATRIX_ACCESS_TOKEN` | - | Matrix access token |

## OpenClaw Integration

When integrated with OpenClaw, voice messages from Matrix can be automatically transcribed by calling the transcription endpoint with the downloaded audio file.

Example workflow:
1. Receive voice message event from Matrix
2. Download media using Matrix media API
3. POST to `/v1/audio/transcriptions`
4. Return transcribed text

## Supported Formats

- OGG/Opus (Matrix voice messages)
- MP3
- WAV
- FLAC
- M4A
- WebM
