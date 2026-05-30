# 🎤 Echo — Voice AI Support Assistant

A voice-enabled customer support assistant for e-commerce that handles orders, returns, and refund queries. Speak your question, get an instant text + voice response.

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

## Architecture

```
🎤 Audio Input → [faster-whisper] → Text → [Gemini LLM] → Response → [edge-tts] → 🔊 Audio Output
```

| Component | Technology | Why |
|:----------|:-----------|:----|
| **Speech-to-Text** | faster-whisper (local) | 4x faster than OpenAI Whisper, runs offline, no API key |
| **LLM** | Google Gemini Flash | Free tier, fast, great for structured Q&A |
| **Text-to-Speech** | edge-tts | Free Microsoft neural voices, high quality |
| **Backend** | FastAPI | Async-native, auto-docs, great for file handling |
| **Frontend** | Vanilla HTML/CSS/JS | No build step, lightweight, beautiful dark UI |

## Quick Start

### Prerequisites
- Python 3.11+
- A Google Gemini API key ([get free here](https://aistudio.google.com/))

### 1. Clone & Setup

```bash
cd voice-agent-assignment
python3 -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env and add your GOOGLE_API_KEY
```

### 3. Run

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000** in your browser.

## Usage

### Web UI
1. Click the **microphone button** to record your voice query
2. Or **upload an audio file** (wav, mp3, webm, ogg)
3. The assistant will:
   - Transcribe your speech
   - Generate a relevant response
   - Read the response back to you

### API
```bash
curl -X POST http://localhost:8000/api/query \
  -F "audio=@your_audio.wav"
```

Response:
```json
{
  "transcription": "Where is my order ORD124?",
  "response": "Your Running Shoes (ORD124) are currently in transit...",
  "audio_url": "/api/audio/response_abc123.mp3",
  "timing": {
    "stt_seconds": 1.2,
    "llm_seconds": 0.8,
    "tts_seconds": 0.5,
    "total_seconds": 2.5
  }
}
```

### Example Queries
- "Where is my order?"
- "I want to return my wireless headphones"
- "What's your refund policy?"
- "How long do I have to return an item?"
- "What happened to order ORD126?"

## Assumptions

1. **Fixed dataset**: The system uses a static JSON dataset (not a real database). Data is loaded in-memory at startup.
2. **User identification**: Users can identify themselves naturally ("I'm Anurag" or "user U1"). Defaults to showing relevant results for all users.
3. **Audio format**: Accepts common formats (wav, mp3, webm, ogg, flac, m4a). Browser recording uses WebM.
4. **Single-turn conversations**: Each query is independent — no multi-turn memory. The LLM receives full context each time.
5. **English only**: The Whisper model handles English well; other languages may work but aren't optimized for.
6. **Internet required**: Gemini API and edge-tts require internet. Only STT (Whisper) runs fully offline.

## Design Decisions & Tradeoffs

### Why faster-whisper over OpenAI Whisper API?
- **Pros**: Free, runs locally, no API key needed, 4x faster, lower memory
- **Tradeoff**: Requires ~150MB model download on first run; accuracy slightly lower than `large` model

### Why Gemini over GPT-4?
- **Pros**: Free tier with generous limits, fast response, no credit card needed
- **Tradeoff**: Flash model (free tier) is less capable than GPT-4 for complex reasoning, but sufficient for structured Q&A

### Why context injection over RAG/vector search?
- **Pros**: Simpler architecture, no vector DB dependency, the dataset is small (~1KB)
- **Tradeoff**: Won't scale to thousands of orders; would need RAG for production

### Why edge-tts over Google TTS / Amazon Polly?
- **Pros**: Completely free, high-quality neural voices, no API key
- **Tradeoff**: Requires internet, unofficial API (may have rate limits at scale)

### Why single-endpoint pipeline?
- **Pros**: Simple frontend, one API call does everything, atomic operation
- **Tradeoff**: Can't stream partial results; user waits for full pipeline

## Improvements

If I had more time, I would add:

- **Streaming responses**: Use WebSocket to stream STT → LLM → TTS incrementally
- **Multi-turn conversation**: Maintain chat history for context-aware follow-ups
- **User authentication**: Login system to automatically identify the user
- **RAG with vector DB**: For scaling to large datasets (Pinecone, Chroma, etc.)
- **Real-time STT**: Stream audio to Whisper for live transcription during recording
- **Voice Activity Detection**: Auto-start/stop recording when the user speaks
- **Caching**: Cache LLM responses for common queries to reduce latency
- **Rate limiting**: Protect the API from abuse
- **Unit & integration tests**: Pytest suite for each service
- **Docker**: Containerize for easy deployment
- **CI/CD**: GitHub Actions for automated testing and deployment

## Project Structure

```
voice-agent-assignment/
├── app/
│   ├── __init__.py          # Package marker
│   ├── config.py            # Environment config
│   ├── main.py              # FastAPI routes & pipeline
│   ├── stt.py               # Speech-to-Text (faster-whisper)
│   ├── llm.py               # LLM response (Gemini)
│   └── tts.py               # Text-to-Speech (edge-tts)
├── data/
│   ├── orders.json          # Order dataset
│   └── policies.json        # Policy dataset
├── static/
│   ├── index.html           # Web UI
│   ├── style.css            # Styles
│   └── app.js               # Frontend logic
├── .env.example             # Environment template
├── .gitignore
├── requirements.txt
└── README.md
```

## License

MIT
