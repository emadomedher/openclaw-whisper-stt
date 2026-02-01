#!/bin/bash
# Transcribe a Matrix voice message using local Whisper STT server
#
# Usage: ./transcribe-matrix.sh <mxc://server/media_id> [language]
# 
# Requires:
#   - MATRIX_HOMESERVER: Matrix homeserver URL
#   - MATRIX_ACCESS_TOKEN: Matrix access token
#   - WHISPER_URL (optional): Whisper server URL (default: http://localhost:8200)

set -e

WHISPER_URL="${WHISPER_URL:-http://localhost:8200}"
MXC_URL="$1"
LANGUAGE="${2:-}"

if [ -z "$MXC_URL" ]; then
    echo "Usage: $0 <mxc://server/media_id> [language]"
    echo "Example: $0 mxc://matrix.example.com/abc123 ar"
    exit 1
fi

if [ -z "$MATRIX_HOMESERVER" ] || [ -z "$MATRIX_ACCESS_TOKEN" ]; then
    echo "Error: MATRIX_HOMESERVER and MATRIX_ACCESS_TOKEN must be set"
    exit 1
fi

# Parse mxc:// URL
# Format: mxc://server_name/media_id
SERVER_NAME=$(echo "$MXC_URL" | sed 's|mxc://||' | cut -d'/' -f1)
MEDIA_ID=$(echo "$MXC_URL" | sed 's|mxc://||' | cut -d'/' -f2)

if [ -z "$SERVER_NAME" ] || [ -z "$MEDIA_ID" ]; then
    echo "Error: Invalid mxc:// URL format"
    exit 1
fi

# Create temp file
TEMP_FILE=$(mktemp --suffix=.ogg)
trap "rm -f $TEMP_FILE" EXIT

# Download media from Matrix (using authenticated endpoint)
DOWNLOAD_URL="${MATRIX_HOMESERVER}/_matrix/client/v1/media/download/${SERVER_NAME}/${MEDIA_ID}"

HTTP_CODE=$(curl -s -w "%{http_code}" -o "$TEMP_FILE" \
    -H "Authorization: Bearer ${MATRIX_ACCESS_TOKEN}" \
    "$DOWNLOAD_URL")

if [ "$HTTP_CODE" != "200" ]; then
    echo "Error: Failed to download media (HTTP $HTTP_CODE)"
    cat "$TEMP_FILE"
    exit 1
fi

# Verify file was downloaded
if [ ! -s "$TEMP_FILE" ]; then
    echo "Error: Downloaded file is empty"
    exit 1
fi

# Build curl command for transcription
CURL_ARGS=(-s -X POST "${WHISPER_URL}/v1/audio/transcriptions" -F "file=@${TEMP_FILE}")

if [ -n "$LANGUAGE" ]; then
    CURL_ARGS+=(-F "language=${LANGUAGE}")
fi

# Transcribe and output
curl "${CURL_ARGS[@]}" | jq -r '.text // .error // .'
