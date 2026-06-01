"""
TTS: edge-tts (Microsoft neural voices, free).
Playback via ffmpeg decode → sounddevice.
Supports streaming TTS: sentences decoded ahead of playback for minimal latency.
"""
import asyncio
import logging
import queue as _queue
import re
import subprocess
import threading as _threading
import time
from typing import Callable, Generator, Iterable, Optional

import numpy as np
import sounddevice as sd

log = logging.getLogger("zara.tts")

EDGE_VOICE = "en-US-AriaNeural"  # free Microsoft neural voice

# Sentence boundary: punctuation followed by whitespace (or end-of-string)
_SENTENCE_END = re.compile(r'(?<=[.!?])\s+')


# ── Audio helpers ──────────────────────────────────────────────────────────────

def _decode_mp3(mp3_bytes: bytes, sample_rate: int = 22050) -> np.ndarray:
    """Decode mp3 bytes to float32 mono PCM via ffmpeg subprocess."""
    result = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error",
            "-i", "pipe:0",
            "-f", "f32le",
            "-ar", str(sample_rate),
            "-ac", "1",
            "pipe:1",
        ],
        input=mp3_bytes,
        capture_output=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg decode failed: {result.stderr.decode()[:200]}")
    return np.frombuffer(result.stdout, dtype=np.float32)


def _play_samples(
    samples: np.ndarray,
    sample_rate: int = 22050,
    amplitude_callback: Optional[Callable[[float], None]] = None,
):
    chunk_size = int(sample_rate * 0.05)
    last_amp_time = 0.0
    with sd.OutputStream(samplerate=sample_rate, channels=1, dtype="float32") as stream:
        for i in range(0, len(samples), chunk_size):
            chunk = samples[i : i + chunk_size]
            stream.write(chunk)
            now = time.monotonic()
            if amplitude_callback and now - last_amp_time >= 0.05:
                rms = float(np.sqrt(np.mean(chunk**2)))
                amplitude_callback(min(rms * 3, 1.0))
                last_amp_time = now
    if amplitude_callback:
        amplitude_callback(0.0)


# ── Sentence splitter ─────────────────────────────────────────────────────────

def iter_sentences(text_chunks: Iterable[str]):
    """
    Buffer streaming text chunks into complete sentences.
    Yields one sentence at a time on .!? followed by whitespace, or end of stream.
    """
    buf = ""
    for chunk in text_chunks:
        buf += chunk
        while True:
            m = _SENTENCE_END.search(buf)
            if not m:
                break
            sentence = buf[: m.start() + 1].strip()
            if sentence:
                yield sentence
            buf = buf[m.end() :]
    remainder = buf.strip()
    if remainder:
        yield remainder


# ── TTS provider ───────────────────────────────────────────────────────────────

def _get_tts_bytes(text: str) -> bytes:
    """Synthesise text to mp3 bytes via edge-tts."""
    import edge_tts
    log.info("TTS: edge-tts voice=%s", EDGE_VOICE)

    async def _run():
        communicate = edge_tts.Communicate(text, voice=EDGE_VOICE)
        audio = b""
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio += chunk["data"]
        return audio

    return asyncio.run(_run())


# ── Public interface ───────────────────────────────────────────────────────────

def speak(
    text: str,
    amplitude_callback: Optional[Callable[[float], None]] = None,
    done_callback: Optional[Callable] = None,
):
    """Synthesise and play text via edge-tts. Blocking."""
    try:
        mp3_bytes = _get_tts_bytes(text)
        if not mp3_bytes:
            log.warning("TTS returned empty audio")
            return
        samples = _decode_mp3(mp3_bytes)
        log.info("Playing %.2fs of audio", len(samples) / 22050)
        _play_samples(samples, amplitude_callback=amplitude_callback)
        log.info("Playback complete")
    except Exception as e:
        log.error("TTS error: %s", e, exc_info=True)
    finally:
        if done_callback:
            done_callback()


def speak_streaming(
    sentence_iter: Iterable[str],
    amplitude_callback: Optional[Callable[[float], None]] = None,
):
    """
    Streaming TTS: decode next sentence ahead of playback for near-zero gap between sentences.

    Architecture:
      decoder thread  — pulls sentences from sentence_iter, fetches TTS bytes, decodes to PCM,
                        pushes numpy arrays into audio_queue (max 2 prefetched)
      playback (main) — drains audio_queue through a single persistent OutputStream
                        (no gaps between sentences since the stream stays open)

    Blocking: returns only after all audio has played.
    """
    SAMPLE_RATE = 22050
    CHUNK = int(SAMPLE_RATE * 0.05)  # 50 ms chunks for amplitude updates

    audio_queue: _queue.Queue = _queue.Queue(maxsize=2)

    def _decode_worker():
        for sentence in sentence_iter:
            sentence = sentence.strip()
            if not sentence:
                continue
            try:
                mp3 = _get_tts_bytes(sentence)
                samples = _decode_mp3(mp3, sample_rate=SAMPLE_RATE)
                audio_queue.put(samples)
            except Exception as e:
                log.error("speak_streaming decode error: %s", e)
        audio_queue.put(None)  # done sentinel

    decoder = _threading.Thread(target=_decode_worker, daemon=True)
    decoder.start()

    last_amp_time = 0.0
    try:
        with sd.OutputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32") as stream:
            while True:
                samples = audio_queue.get()
                if samples is None:
                    break
                for i in range(0, len(samples), CHUNK):
                    c = samples[i : i + CHUNK]
                    stream.write(c)
                    now = time.monotonic()
                    if amplitude_callback and now - last_amp_time >= 0.05:
                        rms = float(np.sqrt(np.mean(c ** 2)))
                        amplitude_callback(min(rms * 3, 1.0))
                        last_amp_time = now
        if amplitude_callback:
            amplitude_callback(0.0)
        log.info("speak_streaming: playback complete")
    except Exception as e:
        log.error("speak_streaming playback error: %s", e)


# Legacy interfaces kept for compatibility
def stream_speech(text: str, voice_id: Optional[str] = None) -> Generator[bytes, None, None]:
    yield _get_tts_bytes(text)


def play_audio_stream(
    audio_generator: Generator[bytes, None, None],
    amplitude_callback: Optional[Callable[[float], None]] = None,
    done_callback: Optional[Callable] = None,
):
    try:
        raw = b"".join(audio_generator)
        if not raw:
            log.warning("TTS returned empty audio")
            return
        samples = _decode_mp3(raw)
        _play_samples(samples, amplitude_callback=amplitude_callback)
    except Exception as e:
        log.error("TTS playback error: %s", e, exc_info=True)
    finally:
        if done_callback:
            done_callback()
