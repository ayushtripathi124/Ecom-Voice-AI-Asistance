"""
Speech-to-Text service using faster-whisper.
Loads the model once and reuses it for all transcription requests.
"""

import logging
from faster_whisper import WhisperModel
from app.config import WHISPER_MODEL, WHISPER_COMPUTE_TYPE

logger = logging.getLogger(__name__)

# Singleton model instance
_model: WhisperModel | None = None


def get_model() -> WhisperModel:
    """Get or initialize the Whisper model (singleton pattern)."""
    global _model
    if _model is None:
        logger.info(f"Loading Whisper model: {WHISPER_MODEL} (compute_type={WHISPER_COMPUTE_TYPE})")
        _model = WhisperModel(
            WHISPER_MODEL,
            device="cpu",
            compute_type=WHISPER_COMPUTE_TYPE,
        )
        logger.info("Whisper model loaded successfully")
    return _model


def transcribe(audio_path: str) -> str:
    """
    Transcribe an audio file to text.

    Args:
        audio_path: Path to the audio file (wav, mp3, webm, ogg, etc.)

    Returns:
        Transcribed text string.
    """
    model = get_model()

    segments, info = model.transcribe(
        audio_path,
        beam_size=5,
        vad_filter=True,  # Skip silent segments for speed
        vad_parameters=dict(
            min_silence_duration_ms=500,
        ),
    )

    logger.info(
        f"Detected language: {info.language} (probability: {info.language_probability:.2f})"
    )

    # Concatenate all segment texts
    full_text = " ".join(segment.text.strip() for segment in segments)

    if not full_text.strip():
        return "Sorry, I couldn't understand the audio. Could you please try again?"

    logger.info(f"Transcription: {full_text}")
    return full_text
