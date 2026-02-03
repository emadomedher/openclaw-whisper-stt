"""
OpenClaw Whisper STT Server

A FastAPI server for speech-to-text using faster-whisper.
Provides OpenAI-compatible /v1/audio/transcriptions endpoint.
"""

import os
import logging
import tempfile
from contextlib import asynccontextmanager
from typing import Optional, Literal

from fastapi import FastAPI, HTTPException, File, UploadFile, Form
from faster_whisper import WhisperModel

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Configuration from environment
MODEL_SIZE = os.environ.get("WHISPER_MODEL", "large-v3")
DEVICE = os.environ.get("WHISPER_DEVICE", "cuda")
COMPUTE_TYPE = os.environ.get("WHISPER_COMPUTE_TYPE", "float16")
PORT = int(os.environ.get("WHISPER_PORT", "8200"))

# Global model instance
model: Optional[WhisperModel] = None


def load_model() -> WhisperModel:
    """Load and cache Whisper model."""
    global model
    if model is None:
        logger.info(f"Loading Whisper model '{MODEL_SIZE}' on {DEVICE} ({COMPUTE_TYPE})...")
        try:
            model = WhisperModel(MODEL_SIZE, device=DEVICE, compute_type=COMPUTE_TYPE)
            logger.info("Whisper model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            raise RuntimeError(f"Failed to load Whisper model: {e}")
    return model


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - load model on startup."""
    try:
        load_model()
    except Exception as e:
        logger.warning(f"Model not loaded on startup: {e}")
    yield


app = FastAPI(
    title="OpenClaw Whisper STT",
    description="OpenAI-compatible Speech-to-Text server powered by faster-whisper",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "model_loaded": model is not None,
        "model_size": MODEL_SIZE,
        "device": DEVICE,
        "compute_type": COMPUTE_TYPE,
    }


@app.post("/v1/audio/transcriptions")
async def transcribe_audio(
    file: UploadFile = File(...),
    model_name: Optional[str] = Form(None, alias="model"),
    language: Optional[str] = Form(None),
    prompt: Optional[str] = Form(None),
    response_format: Literal["json", "text", "srt", "verbose_json", "vtt"] = Form("json"),
    temperature: Optional[float] = Form(0.0),
):
    """
    OpenAI-compatible transcription endpoint.

    Accepts audio file and returns transcription in the specified format.
    """
    try:
        whisper_model = load_model()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Model not available: {e}")

    # Save uploaded file to temp location
    suffix = os.path.splitext(file.filename or ".wav")[1]
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read audio file: {e}")

    try:
        logger.info(f"Transcribing: {file.filename}, language={language}, format={response_format}")

        # Transcribe with VAD for cleaner results
        segments, info = whisper_model.transcribe(
            tmp_path,
            language=language,
            initial_prompt=prompt,
            temperature=temperature if temperature else 0.0,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=500),
        )

        # Collect segments
        segment_list = list(segments)
        full_text = " ".join([seg.text.strip() for seg in segment_list])

        logger.info(f"Transcription complete: {len(full_text)} chars, language={info.language}")

        # Return based on format
        if response_format == "text":
            return full_text

        elif response_format == "verbose_json":
            return {
                "task": "transcribe",
                "language": info.language,
                "duration": info.duration,
                "text": full_text,
                "segments": [
                    {
                        "id": i,
                        "start": seg.start,
                        "end": seg.end,
                        "text": seg.text.strip(),
                        "tokens": seg.tokens,
                        "temperature": seg.temperature,
                        "avg_logprob": seg.avg_logprob,
                        "compression_ratio": seg.compression_ratio,
                        "no_speech_prob": seg.no_speech_prob,
                    }
                    for i, seg in enumerate(segment_list)
                ],
            }

        elif response_format == "srt":
            srt_content = []
            for i, seg in enumerate(segment_list, 1):
                start = format_timestamp(seg.start, srt=True)
                end = format_timestamp(seg.end, srt=True)
                srt_content.append(f"{i}\n{start} --> {end}\n{seg.text.strip()}\n")
            return "\n".join(srt_content)

        elif response_format == "vtt":
            vtt_content = ["WEBVTT\n"]
            for seg in segment_list:
                start = format_timestamp(seg.start)
                end = format_timestamp(seg.end)
                vtt_content.append(f"{start} --> {end}\n{seg.text.strip()}\n")
            return "\n".join(vtt_content)

        else:  # json (default)
            return {"text": full_text}

    except Exception as e:
        logger.error(f"Transcription failed: {e}")
        raise HTTPException(status_code=500, detail=f"Transcription failed: {e}")

    finally:
        # Cleanup temp file
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


@app.post("/transcribe")
async def transcribe_simple(
    file: UploadFile = File(...),
    language: Optional[str] = Form(None),
):
    """Simple transcription endpoint - returns JSON with text."""
    try:
        whisper_model = load_model()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Model not available: {e}")

    # Save uploaded file to temp location
    suffix = os.path.splitext(file.filename or ".wav")[1]
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read audio file: {e}")

    try:
        logger.info(f"Transcribing: {file.filename}, language={language}")

        # Transcribe with VAD for cleaner results
        segments, info = whisper_model.transcribe(
            tmp_path,
            language=language,
            temperature=0.0,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=500),
        )

        # Collect segments
        segment_list = list(segments)
        full_text = " ".join([seg.text.strip() for seg in segment_list])

        logger.info(f"Transcription complete: {len(full_text)} chars, language={info.language}")

        return {"text": full_text}

    except Exception as e:
        logger.error(f"Transcription failed: {e}")
        raise HTTPException(status_code=500, detail=f"Transcription failed: {e}")

    finally:
        # Cleanup temp file
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def format_timestamp(seconds: float, srt: bool = False) -> str:
    """Format seconds to timestamp string (SRT or VTT format)."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    msecs = int((seconds % 1) * 1000)

    if srt:
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{msecs:03d}"
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{msecs:03d}"


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=PORT)
