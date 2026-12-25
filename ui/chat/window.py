"""The chat window: every message in its own named, rounded box; code blocks are syntax highlighted."""
from __future__ import annotations

import shiboken6
from PySide6.QtCore import QEvent, QPoint, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QGuiApplication, QTextOption
from PySide6.QtWidgets import (QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea,
                               QSizeGrip, QSizePolicy, QTextBrowser, QToolButton, QVBoxLayout, QWidget)

from ui.chat.render import to_html
from ui.fonts import scaled


def palette(st: dict) -> dict:
    bg = QColor(st["bubble_bg"])
    dark = bg.lightness() < 128
    fg = QColor(st["bubble_fg"])
    muted = QColor(fg)
    muted.setAlpha(160)
    return {"fg": fg.name(), "muted": fg.name(), "style": "monokai" if dark else "friendly",
            "code_bg": "#272822" if dark else "#f0f0f0", "inline_bg": "#3a3550" if dark else "#e9e3f3",
            "size": scaled(int(st.get("font", 11))), "mono": int(st.get("font", 11))}


class FitBrowser(QTextBrowser):
    """Text area that is always exactly as tall as its content at its current width (nothing cropped, no gaps)."""

    def fit(self):
        if not shiboken6.isValid(self):
            return
        w = self.width()
        if w > 20:
            doc = self.document()
            doc.setTextWidth(w)
            self.setFixedHeight(max(18, int(doc.size().height()) + 4))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.fit()


class Message(QFrame):
    def __init__(self, who: str, text: str, mine: bool, pal: dict):
        super().__init__()
        self.setObjectName("msg_mine" if mine else "msg_bot")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 10)
        lay.setSpacing(3)
        self.name = QLabel(who, objectName="msgname", textFormat=Qt.PlainText)
        self.body = FitBrowser()
        b = self.body
        b.setFrameShape(QFrame.NoFrame)
        b.setOpenLinks(False)
        b.setOpenExternalLinks(False)
        b.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        b.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        b.document().setDocumentMargin(0)
        b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        b.setWordWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)   # long words / code lines never escape the box
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        b.document().documentLayout().documentSizeChanged.connect(lambda _s: b.fit())
        self.name.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.name.setVisible(bool(who))
        lay.addWidget(self.name)
        lay.addWidget(b)
        self.text = text
        self.set_text(text, pal)

    def set_text(self, text: str, pal: dict):
        self.text = text
        self.body.setHtml(to_html(text, pal))
        self.refit()

    def refit(self):
        if not shiboken6.isValid(self.body):
            return
        """Size the text area to exactly its content at the current width (no empty gaps, nothing cut off)."""
        self.body.fit()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        QTimer.singleShot(0, self.refit)


