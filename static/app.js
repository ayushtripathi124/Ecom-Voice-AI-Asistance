/**
 * Voice AI Support Assistant — Frontend Logic
 * Handles mic recording, file upload, API calls, and response display.
 */

// --- DOM Elements ---
const micBtn = document.getElementById('mic-btn');
const micLabel = document.getElementById('mic-label');
const micSvg = document.getElementById('mic-svg');
const stopSvg = document.getElementById('stop-svg');
const waveform = document.getElementById('waveform');
const fileInput = document.getElementById('file-input');
const uploadArea = document.getElementById('upload-area');
const processing = document.getElementById('processing');
const responseArea = document.getElementById('response-area');
const userText = document.getElementById('user-text');
const assistantText = document.getElementById('assistant-text');
const responseAudio = document.getElementById('response-audio');
const timingInfo = document.getElementById('timing-info');
const historySection = document.getElementById('history-section');
const historyList = document.getElementById('history-list');

const stepStt = document.getElementById('step-stt');
const stepLlm = document.getElementById('step-llm');
const stepTts = document.getElementById('step-tts');

// --- State ---
let mediaRecorder = null;
let audioChunks = [];
let isRecording = false;
let conversationHistory = [];

// --- Recording ---

async function startRecording() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            audio: {
                channelCount: 1,
                sampleRate: 16000,
                echoCancellation: true,
                noiseSuppression: true,
            }
        });

        mediaRecorder = new MediaRecorder(stream, {
            mimeType: MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
                ? 'audio/webm;codecs=opus'
                : 'audio/webm'
        });

        audioChunks = [];

        mediaRecorder.ondataavailable = (e) => {
            if (e.data.size > 0) audioChunks.push(e.data);
        };

        mediaRecorder.onstop = () => {
            stream.getTracks().forEach(t => t.stop());
            const blob = new Blob(audioChunks, { type: mediaRecorder.mimeType });
            if (blob.size > 0) {
                sendAudio(blob, 'recording.webm');
            }
        };

        mediaRecorder.start(100); // collect data every 100ms
        setRecordingUI(true);
    } catch (err) {
        console.error('Microphone access denied:', err);
        micLabel.textContent = 'Microphone access denied';
        micLabel.style.color = 'var(--danger)';
        setTimeout(() => {
            micLabel.textContent = 'Tap to speak';
            micLabel.style.color = '';
        }, 3000);
    }
}

function stopRecording() {
    if (mediaRecorder && mediaRecorder.state !== 'inactive') {
        mediaRecorder.stop();
    }
    setRecordingUI(false);
}

function setRecordingUI(recording) {
    isRecording = recording;
    micBtn.classList.toggle('recording', recording);
    micLabel.classList.toggle('recording', recording);
    micLabel.textContent = recording ? 'Tap to stop' : 'Tap to speak';
    micSvg.classList.toggle('hidden', recording);
    stopSvg.classList.toggle('hidden', !recording);
    waveform.classList.toggle('hidden', !recording);
}

micBtn.addEventListener('click', () => {
    if (isRecording) {
        stopRecording();
    } else {
        startRecording();
    }
});

// --- File Upload ---

fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        sendAudio(file, file.name);
        fileInput.value = '';
    }
});

// Drag and drop
uploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadArea.classList.add('drag-over');
});

uploadArea.addEventListener('dragleave', () => {
    uploadArea.classList.remove('drag-over');
});

uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadArea.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file && file.type.startsWith('audio/')) {
        sendAudio(file, file.name);
    }
});

// --- API Call ---

async function sendAudio(blob, filename) {
    // Show processing, hide response
    showProcessing();

    const formData = new FormData();
    formData.append('audio', blob, filename);

    // Animate processing steps
    activateStep(stepStt);

    try {
        const response = await fetch('/api/query', {
            method: 'POST',
            body: formData,
        });

        if (!response.ok) {
            const err = await response.json().catch(() => ({ detail: 'Server error' }));
            throw new Error(err.detail || `HTTP ${response.status}`);
        }

        // Simulate step progression (actual server does all at once)
        completeStep(stepStt);
        activateStep(stepLlm);

        const data = await response.json();

        completeStep(stepLlm);
        activateStep(stepTts);

        // Small delay for visual effect
        await sleep(300);
        completeStep(stepTts);
        await sleep(200);

        showResponse(data);
    } catch (err) {
        console.error('API error:', err);
        hideProcessing();
        showError(err.message);
    }
}

// --- UI Helpers ---

function showProcessing() {
    responseArea.classList.add('hidden');
    processing.classList.remove('hidden');
    resetSteps();
}

function hideProcessing() {
    processing.classList.add('hidden');
}

function resetSteps() {
    [stepStt, stepLlm, stepTts].forEach(s => {
        s.classList.remove('active', 'done');
    });
}

function activateStep(step) {
    step.classList.add('active');
    step.classList.remove('done');
}

function completeStep(step) {
    step.classList.remove('active');
    step.classList.add('done');
}

function showResponse(data) {
    hideProcessing();

    // Set content
    userText.textContent = data.transcription;
    assistantText.textContent = data.response;

    // Set audio
    if (data.audio_url) {
        responseAudio.src = data.audio_url;
        responseAudio.load();
        // Auto-play with a small delay
        setTimeout(() => {
            responseAudio.play().catch(() => {});
        }, 500);
    }

    // Show timing
    if (data.timing) {
        timingInfo.innerHTML = `
            <span class="timing-badge"><span class="label">STT</span> <span class="value">${data.timing.stt_seconds}s</span></span>
            <span class="timing-badge"><span class="label">LLM</span> <span class="value">${data.timing.llm_seconds}s</span></span>
            <span class="timing-badge"><span class="label">TTS</span> <span class="value">${data.timing.tts_seconds}s</span></span>
            <span class="timing-badge"><span class="label">Total</span> <span class="value">${data.timing.total_seconds}s</span></span>
        `;
    }

    responseArea.classList.remove('hidden');

    // Add to history
    addToHistory(data);
}

function showError(message) {
    userText.textContent = 'Error';
    assistantText.textContent = `Something went wrong: ${message}`;
    timingInfo.innerHTML = '';
    responseAudio.src = '';
    responseArea.classList.remove('hidden');
}

function addToHistory(data) {
    conversationHistory.unshift({
        query: data.transcription,
        response: data.response,
        audio_url: data.audio_url,
        timing: data.timing,
    });

    renderHistory();
}

function renderHistory() {
    if (conversationHistory.length <= 1) {
        historySection.classList.add('hidden');
        return;
    }

    historySection.classList.remove('hidden');

    // Show all except the latest (which is already displayed)
    const past = conversationHistory.slice(1);

    historyList.innerHTML = past.map((item, i) => `
        <div class="history-item" data-index="${i + 1}">
            <div class="history-item-icon">🎤</div>
            <div class="history-item-content">
                <div class="history-item-query">${escapeHtml(item.query)}</div>
                <div class="history-item-response">${escapeHtml(item.response)}</div>
            </div>
        </div>
    `).join('');

    // Click to replay
    historyList.querySelectorAll('.history-item').forEach(el => {
        el.addEventListener('click', () => {
            const idx = parseInt(el.dataset.index);
            const item = conversationHistory[idx];
            if (item) {
                showResponse({
                    transcription: item.query,
                    response: item.response,
                    audio_url: item.audio_url,
                    timing: item.timing,
                });
            }
        });
    });
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}
