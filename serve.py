#!/usr/bin/env python3
"""Static server for the Ensō site.

Python's built-in http.server ignores Range requests, which means the browser
cannot seek the hero video and the scroll-scrubbed header silently stops
working. This adds Range support, so the site behaves the way it will on a
real host.

    python3 serve.py            # http://127.0.0.1:8934
    python3 serve.py 3000       # pick another port
"""

import http.server
import os
import re
import socketserver
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))


class RangeHandler(http.server.SimpleHTTPRequestHandler):
    def send_head(self):
        path = self.translate_path(self.path)
        if os.path.isdir(path) or not os.path.isfile(path):
            self._limit = None
            return super().send_head()

        rng = self.headers.get("Range")
        if not rng:
            self._limit = None
            return super().send_head()

        match = re.match(r"bytes=(\d*)-(\d*)", rng)
        if not match:
            self._limit = None
            return super().send_head()

        size = os.path.getsize(path)
        start = int(match.group(1)) if match.group(1) else 0
        end = int(match.group(2)) if match.group(2) else size - 1
        end = min(end, size - 1)
        if start > end:
            self.send_error(416)
            return None

        f = open(path, "rb")
        f.seek(start)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        self._limit = end - start + 1
        return f

    def copyfile(self, source, outputfile):
        limit = getattr(self, "_limit", None)
        if limit is None:
            return super().copyfile(source, outputfile)
        remaining = limit
        while remaining > 0:
            chunk = source.read(min(65536, remaining))
            if not chunk:
                break
            outputfile.write(chunk)
            remaining -= len(chunk)

    def log_message(self, *args):
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8934
    os.chdir(ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer(("127.0.0.1", port), RangeHandler) as httpd:
        print("Ensō running at http://127.0.0.1:%d  (Ctrl+C to stop)" % port)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nstopped")


if __name__ == "__main__":
    main()
