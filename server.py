"""Read-only, loopback-only blog API for the pagination exercise."""

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from posts import get_posts

POSTS = [{"id": i, "title": f"Field note {i}"} for i in range(1, 24)]


class BlogHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path, _, query = self.path.partition("?")
        if path == "/posts":
            status, payload = get_posts(POSTS, query)
        else:
            status, payload = 404, {"error": "Unknown route"}

        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        # Leave arbitrary request queries out of the workflow logs.
        pass


def make_server(port=0):
    return ThreadingHTTPServer(("127.0.0.1", port), BlogHandler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8080)
    with make_server(parser.parse_args().port) as server:
        print(f"http://127.0.0.1:{server.server_port}/posts", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
