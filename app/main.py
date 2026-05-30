"""
FastAPI application — main entry point.
Handles audio upload, orchestrates STT → LLM → TTS pipeline, serves the UI.
"""

import logging
import shutil
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import stt, llm, tts
from app.config import STATIC_DIR, TEMP_AUDIO_DIR

# --- Logging setup ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


# --- Lifespan (startup/shutdown) ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: preload models and data. Shutdown: cleanup temp files."""
    logger.info("🚀 Starting Voice AI Support Assistant...")

    # Preload Whisper model (takes a few seconds on first load)
    logger.info("Loading STT model...")
    stt.get_model()

    # Initialize LLM with dataset
    logger.info("Initializing LLM service...")
    llm.initialize()

    logger.info("✅ All services ready!")
    yield

    # Cleanup temp audio files on shutdown
    logger.info("🧹 Cleaning up temp files...")
    if TEMP_AUDIO_DIR.exists():
        for f in TEMP_AUDIO_DIR.glob("*.mp3"):
            f.unlink(missing_ok=True)


# --- App ---
app = FastAPI(
    title="Voice AI Support Assistant",
    description="E-commerce voice support with STT, LLM, and TTS",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow browser to talk to API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- API Routes ---

@app.post("/api/query")
async def process_voice_query(audio: UploadFile = File(...)):
    """
    Main pipeline endpoint.
    Accepts an audio file → transcribes → generates response → synthesizes speech.

    Returns JSON with transcription, response text, and audio URL.
    """
    start_time = time.time()

    # Validate file type
    allowed_types = {
        "audio/wav", "audio/x-wav", "audio/mpeg", "audio/mp3",
        "audio/webm", "audio/ogg", "audio/flac", "audio/mp4",
        "audio/x-m4a", "video/webm",  # Browser MediaRecorder often uses video/webm
    }

    content_type = audio.content_type or ""
    if content_type not in allowed_types and not content_type.startswith("audio/"):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported audio format: {content_type}. "
                   f"Supported: wav, mp3, webm, ogg, flac, m4a"
        )

    # Save uploaded file to temp
    file_ext = Path(audio.filename or "audio.webm").suffix or ".webm"
    temp_input = TEMP_AUDIO_DIR / f"input_{uuid.uuid4().hex[:12]}{file_ext}"

    try:
        with open(temp_input, "wb") as f:
            shutil.copyfileobj(audio.file, f)

        logger.info(f"📥 Received audio: {temp_input.name} ({temp_input.stat().st_size} bytes)")

        # Step 1: Speech → Text
        logger.info("🎤 Step 1: Transcribing audio...")
        stt_start = time.time()
        transcription = stt.transcribe(str(temp_input))
        stt_time = time.time() - stt_start
        logger.info(f"   Transcription ({stt_time:.2f}s): {transcription}")

        # Step 2: Text → LLM Response
        logger.info("🤖 Step 2: Generating response...")
        llm_start = time.time()
        response_text = await llm.generate_response(transcription)
        llm_time = time.time() - llm_start
        logger.info(f"   Response ({llm_time:.2f}s): {response_text[:100]}...")

        # Step 3: Response → Speech
        logger.info("🔊 Step 3: Synthesizing speech...")
        tts_start = time.time()
        audio_path = await tts.synthesize(response_text)
        tts_time = time.time() - tts_start
        logger.info(f"   Audio ({tts_time:.2f}s): {audio_path.name}")

        total_time = time.time() - start_time
        logger.info(
            f"✅ Pipeline complete in {total_time:.2f}s "
            f"(STT: {stt_time:.2f}s, LLM: {llm_time:.2f}s, TTS: {tts_time:.2f}s)"
        )

        return JSONResponse({
            "transcription": transcription,
            "response": response_text,
            "audio_url": f"/api/audio/{audio_path.name}",
            "timing": {
                "stt_seconds": round(stt_time, 2),
                "llm_seconds": round(llm_time, 2),
                "tts_seconds": round(tts_time, 2),
                "total_seconds": round(total_time, 2),
            }
        })

    except Exception as e:
        logger.error(f"❌ Pipeline error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        # Clean up input file
        temp_input.unlink(missing_ok=True)


@app.get("/api/audio/{filename}")
async def get_audio(filename: str):
    """Serve a generated audio file."""
    audio_path = TEMP_AUDIO_DIR / filename

    if not audio_path.exists():
        raise HTTPException(status_code=404, detail="Audio file not found")

    return FileResponse(
        audio_path,
        media_type="audio/mpeg",
        headers={"Cache-Control": "no-cache"},
    )


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "Voice AI Support Assistant"}


# --- Serve static UI files ---
# Mount static files LAST so API routes take priority
app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
