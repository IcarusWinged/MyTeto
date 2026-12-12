"""Optional text-to-speech using the operating system's own voice (QtTextToSpeech):
Windows -> SAPI/OneCore, Linux -> speech-dispatcher, macOS -> NSSpeech. OFF by default; no audio is ever played
unless the user turns it on in Settings -> Chat."""
from __future__ import annotations

from PySide6.QtCore import QObject, Signal

MAX_CHARS = 600
DEFAULT_PITCH = 0.5           # -1 (low) .. +1 (highest the engine allows); high by default for Teto's bright voice
PITCH_STEPS = ((0.0, "Normal"), (0.5, "High (default)"), (0.8, "Extra high"), (1.0, "Huge high (max)"))
PREFERRED_VOICE = "zira"      # Microsoft Zira (US English, female) when installed, else any female voice


def spoken_text(text: str) -> str:
    """Only the words: no code, links, emoji, symbols, markdown marks or frustration fillers are read out."""
    import re

    text = re.sub(r"```.*?```|`[^`]*`", " ", text, flags=re.S)          # code
    text = re.sub(r"https?://\S+|www\.\S+", " ", text)                   # links
    text = re.sub(r"[#@£&%$!*~^_=<>|\\/\[\]{}]{2,}", " ", text)         # filler bursts / ascii decoration
    text = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200b]", "", text)   # emoji, dingbats
    text = re.sub(r"[*_#>`~|]+", " ", text)                              # leftover markdown marks
    return " ".join(text.split())


def clamp_pitch(p) -> float:
    try:
        return max(-1.0, min(1.0, float(p)))
    except (TypeError, ValueError):
        return DEFAULT_PITCH


class Speaker(QObject):
    speaking_changed = Signal(bool)

    def __init__(self, enabled: bool = False, parent=None, voice: str = "", pitch: float = DEFAULT_PITCH):
        super().__init__(parent)
        self.pitch = clamp_pitch(pitch)
        self.voice_name = voice or ""          # "" = pick a female system voice automatically
        self.enabled = bool(enabled)
        self._tts = None
        self._probed = False
        self._ok = False

    @property
    def available(self) -> bool:
        """True when this machine has a default speech engine."""
        if not self._probed:
            self._probed = True
            try:
                from PySide6.QtTextToSpeech import QTextToSpeech

                self._ok = any(e != "mock" for e in QTextToSpeech.availableEngines())
            except ImportError:
                self._ok = False
        return self._ok

    def _engine(self):
        if self._tts is None:
            from PySide6.QtTextToSpeech import QTextToSpeech

            self._tts = QTextToSpeech(self)            # no engine name given: the platform default
            self._apply_voice()
            self._tts.stateChanged.connect(lambda s: self.speaking_changed.emit(s == QTextToSpeech.State.Speaking))
        return self._tts

    def voices(self) -> list[tuple[str, str]]:
        """[(name, 'Female'/'Male'/'Unknown')] of the installed system voices."""
        if not self.available:
            return []
        try:
            return [(v.name(), v.gender().name) for v in self._engine().availableVoices()]
        except Exception:
            return []

    def _apply_voice(self) -> None:
        """Use the chosen voice; with none chosen prefer a female one, and raise the pitch a little (Teto's voice is bright)."""
        from PySide6.QtTextToSpeech import QVoice

        try:
            vs = self._tts.availableVoices()
            pick = next((v for v in vs if v.name() == self.voice_name), None) if self.voice_name else None
            pick = pick or next((v for v in vs if PREFERRED_VOICE in v.name().lower()), None)
            pick = pick or next((v for v in vs if v.gender() == QVoice.Gender.Female), None)
            if pick is not None:
                self._tts.setVoice(pick)
            self._tts.setPitch(self.pitch)
        except Exception:
            pass

    def set_pitch(self, pitch) -> None:
        self.pitch = clamp_pitch(pitch)
        if self._tts is not None:
            try:
                self._tts.setPitch(self.pitch)
            except Exception:
                pass

    def set_voice(self, name: str) -> None:
        self.voice_name = name or ""
        if self._tts is not None:
            self._apply_voice()

    def set_enabled(self, on: bool) -> None:
        self.enabled = bool(on)
        if not self.enabled:
            self.stop()

    def speak(self, text: str) -> None:
        text = spoken_text(text)[:MAX_CHARS]
        if self.enabled and text and self.available:
            self.stop()
            self._engine().say(text)

    def say_now(self, text: str) -> None:
        """Speak even when 'Read answers aloud' is off (the Settings 'Test voice' button)."""
        if self.available:
            self.stop()
            self._engine().say(text)

    def stop(self) -> None:
        if self._tts is not None:
            self._tts.stop()
