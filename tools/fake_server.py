"""Tiny OpenAI-compatible server for offline testing: python tools/fake_server.py [port]"""
import json, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        body = json.dumps({"data": [{"id": "fake-mini"}, {"id": "fake-large"}]}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0)); req = json.loads(self.rfile.read(n))
        last = [m for m in req["messages"] if m["role"] == "user"][-1]["content"]
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        for w in f"Kupo! You said '{last}', and I think that is lovely.".split(" "):
            self.wfile.write(("data: " + json.dumps({"choices": [{"delta": {"content": w + " "}}]}) + "\n\n").encode())
            self.wfile.flush(); time.sleep(0.03)
        self.wfile.write(b"data: [DONE]\n\n")

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8765), H).serve_forever()
