"""Runs the three tools through LangChain's own tool interface against a local fake server (no key, no credits, localhost only).
Needs: pip install langchain-core        python test_foxapis.py
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from langchain_foxapis import FoxAPIsError, FoxAPIsToolkit

seen = []


class H(BaseHTTPRequestHandler):
    def _go(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n)) if n else None
        seen.append((self.command, self.path, self.headers.get("Authorization"), body))
        if self.headers.get("Authorization") != "Bearer test-key":
            self.send_response(401); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b'{"detail":"bad key"}'); return
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps({"ok": True, "path": self.path}).encode())

    do_GET = _go
    do_POST = _go

    def log_message(self, *a):
        pass


srv = HTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_port}"

tools = {t.name: t for t in FoxAPIsToolkit(api_key="test-key", base_url=base).get_tools()}
assert sorted(tools) == ["foxapis_enrich_person", "foxapis_find_email", "foxapis_uk_company_search"], sorted(tools)
assert all(t.description.startswith("Use when") for t in tools.values())

assert tools["foxapis_enrich_person"].invoke({"name": "Ada Lovelace", "company": "Analytical Engines"})["ok"] is True
assert tools["foxapis_find_email"].invoke({"website": "example.com"})["path"] == "/v1/find_email"
assert tools["foxapis_uk_company_search"].invoke({"q": "Acme"})["path"] == "/v1/companies/search?q=Acme"
assert [(m, p) for m, p, _, _ in seen] == [("POST", "/v1/enrich_person"), ("POST", "/v1/find_email"), ("GET", "/v1/companies/search?q=Acme")], seen
assert seen[0][3]["mode"] == "light" and all(a == "Bearer test-key" for _, _, a, _ in seen)

bad = {t.name: t for t in FoxAPIsToolkit(api_key="wrong", base_url=base).get_tools()}
try:
    bad["foxapis_find_email"].invoke({"website": "example.com"})
    raise SystemExit("expected an error")
except FoxAPIsError as e:
    assert "401" in str(e)
srv.shutdown()
print("langchain-foxapis: ok (3 tools, auth, errors)")
