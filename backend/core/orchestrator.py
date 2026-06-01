"""ZARA state machine orchestrator."""
import asyncio
import logging
import threading
import time
import uuid
from datetime import date
from pathlib import Path
from typing import Callable, Optional

from config import ZARA_ROOT, settings
from core.memory import get_global_store
from models import OrbState

log = logging.getLogger("zara.orchestrator")


class ZaraOrchestrator:
    def __init__(self, broadcast: Callable[[dict], None]):
        self._broadcast = broadcast
        self._state = OrbState.idle
        self._memory = get_global_store()
        self._session_id: Optional[str] = None
        self._session_start: Optional[float] = None
        self._transcript_parts: list[str] = []
        self._conv_messages: list[dict] = []
        self._session_memory_context: str = ""
        self._running = False
        self._wake_detector = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    # ── State management ─────────────────────────────────────────────────────

    def _set_state(self, state: OrbState):
        log.info("State: %s → %s", self._state.value, state.value)
        self._state = state
        self._emit({"type": "state_change", "state": state.value})

    def _emit(self, msg: dict):
        if self._loop and self._loop.is_running():
            asyncio.run_coroutine_threadsafe(
                self._async_broadcast(msg), self._loop
            )

    async def _async_broadcast(self, msg: dict):
        self._broadcast(msg)

    # ── Public API ───────────────────────────────────────────────────────────

    def start(self, loop: asyncio.AbstractEventLoop):
        self._loop = loop
        self._running = True
        threading.Thread(target=self._wake_loop, daemon=True).start()
        # Auto-deliver morning briefing on startup if not yet done today
        if settings.morning_briefing_enabled and not self._memory.briefing_delivered_today():
            threading.Thread(target=self._run_pipeline, daemon=True).start()

    def stop(self):
        self._running = False
        if self._wake_detector:
            self._wake_detector.stop()

    @property
    def state(self) -> OrbState:
        return self._state

    # ── Wake word loop ────────────────────────────────────────────────────────

    def _wake_loop(self):
        from core.wake_word import WakeWordDetector

        if not settings.picovoice_access_key:
            print("[ZARA] No Picovoice key — wake word disabled. Use HTTP /trigger to test.")
            return

        self._wake_detector = WakeWordDetector(
            access_key=settings.picovoice_access_key,
            keyword_path=settings.wake_word_path or None,
        )
        self._wake_detector.start(
            wake_callback=self._on_wake,
            amplitude_callback=lambda a: self._emit({"type": "audio_amplitude", "value": a}),
        )
        while self._running:
            time.sleep(0.1)

    # ── Pipeline entry points ──────────────────────────────────────────────────

    def _on_wake(self):
        if self._state != OrbState.idle:
            return
        threading.Thread(target=self._run_pipeline, daemon=True).start()

    def trigger(self):
        """Manually trigger pipeline (for testing without wake word)."""
        if self._state != OrbState.idle:
            return
        threading.Thread(target=self._run_pipeline, daemon=True).start()

    def _run_pipeline(self):
        from core.stt import record_until_silence

        # Evaluate briefing gate BEFORE create_session — briefing_delivered_today()
        # checks for any session today, so creating the session first would always
        # make it return True and silently skip the briefing.
        run_briefing = (
            settings.morning_briefing_enabled
            and not self._memory.briefing_delivered_today()
        )

        self._session_id = str(uuid.uuid4())
        self._session_start = time.time()
        self._transcript_parts = []
        self._conv_messages = []
        self._session_memory_context = ""
        self._memory.create_session(self._session_id)
        log.info("Pipeline started — session=%s", self._session_id)

        if run_briefing:
            log.info("Running morning briefing")
            self._run_morning_briefing()
            return

        # Build memory context once per session
        self._session_memory_context = self._memory.get_memory_context()
        if self._session_memory_context:
            log.info("Memory context loaded (%d chars)", len(self._session_memory_context))

        # LISTENING — first turn
        self._set_state(OrbState.listening)
        audio = record_until_silence(
            amplitude_callback=lambda a: self._emit({"type": "audio_amplitude", "value": a})
        )

        if not audio:
            log.warning("No speech captured — aborting pipeline")
            self._end_session("", "No speech detected")
            return

        self._run_turn(audio)

    # ── Tool event callback ────────────────────────────────────────────────────

    def _on_tool_event(self, event_type: str, tool_name: str, risk: str, result: Optional[str] = None):
        msg: dict = {"type": event_type, "tool_name": tool_name, "risk": risk}
        if event_type == "tool_done" and result is not None:
            msg["result"] = result[:200]
        self._emit(msg)

        # Push a task_update event so the TaskFeed refreshes immediately
        if event_type == "tool_done" and tool_name == "save_task_output":
            self._emit({"type": "task_update"})

    # ── Conversation turn ──────────────────────────────────────────────────────

    def _run_turn(self, audio: bytes):
        """Transcribe audio, stream LLM → sentence-split → TTS pipeline, open follow-up window."""
        from core.stt import transcribe
        from core.llm import stream_response
        from core.tts import speak_streaming, iter_sentences

        log.info("Audio captured: %d bytes — transcribing…", len(audio))
        self._set_state(OrbState.thinking)

        try:
            text = transcribe(audio)
        except Exception as e:
            log.error("Transcription failed: %s", e, exc_info=True)
            self._emit({"type": "error", "message": str(e)})
            self._end_session("", "STT failed")
            return

        if not text:
            log.warning("Transcript empty — ending session")
            self._end_session("", "No speech in audio")
            return

        log.info("Transcript: %r", text)
        self._emit({"type": "transcript", "text": text})
        self._memory.add_message(self._session_id, "user", text)
        self._transcript_parts.append(text)

        # Inject memory context on the first turn of each session
        if len(self._transcript_parts) == 1 and self._session_memory_context:
            self._conv_messages.append({
                "role": "user",
                "content": f"[Session context — use silently]\n{self._session_memory_context}",
            })
            self._conv_messages.append({"role": "assistant", "content": "Understood."})

        if len(self._transcript_parts) == 1:
            fts_context = self._memory.get_context(text)
            for c in fts_context:
                self._conv_messages.append({"role": "user", "content": c})

        self._conv_messages.append({"role": "user", "content": text})

        # ── Streaming LLM → TTS pipeline ──────────────────────────────────────
        # The decoder thread in speak_streaming drives _llm_text_stream, which
        # drives the LLM generator. Sentences are decoded as they arrive and
        # played back gaplessly while the LLM continues generating.
        response_parts: list[str] = []
        llm_error: list[Optional[Exception]] = [None]

        def _llm_text_stream():
            try:
                for chunk in stream_response(
                    self._conv_messages,
                    on_tool_event=self._on_tool_event,
                ):
                    if isinstance(chunk, str):
                        response_parts.append(chunk)
                        self._emit({"type": "llm_chunk", "text": chunk})
                        yield chunk
                    # dict (tool signal) already handled via on_tool_event
            except Exception as e:
                llm_error[0] = e
                log.error("LLM failed: %s", e, exc_info=True)
                self._emit({"type": "error", "message": str(e)})

        log.info("Starting streaming TTS pipeline (turn %d)…", len(self._transcript_parts))
        self._set_state(OrbState.speaking)
        self._emit({"type": "tts_playing"})

        speak_streaming(
            iter_sentences(_llm_text_stream()),
            amplitude_callback=lambda a: self._emit({"type": "audio_amplitude", "value": a}),
        )

        # speak_streaming is blocking — all audio has played by this point
        if llm_error[0]:
            self._end_session(text, "LLM failed")
            return

        response_text = "".join(response_parts)
        log.info("LLM response (%d chars): %r…", len(response_text), response_text[:100])

        if not response_text:
            log.warning("LLM returned empty response")
            self._end_session(text, "Empty LLM response")
            return

        self._memory.add_message(self._session_id, "assistant", response_text)
        self._conv_messages.append({"role": "assistant", "content": response_text})

        self._on_tts_done()

    def _on_tts_done(self):
        self._start_follow_up_window()

    def _start_follow_up_window(self):
        """Listen for follow-up speech. If heard, continue conversation."""
        log.info("Follow-up window open (%ds)…", settings.follow_up_timeout_seconds)
        self._set_state(OrbState.listening)
        threading.Thread(target=self._follow_up_record, daemon=True).start()

    def _follow_up_record(self):
        from core.stt import record_until_silence
        audio = record_until_silence(
            amplitude_callback=lambda a: self._emit({"type": "audio_amplitude", "value": a}),
            max_wait=float(settings.follow_up_timeout_seconds),
        )
        if not audio:
            log.info("No follow-up speech — ending session")
            self._end_session("\n".join(self._transcript_parts), "Session ended naturally")
            return
        log.info("Follow-up speech detected — continuing conversation")
        self._run_turn(audio)

    def _end_session(self, transcript: str, summary: str):
        dur = int((time.time() - (self._session_start or time.time())) * 1000)
        if self._session_id:
            self._memory.close_session(self._session_id, dur, transcript, summary)
        self._set_state(OrbState.idle)
        self._emit({"type": "audio_amplitude", "value": 0.0})

        # Trigger autoDream consolidation in background if thresholds met
        threading.Thread(target=self._maybe_dream, daemon=True).start()

    def _maybe_dream(self):
        try:
            from agents.dream import should_dream, run_dream
            if should_dream(self._memory):
                log.info("autoDream triggered after session close")
                run_dream(self._memory)
        except Exception as e:
            log.warning("autoDream error: %s", e)

    # ── Morning briefing ──────────────────────────────────────────────────────

    def _run_morning_briefing(self):
        from core.llm import stream_response
        from core.tts import speak_streaming, iter_sentences
        from tools.calendar import get_calendar_events
        from tools.email_reader import get_priority_emails

        self._set_state(OrbState.thinking)

        calendar_info = get_calendar_events("today")
        email_info = get_priority_emails(5)
        today = date.today().strftime("%A, %B %d, %Y")

        user_name = settings.user_name
        greeting_name = f", {user_name}" if user_name else ""

        briefing_prompt = (
            f"Today is {today}.\n\n"
            f"Calendar:\n{calendar_info}\n\n"
            f"Email:\n{email_info}\n\n"
            f"Deliver a spoken morning briefing for {user_name or 'the user'}. "
            "Rules: speak naturally as if talking to a person — no markdown, no lists, no bullet points. "
            f"Start with a warm time-appropriate greeting{greeting_name}. "
            "Cover: today's date and day of week, up to 3 calendar highlights (skip if none), "
            "a one-sentence email summary (skip if no emails). "
            "End with one short, energising closing line. "
            "Total length: under 45 seconds of speech (roughly 100-120 words). "
            "Be warm and direct — this is the first thing they hear today."
        )

        messages = [{"role": "user", "content": briefing_prompt}]
        response_parts: list[str] = []

        def _briefing_stream():
            for chunk in stream_response(messages):
                if isinstance(chunk, str):
                    response_parts.append(chunk)
                    yield chunk

        self._set_state(OrbState.speaking)
        self._emit({"type": "tts_playing"})
        speak_streaming(
            iter_sentences(_briefing_stream()),
            amplitude_callback=lambda a: self._emit({"type": "audio_amplitude", "value": a}),
        )

        response_text = "".join(response_parts)
        if response_text:
            out_dir = ZARA_ROOT / "briefings"
            out_dir.mkdir(exist_ok=True)
            (out_dir / f"{date.today()}.md").write_text(response_text)
            self._on_tts_done()
        else:
            self._end_session("", "Briefing failed")
