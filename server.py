#!/usr/bin/env python3
"""LightLens: plain-language explainer for Lightchain data, powered by the Lightchain API."""
import json, os, re, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
API_BASE = os.environ.get("LIGHTCHAIN_API_BASE", "https://chat-api.mainnet.lightchain.ai/v1")
MODEL = os.environ.get("LIGHTCHAIN_MODEL", "glm-4.7-flash")
MAX_INPUT = 12000

MODES = {
    "transaction": "Explain this blockchain transaction in plain language for a beginner. Say what happened, who sent what to whom, the fee, whether it succeeded, and anything unusual. Quote only facts present in the input. If a field is missing, say it is missing instead of guessing.",
    "error": "Explain this error log in plain language. Say what failed, the most likely cause based only on the log, and concrete next steps to fix it. Do not invent lines that are not in the log.",
    "contract": "Explain what this smart contract code does in plain language: its purpose, main functions, who can call them, and visible risks such as owner powers or unchecked transfers. This is an explanation, not an official audit. Say so clearly.",
    "wallet": "Explain this wallet address and any wallet activity pasted with it in plain language for a beginner. Summarize only the activity present in the input. Never invent a balance, token holding, transaction, or label for the address. If the input is only an address, say clearly that no balance or activity was provided and list what to paste next to get a fuller picture.",
}

WALLET_RE = re.compile(r"0x[0-9a-fA-F]{40}\b")

def build_prompt(mode, text):
    if mode not in MODES:
        raise ValueError("unknown mode")
    text = (text or "").strip()
    if not text:
        raise ValueError("empty input")
    if len(text) > MAX_INPUT:
        raise ValueError("input too long")
    if mode == "wallet" and not WALLET_RE.search(text):
        raise ValueError("wallet mode needs a 0x wallet address (40 hex characters)")
    return [
        {"role": "system", "content": "You are LightLens. Answer in clear English with short headings: What happened, Key facts, What to do next. Never invent hashes, amounts, or addresses."},
        {"role": "user", "content": MODES[mode] + "\n\nINPUT:\n" + text},
    ]

def call_api(messages, api_key=None, opener=None):
    key = api_key if api_key is not None else os.environ.get("LIGHTCHAIN_API_KEY", "")
    if not key:
        raise RuntimeError("LIGHTCHAIN_API_KEY is not set on the server")
    payload = json.dumps({"model": MODEL, "messages": messages, "max_tokens": 700}).encode()
    req = urllib.request.Request(API_BASE + "/chat/completions", data=payload,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key})
    open_fn = opener or urllib.request.urlopen
    with open_fn(req, timeout=180) as resp:
        data = json.loads(resp.read().decode())
    choice = data["choices"][0]["message"]["content"]
    proof = data.get("lightchain", {})
    return {"explanation": choice, "model": data.get("model", MODEL),
            "job_id": proof.get("job_id"), "tx_hash": proof.get("tx_hash"),
            "worker": proof.get("worker")}

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send_json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = (ROOT / "static" / "index.html").read_bytes()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        elif self.path == "/health":
            self.send_json(200, {"ok": True, "model": MODEL, "key_configured": bool(os.environ.get("LIGHTCHAIN_API_KEY"))})
        else:
            self.send_json(404, {"error": "not found"})
    def do_POST(self):
        if self.path != "/api/explain":
            return self.send_json(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length) or b"{}")
            result = call_api(build_prompt(data.get("mode"), data.get("text")))
            self.send_json(200, result)
        except ValueError as e:
            self.send_json(400, {"error": str(e)})
        except urllib.error.HTTPError as e:
            self.send_json(502, {"error": f"Lightchain API returned {e.code}"})
        except Exception as e:
            self.send_json(500, {"error": str(e)})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8787"))
    print(f"LightLens on http://127.0.0.1:{port} model={MODEL}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
