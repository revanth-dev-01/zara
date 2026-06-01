"""Porcupine wake word detection."""
import threading
from pathlib import Path
from typing import Callable, Optional

import numpy as np
import sounddevice as sd


class WakeWordDetector:
    def __init__(self, access_key: str, keyword_path: Optional[str] = None):
        import pvporcupine

        if keyword_path and Path(keyword_path).exists():
            self._porcupine = pvporcupine.create(
                access_key=access_key, keyword_paths=[keyword_path]
            )
        else:
            # Dev fallback: use built-in keyword
            self._porcupine = pvporcupine.create(
                access_key=access_key, keywords=["jarvis"]
            )

        self._stream: Optional[sd.InputStream] = None
        self._stop_event = threading.Event()
        self._wake_callback: Optional[Callable] = None
        self._amplitude_callback: Optional[Callable[[float], None]] = None

    def start(
        self,
        wake_callback: Callable,
        amplitude_callback: Optional[Callable[[float], None]] = None,
    ):
        self._wake_callback = wake_callback
        self._amplitude_callback = amplitude_callback
        self._stop_event.clear()

        self._stream = sd.InputStream(
            samplerate=self._porcupine.sample_rate,
            blocksize=self._porcupine.frame_length,
            channels=1,
            dtype="float32",
            callback=self._audio_callback,
        )
        self._stream.start()

    def stop(self):
        self._stop_event.set()
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None

    def _audio_callback(self, indata, frames, time, status):
        pcm = (indata[:, 0] * 32767).astype(np.int16)

        # Emit amplitude for orb visualization
        if self._amplitude_callback:
            rms = float(np.sqrt(np.mean(pcm.astype(np.float32) ** 2))) / 32767
            self._amplitude_callback(min(rms * 5, 1.0))

        result = self._porcupine.process(pcm)
        if result >= 0 and self._wake_callback:
            self._wake_callback()

    def __del__(self):
        self.stop()
        if hasattr(self, "_porcupine"):
            self._porcupine.delete()
