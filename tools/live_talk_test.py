"""Live check (offline, against tools/fake_server): Aya thinks, then TALKS while the answer streams, then plays her done move.
Run: python tools/live_talk_test.py"""
import os, sys, tempfile, threading, time
os.environ.update(QT_QPA_PLATFORM="offscreen", PET_ASSISTANT_HOME=tempfile.mkdtemp(), CUSTOM_API_KEY="local")
from pathlib import Path; R=str(Path(__file__).resolve().parent.parent); sys.path[:0]=[R, R+"/tools"]
from http.server import ThreadingHTTPServer
import fake_server
class H(fake_server.H):
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0)); import json
        req = json.loads(self.rfile.read(n)); last = [m for m in req["messages"] if m["role"]=="user"][-1]["content"]
        text = ("Here is the code you asked for.\n```python\nprint('hi')\n```\nDone." if "code" in last else
                "Report received. I will look into it right away, and you will have my answer shortly. Stay put.")
        self.send_response(200); self.send_header("Content-Type","text/event-stream"); self.end_headers()
        time.sleep(0.6)                                   # "thinking" time before the first word
        for w in text.split(" "):
            self.wfile.write(("data: "+json.dumps({"choices":[{"delta":{"content":w+" "}}]})+"\n\n").encode()); self.wfile.flush(); time.sleep(0.04)
        self.wfile.write(b"data: [DONE]\n\n")
threading.Thread(target=ThreadingHTTPServer(("127.0.0.1",8767),H).serve_forever,daemon=True).start()
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication
from teto_core import storage
storage.save_settings(moogle_provider="custom", moogle_custom_url="http://127.0.0.1:8767/v1", moogle_models={"custom":"fake-mini"})
qa=QApplication([])
from ui.teto.widget import TetoWindow
w=TetoWindow(); w.show(); w.move(300,250)
def wait(ms):
    l=QEventLoop(); QTimer.singleShot(ms,l.quit); l.exec()
def trace(question, via_chat, total=9000):
    log=[]; t0=time.time()
    tick=QTimer(); tick.setInterval(40)
    tick.timeout.connect(lambda: log.append((round(time.time()-t0,2), w.state, w.sprite.anim, w.sprite.index)))
    tick.start()
    if via_chat:
        w.open_chat(); w.chat_window.input.setText(question); w.chat_window._send()
    else:
        w.mini_input.setText(question); w.mini_input.returnPressed.emit()
    wait(total); tick.stop()
    # collapse to phases
    ph=[]; 
    for t,s,a,i in log:
        if not ph or ph[-1][1]!=s: ph.append([t,s,{i},a])
        else: ph[-1][2].add(i)
    return ph
for label,q,chat in (("compact bubble","status report",False),("chat box","status report",True),("code answer","write code",True)):
    wait(500); ph=trace(q,chat)
    print(label); [print("  %5.2fs %-12s frames seen: %s (%s)"%(t,s,sorted(f),a)) for t,s,f,a in ph]
    talk=[p for p in ph if p[1].startswith("talk")]
    assert talk and len(talk[0][2])>=3, f"{label}: talking never animated"
    assert ph[0][1] in ("think","idle") and any(p[1] in ("happy","wave") for p in ph), f"{label}: no done move"
    # order: think -> talk -> done
    names=[p[1] for p in ph]; assert names.index(talk[0][1]) < max(i for i,n in enumerate(names) if n in ("happy","wave")), names
    w.new_chat(); wait(300)
print("LIVE TALK OK")
