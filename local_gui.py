"""Serve the classifier and reply generator on a local browser page."""

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from reply_generator.draft_reply import MODEL, draft_reply


ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = 8765
ADDRESS = f"{HOST}:{PORT}"
URL = f"http://{ADDRESS}"
OLLAMA_URL = "http://127.0.0.1:11434"
MAX_MESSAGE_LENGTH = 8000
MAX_REQUEST_BYTES = 64 * 1024


def load_classifier():
    path = ROOT / "main model version" / "predict.py"
    spec = importlib.util.spec_from_file_location("urgency_classifier", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, module.load_model()


class LocalApp(ThreadingHTTPServer):
    def __init__(self):
        self.classifier, self.model = load_classifier()
        self.page = (ROOT / "gui" / "index.html").read_bytes()
        self.ollama_process = None
        self.ollama_lock = threading.Lock()
        self.used_reply_model = False
        self.closing = threading.Event()
        super().__init__((HOST, PORT), Handler)

    def ensure_ollama(self):
        if self.ollama_ready():
            return
        executable = shutil.which("ollama")
        if self.ollama_process is None or self.ollama_process.poll() is not None:
            if executable is None:
                raise RuntimeError("Install Ollama and download qwen3.5:4b to draft replies.")
            self.ollama_process = subprocess.Popen(
                [executable, "serve"],
                env={**os.environ, "OLLAMA_HOST": OLLAMA_URL},
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        for _ in range(50):
            if self.ollama_ready():
                return
            time.sleep(0.1)
        raise RuntimeError("Ollama did not start. Open Ollama and try again.")

    def draft(self, message):
        with self.ollama_lock:
            if self.closing.is_set():
                raise RuntimeError("Message Lab is closing.")
            self.ensure_ollama()
            self.used_reply_model = True
            return draft_reply(message)

    @staticmethod
    def ollama_ready():
        try:
            with urlopen(f"{OLLAMA_URL}/api/version", timeout=0.25) as response:
                return response.status == 200
        except (URLError, TimeoutError):
            return False

    def stop_models(self):
        self.closing.set()
        with self.ollama_lock:
            process = self.ollama_process
            if process is not None and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            elif self.used_reply_model:
                request = Request(
                    f"{OLLAMA_URL}/api/generate",
                    data=json.dumps({"model": MODEL, "keep_alive": 0}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                with urlopen(request, timeout=5) as response:
                    response.read()
            self.ollama_process = None
            self.used_reply_model = False

    def server_close(self):
        super().server_close()
        try:
            self.stop_models()
        except OSError as error:
            print(f"Could not finish releasing Qwen: {error}", file=sys.stderr)


class Handler(BaseHTTPRequestHandler):
    def send_body(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, value):
        self.send_body(status, json.dumps(value).encode("utf-8"), "application/json")

    def do_GET(self):
        if self.headers.get("Host") != ADDRESS or self.path != "/":
            self.send_error(404)
            return
        self.send_body(200, self.server.page, "text/html; charset=utf-8")

    def do_POST(self):
        if self.headers.get("Host") != ADDRESS or self.headers.get("Origin") != URL:
            self.send_json(403, {"error": "Open the GUI at " + URL + "."})
            return
        if self.path not in ("/classify", "/draft", "/shutdown"):
            self.send_json(404, {"error": "Unknown action."})
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(415, {"error": "Expected a JSON message."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_REQUEST_BYTES:
                raise ValueError("The request is empty or too large.")
            payload = json.loads(self.rfile.read(length))
            if self.path == "/shutdown":
                self.close_app()
                return
            if self.server.closing.is_set():
                raise RuntimeError("Message Lab is closing.")
            message = payload.get("message") if isinstance(payload, dict) else None
            if not isinstance(message, str) or not message.strip():
                raise ValueError("Enter a support message.")
            if len(message) > MAX_MESSAGE_LENGTH:
                raise ValueError("Keep the message under 8,000 characters.")
            if self.path == "/classify":
                # The original classifier splits on literal spaces.
                result = self.server.classifier.predict(
                    message.replace("\r\n", " ").replace("\n", " ").replace("\r", " "),
                    self.server.model,
                )
            else:
                result = {"draft": self.server.draft(message)}
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_json(400, {"error": "The message could not be read."})
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
        except (RuntimeError, OSError) as error:
            self.send_json(503, {"error": str(error)})
        else:
            self.send_json(200, result)

    def close_app(self):
        result = {}
        try:
            self.server.stop_models()
        except OSError:
            result["warning"] = "Could not confirm that Ollama released Qwen from memory."
        try:
            self.send_json(200, result)
        finally:
            self.server.shutdown()


def prepare_reply_model(app):
    executable = shutil.which("ollama")
    if executable is None:
        raise RuntimeError("Install Ollama or run the full demo setup script for your operating system.")
    app.ensure_ollama()
    env = {**os.environ, "OLLAMA_HOST": OLLAMA_URL}
    installed = subprocess.run(
        [executable, "show", MODEL],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if installed.returncode != 0:
        print(f"Downloading {MODEL} (about 4 GB)…", flush=True)
        subprocess.run([executable, "pull", MODEL], env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setup-ollama", action="store_true", help="Download the reply model before opening the GUI")
    args = parser.parse_args()
    with LocalApp() as app:
        try:
            if args.setup_ollama:
                prepare_reply_model(app)
            print(f"Open {URL} · Ctrl+C to stop", flush=True)
            threading.Thread(target=webbrowser.open, args=(URL,), daemon=True).start()
            app.serve_forever()
        except (RuntimeError, OSError, subprocess.CalledProcessError) as error:
            parser.exit(1, f"Message Lab: {error}\n")
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
