"""Chat text -> safe, highlighted HTML for the chat window (Qt rich text). Everything is escaped; only our own tags are emitted."""
from __future__ import annotations

import html
import re

try:
    from pygments import highlight
    from pygments.formatters import HtmlFormatter
    from pygments.lexers import TextLexer, get_lexer_by_name
    from pygments.util import ClassNotFound
except ImportError:     # highlighting is optional: code still shows, just without colours
    highlight = None

FENCE = re.compile(r"```[ \t]*([\w+#.-]*)[^\n]*\n(.*?)(?:```|\Z)", re.S)
CODE_WORDS = re.compile(
    r"\b(code|script|snippet|function|regex|regular expression|program|class|method|algorithm|implement|"
    r"python|javascript|typescript|java|kotlin|swift|c\+\+|c#|golang|rust|php|ruby|sql|bash|powershell|html|css|json|"
    r"yaml|dockerfile|pyside|pyqt|react|node|api request|stack ?trace|traceback|compile|debug|refactor|one-?liner)\b",
    re.I)
MONO = "'Consolas','Menlo','DejaVu Sans Mono',monospace"


def has_code(text: str) -> bool:
    return "```" in text


def wants_code(user_text: str) -> bool:
    """True when the question is about code, so the answer belongs in the chat box, not the tiny bubble."""
    return has_code(user_text) or bool(CODE_WORDS.search(user_text))


def strip_markdown(text: str) -> str:
    """Plain one-line text for the tiny bubble: code blocks removed, no markdown marks."""
    text = FENCE.sub(" ", text)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"(?<!\S)\*\*(\w[^*\n]*?)\*\*|(?<!\S)__(\w[^_\n]*?)__|(?<!\S)\*(\w[^*\n]*?)\*(?!\w)", lambda m: m.group(1) or m.group(2) or m.group(3), text)   # paired marks only: "#@$*" keeps its star
    text = re.sub(r"^\s*#{1,6}\s+", "", text, flags=re.M)
    return re.sub(r"\s+", " ", text).strip()


def _lexer(lang: str, code: str):
    if not highlight:
        return None
    try:
        return get_lexer_by_name(lang.lower()) if lang else TextLexer()
    except ClassNotFound:
        return TextLexer()


def _code_block(code: str, lang: str, pal: dict) -> str:
    fmt = HtmlFormatter(style=pal["style"], noclasses=True, nowrap=True) if highlight else None
    bg = fmt.style.background_color if fmt else pal["code_bg"]
    fg = pal["fg"]
    body = highlight(code.rstrip("\n"), _lexer(lang, code), fmt) if fmt else html.escape(code.rstrip("\n"))
    label = html.escape(lang) if lang else "code"
    return (f'<table width="100%" cellpadding="9" cellspacing="0" style="margin-top:6px;margin-bottom:6px">'
            f'<tr><td bgcolor="{bg}"><div style="color:{pal["muted"]};font-size:{max(8, pal.get("mono", 11) - 2)}px">{label}</div>'
            f'<pre style="margin:2px 0 0 0;white-space:pre-wrap;font-family:{MONO};font-size:{max(8, pal.get("mono", 11) - 1)}px;color:{fg}">{body}</pre>'
            f'</td></tr></table>')


def _text(chunk: str, pal: dict) -> str:
    out = html.escape(chunk.strip("\n"))
    out = re.sub(r"`([^`\n]+)`", lambda m: f'<span style="font-family:{MONO};font-size:{pal.get("mono", 11)}px;background-color:{pal["inline_bg"]}">&nbsp;{m.group(1)}&nbsp;</span>', out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", out)
    out = re.sub(r"(?m)^#{1,6}\s+(.*)$", r"<b>\1</b>", out)
    out = re.sub(r"(?m)^\s*[-*]\s+", "&nbsp;• ", out)
    return out.replace("\n", "<br>")


def to_html(text: str, pal: dict) -> str:
    """pal: fg, muted, code_bg, inline_bg, style (pygments style name)."""
    parts, pos = [], 0
    for m in FENCE.finditer(text):
        if m.start() > pos and text[pos:m.start()].strip():
            parts.append(_text(text[pos:m.start()], pal))
        parts.append(_code_block(m.group(2), m.group(1), pal))
        pos = m.end()
    if text[pos:].strip():
        parts.append(_text(text[pos:], pal))
    return f'<div style="color:{pal["fg"]};font-size:{pal.get("size", 11)}px">{"".join(parts) or "…"}</div>'


def shorten(text: str, sentences: int = 2, words: int = 30) -> str:
    """Hard cap for non-code answers, whatever the model does: at most `sentences` sentences and `words` words."""
    text = re.sub(r"\s+", " ", text).strip()
    parts = re.findall(r"[^.!?…]+[.!?…]+(?:\s|$)|[^.!?…]+$", text)
    out = " ".join(p.strip() for p in parts[:sentences]) if parts else text
    w = out.split(" ")
    if len(w) > words:
        out = " ".join(w[:words]).rstrip(",;: ") + "…"
    return out