class ChatWindow(QWidget):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(450, 580)
        self.setMinimumSize(340, 380)
        self._drag: QPoint | None = None
        self._live: Message | None = None
        self._pending: str | None = None
        self._sig = None
        self._css = None
        self._restyling = False
        self._raise_pending = False
        self._flush = QTimer(self, singleShot=True, interval=70, timeout=self._apply_pending)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 16, 16, 16)
        self.card = QFrame(objectName="card")
        self.shadow = QGraphicsDropShadowEffect(blurRadius=28, xOffset=0, yOffset=6)
        self.shadow.setColor(QColor(0, 0, 0, 120))
        self.card.setGraphicsEffect(self.shadow)
        self.outer = outer
        self._maxed, self._collapsed = False, False
        self._normal_geo = None
        outer.addWidget(self.card)
        col = QVBoxLayout(self.card)
        col.setContentsMargins(14, 12, 14, 12)
        col.setSpacing(8)

        head = QHBoxLayout()
        self.icon = QLabel()
        self.title = QLabel("", objectName="title", textFormat=Qt.PlainText)
        self.title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)   # shrinks instead of pushing the buttons
        self.title.setMinimumWidth(40)
        self._title_full = ""
        head.addWidget(self.icon)
        head.addWidget(self.title, 1)
        self.tools = {}
        for name, tip, fn in (("save", "Save this chat to chat.txt", lambda: owner.save_chat()),
                              ("trash", "Clear the chat", lambda: owner.new_chat())):
            b = QPushButton(cursor=Qt.PointingHandCursor, toolTip=tip)
            b.setFixedSize(32, 28)
            b.setIconSize(QSize(24, 24))
            b.clicked.connect(lambda _=False, fn=fn: fn())
            head.addWidget(b)
            self.tools[name] = b
        for name, tip, fn in (("minimize", "Collapse to the title bar", lambda: self.toggle_collapsed()),
                              ("maximize", "Full screen", lambda: self.toggle_maximized())):
            b = QPushButton(cursor=Qt.PointingHandCursor, toolTip=tip)
            b.setFixedSize(32, 28)
            b.setIconSize(QSize(24, 24))
            b.clicked.connect(lambda _=False, fn=fn: fn())
            head.addWidget(b)
            self.tools[name] = b
        x = QToolButton(objectName="close", text="✕", cursor=Qt.PointingHandCursor)
        x.clicked.connect(self.hide)
        head.addWidget(x)
        col.addLayout(head)

        self.scroll = QScrollArea(widgetResizable=True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.box = QWidget(objectName="msgs")
        self.rows = QVBoxLayout(self.box)
        self.rows.setContentsMargins(0, 0, 4, 0)
        self.rows.setSpacing(8)
        self.rows.addStretch(1)
        self.scroll.setWidget(self.box)
        self._stick = True                                # keep the newest message in view until you scroll up
        bar = self.scroll.verticalScrollBar()
        bar.rangeChanged.connect(lambda _a, hi: bar.setValue(hi) if self._stick else None)
        bar.valueChanged.connect(lambda v: setattr(self, "_stick", v >= bar.maximum() - 4))
        col.addWidget(self.scroll, 1)

        bottom = QHBoxLayout()
        self.input = QLineEdit()
        self.input.returnPressed.connect(self._send)
        self.send = QPushButton(objectName="primary", cursor=Qt.PointingHandCursor, toolTip="Send")
        self.send.setFixedSize(40, 30)
        self.send.setIconSize(QSize(24, 24))
        self.busy = False
        self.send.clicked.connect(self._send)
        bottom.addWidget(self.input, 1)
        bottom.addWidget(self.send)
        grip = QSizeGrip(self)                       # resizes the whole window, so messages re-wrap to the new width
        grip.setFixedSize(16, 16)
        bottom.addWidget(grip, 0, Qt.AlignBottom | Qt.AlignRight)
        self.grip = grip
        self.body_widgets = (self.scroll, self.input, self.send, grip)       # hidden while collapsed
        col.addLayout(bottom)

    # ------------------------------------------------------------ content
    def _signature(self):
        o = self.owner
        last = o.messages[-1][1] if o.messages else ""
        return (o.chat_css(), self._maxed, len(o.messages), hash(last), o.char_name)

    def refresh(self, force: bool = False):
        """Cheap: re-render only if the style or the messages changed since the last render (no flicker on reopen)."""
        if force or self._sig != self._signature():
            self.restyle()

    def restyle(self):
        if self._restyling:
            return
        self._restyling = True
        try:
            self._restyle()
        finally:
            self._restyling = False
            self._sig = self._signature()

    def _restyle(self):
        o = self.owner
        css = o.chat_css()
        if css != self._css:                                 # the same stylesheet again would repolish every child
            self._css = css
            self.setStyleSheet(css)
        self._title_full = f"Chat with {o.char_name}"
        self._elide_title()
        frame = o.sheet.frames["idle"][0]
        self.icon.setPixmap(frame.scaled(frame.width() * 2, frame.height() * 2, Qt.KeepAspectRatio, Qt.FastTransformation)
                            if frame.height() * 2 <= 40 else frame.scaledToHeight(36, Qt.FastTransformation))
        self.input.setPlaceholderText(o.ch.lines["placeholder"])
        for name, b in self.tools.items():
            b.setIcon(o.icon("restore" if (name == "maximize" and self._maxed) else name))
            if name == "maximize":
                b.setToolTip("Restore size" if self._maxed else "Full screen")
        self.set_busy(self.busy)
        self.rebuild()

    def restyle_icons(self):
        o = self.owner
        for name, b in self.tools.items():
            b.setIcon(o.icon("restore" if (name == "maximize" and self._maxed) else name))
            if name == "maximize":
                b.setToolTip("Restore size" if self._maxed else "Full screen")
        self._sig = self._signature()

    def rebuild(self):
        while self.rows.count() > 1:
            self._discard(self.rows.takeAt(0))
        self._live = None
        for who, text, mine in self.owner.messages:
            self._add(who, text, mine)
        self._to_bottom()

    @classmethod
    def _discard(cls, item):
        """Remove a layout item AND every widget inside it (rows are nested layouts, not widgets)."""
        if item.widget():
            item.widget().hide()
            item.widget().deleteLater()
        elif item.layout():
            lay = item.layout()
            while lay.count():
                cls._discard(lay.takeAt(0))
            lay.deleteLater()

    def _add(self, who: str, text: str, mine: bool) -> Message:
        msg = Message(who, text, mine, palette(self.owner.style))
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        if mine:
            row.addStretch(1)
        row.addWidget(msg, 6)
        if not mine:
            row.addStretch(1)
        self.rows.insertLayout(self.rows.count() - 1, row)
        return msg

    def add(self, who: str, text: str, mine: bool):
        self._add(who, text, mine)
        self._to_bottom()

    def note(self, text: str):
        self._add("", text, False)
        self._to_bottom()

    def stream(self, text: str):
        """Live answer: re-highlighting is coalesced (at most every 70 ms)."""
        self._pending = text
        if not self._flush.isActive():
            self._flush.start()

    def _apply_pending(self):
        if self._pending is None:
            return
        text, self._pending = self._pending, None
        if self._live is None:
            self._live = self._add(self.owner.char_name, text, False)
        else:
            self._live.set_text(text, palette(self.owner.style))
        self._to_bottom()

    def finish(self, text: str):
        self._flush.stop()
        self._pending = None
        if self._live is None:
            self._add(self.owner.char_name, text, False)
        else:
            self._live.set_text(text, palette(self.owner.style))
        self._live = None
        self._to_bottom()

    def abort(self):
        self._flush.stop()
        self._pending = None
        if self._live:
            self._live.deleteLater()
            self._live = None

    def set_busy(self, busy: bool):
        self.busy = busy
        self.send.setIcon(self.owner.icon("stop" if busy else "send", ink=(42, 32, 48)))   # dark ink on the blue button
        self.send.setToolTip("Stop" if busy else "Send")

    def _to_bottom(self):
        self._stick = True
        bar = self.scroll.verticalScrollBar()
        QTimer.singleShot(0, lambda: bar.setValue(bar.maximum()))

    # ------------------------------------------------------------ full screen / collapse
    def toggle_maximized(self):
        """Fill the screen (a frameless window, so we size it ourselves); the card keeps its rounded corners."""
        if self._collapsed:
            self.toggle_collapsed()
        if not self._maxed:
            self._normal_geo = self.geometry()
            screen = QGuiApplication.screenAt(self.geometry().center()) or QGuiApplication.primaryScreen()
            self.outer.setContentsMargins(0, 0, 0, 0)       # one single rounded shape: the card IS the window
            self.shadow.setEnabled(False)                   # no shadow halo: it read as a second rounded window
            self.setMaximumSize(16777215, 16777215)
            self.setGeometry(screen.availableGeometry())
            self._maxed = True
        else:
            self.outer.setContentsMargins(16, 16, 16, 16)
            self.shadow.setEnabled(True)
            self._maxed = False
            if self._normal_geo:
                self.setGeometry(self._normal_geo)
        self.grip.setVisible(not self._maxed)
        self.restyle_icons()
        QTimer.singleShot(0, self._refit_all)
        self._to_bottom()
        self.owner.raise_()                                 # Teto stays on top of the full-screen chat

    def toggle_collapsed(self):
        """Shrink to just the title bar and back."""
        if self._maxed:
            self.toggle_maximized()
        if not self._collapsed:
            self._full_h = self.height()
            self._collapsed = True
            for w in self.body_widgets:
                w.hide()
            self.setMinimumHeight(0)
            self.card.layout().activate()
            self.setFixedHeight(self.card.layout().sizeHint().height() + 32)
        else:
            self._collapsed = False
            self.setMinimumHeight(380)
            self.setMaximumHeight(16777215)
            for w in self.body_widgets:
                w.show()
            self.resize(self.width(), getattr(self, "_full_h", 580))
            self._to_bottom()
        self.tools["minimize"].setToolTip("Expand" if self._collapsed else "Collapse to the title bar")

    def _raise_owner(self):
        self._raise_pending = False
        if self.isVisible():
            self.owner.raise_()

    def _elide_title(self):
        fm = self.title.fontMetrics()
        self.title.setText(fm.elidedText(self._title_full, Qt.ElideRight, max(40, self.title.width())))

    def event(self, e):
        if e.type() == QEvent.WindowActivate and not self._raise_pending:   # Teto always sits above the chat box
            self._raise_pending = True
            QTimer.singleShot(120, self._raise_owner)
        # the app font was switched (Settings > Font): documents keep the old font, so re-render and re-fit everything
        if e.type() in (QEvent.ApplicationFontChange, QEvent.FontChange) and self.isVisible() and not self._restyling:
            QTimer.singleShot(0, lambda: self.refresh(force=True))
        return super().event(e)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._elide_title()
        QTimer.singleShot(0, self._refit_all)

    def _refit_all(self):
        for msg in self.box.findChildren(Message):
            try:
                msg.refit()
            except RuntimeError:                              # rebuilt meanwhile: that row is already gone
                pass

    def _send(self):
        if self.owner.worker:
            self.owner.stop_reply()
            return
        text = self.input.text().strip()
        if text and self.owner.submit(text, chat=True):
            self.input.clear()

    # ------------------------------------------------------------ window
    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.owner.stop_reply() if self.owner.worker else self.hide()
        else:
            super().keyPressEvent(e)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and e.position().y() < 70 and not self._maxed:
            self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._drag is not None:
            self.move(e.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, _):
        self._drag = None
