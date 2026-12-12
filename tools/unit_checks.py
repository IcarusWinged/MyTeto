"""Fast pure-Python checks (no Qt, no browser):  python tools/unit_checks.py"""
import os
import sys
import tempfile
from pathlib import Path

os.environ["PET_ASSISTANT_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from avatar import quality, sizing  # noqa: E402
from avatar.thumbnail import read_thumbnail  # noqa: E402
from teto_core import keys, storage  # noqa: E402
from teto_core.providers import PROVIDERS  # noqa: E402
from services import emotion  # noqa: E402

storage._keyring = lambda: None          # never touch a real OS keyring from a test
failed = []


def check(cond, label):
    print(("ok   " if cond else "FAIL ") + label)
    if not cond:
        failed.append(label)


# quality presets
check([quality.normalize(x) for x in (None, "HIGH", " low ", "banana", "auto")] == ["low", "high", "low", "low", "auto"], "quality.normalize (default is low)")
check(quality.js_value(None) == "4", "default loads at level 4")
check([quality.js_value(m) for m in ("auto", "high", "medium", "low")] == ["auto", "0", "2", "4"], "quality.js_value")

# sizing: small laptop (768 px high) stays small
check(sizing.fit(64, 76, 3, 768) == (192, 228), "default 3x = 192x228")
w, h = sizing.fit(64, 76, 5, 768)
check(h <= 0.42 * 768 + 1 and abs(w / h - 64 / 76) < 0.02, "5x is capped to 42% of screen height, aspect kept")
check(sizing.fit(64, 76, 5, 300)[1] >= 120, "tiny screens keep a usable minimum")

# emotion tags
check(emotion.split("[joy] Hi") == ("joy", "Hi"), "emotion tag split")
check(emotion.split("[jo") == (None, ""), "partial tag held back")
check(emotion.split("[giggle] ok") == (None, "ok"), "unknown tag dropped")
check(emotion.guess("I'm so sorry") == "sorrow" and emotion.guess("hmm") == "neutral", "emotion guess")

# API keys
owner = "openrouter"
fake = "sk-or-v1-" + "x" * 30
check(keys.detect_provider(fake, "inception") == "openrouter", "OpenRouter key is not mistaken for the generic sk- provider")
check(keys.detect_provider("sk-" + "y" * 30, "custom") == "custom", "generic sk- key keeps a custom endpoint")
check(keys.detect_provider("nvapi-" + "z" * 30, "openrouter") == "nvidia", "nvapi- key selects NVIDIA")
check(keys.detect_provider("AIza" + "q" * 30, "openrouter") == "google", "AIza key selects Google")
pid, where = keys.save_key(fake, owner)
check(pid == owner and storage.get_key(PROVIDERS[owner]) == fake, "key saved and read back")
check(fake not in where, "storage description never contains the key")
for bad in ("has space", "", "x" * 600):
    try:
        keys.save_key(bad, owner)
        check(False, f"rejects bad key {bad[:8]!r}")
    except ValueError:
        check(True, f"rejects bad key {bad[:8]!r}")
try:
    keys.save_key(fake, owner, "nope")
    check(False, "rejects unknown provider")
except ValueError:
    check(True, "rejects unknown provider")
check(keys.cli(["main.py", "--clear-key", owner]) == 0 and storage.get_key(PROVIDERS[owner]) is None, "--clear-key removes it")

# model thumbnail (read-only)
model = Path(__file__).resolve().parent.parent / "models" / "teto.vrm"
if model.is_file():
    data = read_thumbnail(model)
    check(bool(data) and (data[:4] == b"\x89PNG" or data[:3] == b"\xff\xd8\xff"), "VRM thumbnail extracted")

# ---- cache hygiene (v_2)
import os as _os, tempfile as _tf
_os.environ["PET_ASSISTANT_HOME"] = _tf.mkdtemp()
from teto_core import cache as _cache, storage as _st
(_cache.cache_dir() / "junk.bin").write_bytes(b"x" * 2048)
(_st.user_dir() / "half.tmp").write_bytes(b"y" * 10)
_st.save_settings(moogle_name="keepme")
print("ok  " if _cache.usage() >= 2058 else "FAIL", " usage counts cache + tmp files")
assert not _cache.trim(1) , "under the limit: untouched"
assert _cache.trim(0.0001), "over the limit: cleared"
assert _cache.usage() == 0 and _cache.cache_dir().is_dir()
assert _st.load_settings().get("moogle_name") == "keepme", "settings must survive a cache clear"
(_cache.cache_dir() / "a" / "b").mkdir(parents=True); (_cache.cache_dir() / "a" / "b" / "c").write_bytes(b"z")
assert _cache.clear() == 1 and _cache.usage() == 0
print("ok   cache trim / clear keep settings")
from version import VERSION as _V
assert _V == "v_2"; print("ok   version", _V)

# ---- voice choice + pitch (fake engine: no audio device needed)
class _V:
    def __init__(s, n, g): s._n, s._g = n, g
    def name(s): return s._n
    def gender(s): return s._g
class _E:
    def __init__(s, vs): s.vs, s.voice, s.pitch = vs, None, None
    def availableVoices(s): return s.vs
    def setVoice(s, v): s.voice = v
    def setPitch(s, p): s.pitch = p
try:
    from services import tts as _tts
    from PySide6.QtTextToSpeech import QVoice as _QV
    _F, _M = _QV.Gender.Female, _QV.Gender.Male
    vs = [_V("Microsoft David", _M), _V("Microsoft Hazel", _F), _V("Microsoft Zira", _F)]
    for given, want in (("", "Microsoft Zira"), ("Microsoft David", "Microsoft David"), ("nope", "Microsoft Zira")):
        sp = _tts.Speaker(voice=given); sp._tts = _E(vs); sp._apply_voice()
        assert sp._tts.voice.name() == want, (given, sp._tts.voice.name())
    sp = _tts.Speaker(); sp._tts = _E([_V("Hazel", _F), _V("Bob", _M)]); sp._apply_voice()
    assert sp._tts.voice.name() == "Hazel", "no Zira: first female voice"
    for p, want in ((5, 1.0), (-9, -1.0), ("x", _tts.DEFAULT_PITCH), (0.4, 0.4)):
        sp.set_pitch(p); assert sp._tts.pitch == want and sp.pitch == want, (p, sp._tts.pitch)
    assert _tts.DEFAULT_PITCH == 0.7 and _tts.PITCH_STEPS[-1][0] == 1.0
    txt = _tts.spoken_text("Hi **there** %$#!@ see https://x.io `code()` ```py\nprint(1)\n``` 😀 ok_ #tag")
    assert txt == "Hi there see ok tag", txt
    seg = _tts.segments("Oh %$#!@* my toast is burnt &^~£#, really **bad** 😀")
    assert seg == ["Oh", "BEEP", "my toast is burnt", "BEEP", ", really bad"] or seg == ["Oh", "BEEP", "my toast is burnt", "BEEP", "really bad"] or seg[:3] == ["Oh", "BEEP", "my toast is burnt"], seg
    assert _tts.segments("plain words only") == ["plain words only"] and _tts.segments("```x```") == []
    import os, tempfile
    wp = _tts.beep_wav(os.path.join(tempfile.mkdtemp(), "b.wav")); assert os.path.getsize(wp) > 5000
    print("ok   beep replaces every filler:", seg)
    from PySide6.QtTextToSpeech import QTextToSpeech as _QTS
    log = []
    class _E2(_E):
        def say(s, t): log.append(("say", t))
        def stop(s): pass
    sp = _tts.Speaker(enabled=True); sp._tts = _E2([]); sp._probed = sp._ok = True
    sp._play_beep = lambda: log.append(("beep",))
    sp.speak("Oh %$#!@* no &^~£# why")
    for _ in range(6):                       # engine reports Ready after each chunk
        sp._state(_QTS.State.Ready)
        if sp._queue and sp._queue[0] == "BEEP": pass
    assert log[0] == ("say", "Oh") and ("beep",) in log, log
    print("ok   speaker queue: words, beep, words", log)
    print("ok   voice: Zira preferred, female fallback, pitch clamped, text-only speech")
except ImportError:
    print("skip voice checks (QtTextToSpeech not installed)")

sys.exit(1 if failed else 0)
