"""
Text-to-Speech service.
Tries edge-tts (high quality) first, falls back to gTTS if edge-tts fails.
"""

import logging
import uuid
from pathlib import Path

from app.config import TTS_VOICE, TEMP_AUDIO_DIR

logger = logging.getLogger(__name__)


async def _synthesize_edge_tts(text: str, output_path: Path) -> None:
    """Try edge-tts (Microsoft neural voices)."""
    import edge_tts

    communicate = edge_tts.Communicate(text, TTS_VOICE)
    await communicate.save(str(output_path))


def _synthesize_gtts(text: str, output_path: Path) -> None:
    """Fallback: use gTTS (Google Text-to-Speech)."""
    from gtts import gTTS

    tts = gTTS(text=text, lang="en", slow=False)
    tts.save(str(output_path))


async def synthesize(text: str) -> Path:
    """
    Convert text to speech and save as an MP3 file.
    Tries edge-tts first; falls back to gTTS on failure.

    Args:
        text: The text to convert to speech.

    Returns:
        Path to the generated MP3 file.
    """
    filename = f"response_{uuid.uuid4().hex[:12]}.mp3"
    output_path = TEMP_AUDIO_DIR / filename

    # Try edge-tts first (higher quality)
    try:
        logger.info(f"Synthesizing speech with edge-tts (voice: {TTS_VOICE})")
        await _synthesize_edge_tts(text, output_path)
        logger.info(f"Audio saved via edge-tts: {output_path.name} ({output_path.stat().st_size} bytes)")
        return output_path
    except Exception as e:
        logger.warning(f"edge-tts failed ({e}), falling back to gTTS")

    # Fallback to gTTS
    try:
        _synthesize_gtts(text, output_path)
        logger.info(f"Audio saved via gTTS: {output_path.name} ({output_path.stat().st_size} bytes)")
        return output_path
    except Exception as e:
        logger.error(f"gTTS also failed: {e}")
        raise RuntimeError(f"All TTS engines failed. Last error: {e}")
