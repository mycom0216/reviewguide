"""표준 라이브러리 http.server 기반 데모 UI + /api/ask + /api/checkdiff(POST)."""
from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from .diffcheck import check_diff, to_dicts
from .rag import ReviewGuide

PAGE = """<!doctype html><meta charset="utf-8"><title>ReviewGuide</title>
<body style="font-family:sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem">
<h1>ReviewGuide</h1><p>팀 코드리뷰 가이드 질문 → 근거 인용 답변 (근거 없으면 기권)</p>
<form onsubmit="go(event)"><input id="q" style="width:75%;padding:.5rem" placeholder="예: PR은 몇 줄 이하가 좋나요?">
<button>질문</button></form><pre id="out" style="white-space:pre-wrap"></pre>
<script>
async function go(e) {
  e.preventDefault();
  const r = await fetch("/api/ask?q=" + encodeURIComponent(q.value));
  const j = await r.json();
  out.textContent = j.text + "\\n\\n" +
    (j.abstained ? "(기권)" : "근거: " + j.citations.map(c => c.chunk_id).join(", "));
}
</script>"""


def make_handler(mate: ReviewGuide):
    class H(BaseHTTPRequestHandler):
        def _send(self, body: str, ctype: str, code: int = 200):
            data = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/api/ask":
                q = parse_qs(u.query).get("q", [""])[0]
                self._send(json.dumps(mate.ask(q).to_dict(), ensure_ascii=False), "application/json")
            else:
                self._send(PAGE, "text/html")

        def do_POST(self):
            if urlparse(self.path).path != "/api/checkdiff":
                self._send("{}", "application/json", 404)
                return
            n = int(self.headers.get("Content-Length", 0))
            diff = self.rfile.read(n).decode("utf-8", "replace")
            self._send(json.dumps(to_dicts(check_diff(diff)), ensure_ascii=False), "application/json")

        def log_message(self, *a):
            pass
    return H


def serve(mate: ReviewGuide, port: int = 8000) -> None:
    print(f"ReviewGuide on http://127.0.0.1:{port}")
    # 로컬 브라우저를 위한 실행 모드다. 모든 인터페이스에 공개하지 않으며 배포 서버의 인증이나 TLS를 구현한 것은 아니다.
    HTTPServer(("127.0.0.1", port), make_handler(mate)).serve_forever()
