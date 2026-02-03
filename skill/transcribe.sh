#!/bin/bash
# Transcribe an audio file using local Whisper STT server

set -e

WHISPER_URL="${WHISPER_URL:-http://localhost:8200}"
FILE="$1"
LANGUAGE="${2:-}"

if [ -z "$FILE" ]; then
    echo "Usage: $0 <audio_file> [language]"
    echo "Example: $0 voice.ogg ar"
    exit 1
fi

if [ ! -f "$FILE" ]; then
    echo "Error: File not found: $FILE"
    exit 1
fi

# Build curl command
CURL_ARGS=(-s -X POST "${WHISPER_URL}/v1/audio/transcriptions" -F "file=@${FILE}")

if [ -n "$LANGUAGE" ]; then
    CURL_ARGS+=(-F "language=${LANGUAGE}")
fi

# Transcribe and output text
curl "${CURL_ARGS[@]}" | jq -r '.text // .error // .'
