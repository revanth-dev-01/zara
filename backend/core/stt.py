"""
STT: mic recording + transcription.
Transcription provider: OpenAI Whisper (whisper-1).
"""
import io
import logging
import wave

import numpy as np
import sounddevice as sd

from config import settings

log = logging.getLogger("zara.stt")

SAMPLE_RATE = 16000
SILENCE_THRESHOLD = 0.01
SILENCE_DURATION = 5.0   # seconds of silence after speech to stop
MAX_WAIT = 4.0           # seconds to wait for speech to begin
MAX_DURATION = 30.0      # max recording seconds after speech starts


def record_until_silence(amplitude_callback=None, max_wait: float = MAX_WAIT) -> bytes:
    """Record from mic until silence detected. Waits for speech to begin first."""
    chunks: list[np.ndarray] = []
    silent_chunks = 0
    silence_limit = int(SILENCE_DURATION * SAMPLE_RATE / 1024)
    max_chunks = int(MAX_DURATION * SAMPLE_RATE / 1024)
    max_wait_chunks = int(max_wait * SAMPLE_RATE / 1024)
    speech_started = False
    peak_rms = 0.0

    log.info("Recording started — waiting for speech (threshold=%.4f, max_wait=%.1fs)",
             SILENCE_THRESHOLD, max_wait)

    def callback(indata, frames, time, status):
        nonlocal silent_chunks, speech_started, peak_rms
        if status:
            log.warning("sounddevice status: %s", status)
        data = indata[:, 0].copy()
        chunks.append(data)

        rms = float(np.sqrt(np.mean(data**2)))
        peak_rms = max(peak_rms, rms)

        if amplitude_callback:
            amplitude_callback(min(rms * 10, 1.0))

        if rms >= SILENCE_THRESHOLD:
            if not speech_started:
                log.info("Speech detected (rms=%.4f)", rms)
            speech_started = True
            silent_chunks = 0
        elif speech_started:
            silent_chunks += 1

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        blocksize=1024,
        channels=1,
        dtype="float32",
        callback=callback,
    ):
        while len(chunks) < max_wait_chunks + max_chunks:
            sd.sleep(50)
            if speech_started and silent_chunks >= silence_limit:
                log.info("Silence detected — stopping recording")
                break
            if not speech_started and len(chunks) >= max_wait_chunks:
                log.warning("Timed out waiting for speech (peak_rms=%.4f, threshold=%.4f)",
                            peak_rms, SILENCE_THRESHOLD)
                break

    duration_s = len(chunks) * 1024 / SAMPLE_RATE
    log.info("Recording done: speech_started=%s, duration=%.2fs, peak_rms=%.4f",
             speech_started, duration_s, peak_rms)

    if not speech_started or not chunks:
        return b""
    audio = np.concatenate(chunks)
    return _to_wav(audio)


def _to_wav(audio: np.ndarray) -> bytes:
    pcm = (audio * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())
    wav_bytes = buf.getvalue()
    log.info("WAV encoded: %d bytes (%.2fs audio)", len(wav_bytes), len(audio) / SAMPLE_RATE)
    return wav_bytes


def transcribe(audio_bytes: bytes) -> str:
    """Transcribe WAV bytes via OpenAI Whisper."""
    return _transcribe_openai(audio_bytes)


def _transcribe_openai(audio_bytes: bytes) -> str:
    from openai import OpenAI
    log.info("STT: OpenAI Whisper (%.1f KB)", len(audio_bytes) / 1024)
    client = OpenAI(api_key=settings.openai_api_key)
    transcript = client.audio.transcriptions.create(
        model="whisper-1",
        file=("audio.wav", audio_bytes, "audio/wav"),
    )
    text = transcript.text.strip()
    log.info("Whisper transcript: %r", text)
    return text


