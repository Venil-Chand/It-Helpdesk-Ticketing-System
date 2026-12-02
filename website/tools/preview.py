"""
Preview the website on your own computer, served the way GitHub Pages
serves it: under /it-helpdesk-ticketing-system/, with 404.html for any
missing address and no directory listings.

    python3 website/tools/preview.py               # port 8000
    python3 website/tools/preview.py --port 8080

Then open http://127.0.0.1:8000/it-helpdesk-ticketing-system/ and stop
the server with Ctrl+C. It listens on 127.0.0.1 only, so nothing outside
your computer can reach it. Only the Python standard library is used.
"""

import argparse
import http.server
import io
import sys
import threading
from pathlib import Path

BASE = "/it-helpdesk-ticketing-system/"
PUBLIC = Path(__file__).resolve().parents[1] / "public"


class PagesHandler(http.server.SimpleHTTPRequestHandler):
    """Static files from website/public, mounted at BASE."""

    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript",
        ".svg": "image/svg+xml",
        ".webp": "image/webp",
        ".woff2": "font/woff2",
    }
    quiet = False

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC), **kwargs)

    def log_message(self, format, *args):
        if not self.quiet:
            super().log_message(format, *args)

    def send_head(self):
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        if path in ("/", BASE.rstrip("/")):
            return self.redirect(BASE)
        if not path.startswith(BASE):
            return self.not_found()
        relative = path[len(BASE) - 1:]
        target = Path(self.translate_path(relative))
        if target.is_dir():
            if not (target / "index.html").is_file():
                return self.not_found()
            if not relative.endswith("/"):
                return self.redirect(path + "/")
        elif not target.is_file():
            return self.not_found()
        self.path = relative
        return super().send_head()

    def list_directory(self, path):
        return self.not_found()

    def redirect(self, location):
        self.send_response(301)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()
        return None

    def not_found(self):
        body = (PUBLIC / "404.html").read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        return io.BytesIO(body)


def serve(port=8000, quiet=False):
    """Start the server in a background thread; return (server, url)."""

    handler = type("Handler", (PagesHandler,), {"quiet": quiet})
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, real_port = server.server_address[:2]
    return server, f"http://{host}:{real_port}{BASE}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    server, url = serve(args.port)
    print(f"Serving {PUBLIC} at {url}")
    print("Press Ctrl+C to stop.")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
