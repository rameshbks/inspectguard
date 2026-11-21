"""On-prem services for the lab: HTTP (8080), SQL-like request/response (5432), bulk transfer (2222).

Run inside a namespace:  ip netns exec db python3 servers.py
"""
import socket
import socketserver
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PAGE = b"x" * 2048


class Http(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", str(len(PAGE)))
        self.end_headers()
        self.wfile.write(PAGE)

    def log_message(self, *a):
        pass


class Sql(socketserver.BaseRequestHandler):
    """Line protocol: each line is a 'query', reply is 256 bytes + newline."""

    def handle(self):
        f = self.request.makefile("rb")
        for line in f:
            if not line.strip():
                break
            try:
                self.request.sendall(b"r" * 256 + b"\n")
            except OSError:
                break


class Bulk(socketserver.BaseRequestHandler):
    """'GET n\\n' -> server sends n bytes. 'PUT n\\n' -> server reads n bytes (exfiltration sink)."""

    def handle(self):
        f = self.request.makefile("rb")
        cmd = f.readline().decode().split()
        if len(cmd) != 2:
            return
        n = int(cmd[1])
        if cmd[0] == "GET":
            chunk = b"b" * 65536
            while n > 0:
                self.request.sendall(chunk[: min(n, len(chunk))])
                n -= len(chunk)
        elif cmd[0] == "PUT":
            while n > 0:
                d = self.request.recv(65536)
                if not d:
                    break
                n -= len(d)
            self.request.sendall(b"OK\n")


class TS(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    servers = [ThreadingHTTPServer(("0.0.0.0", 8080), Http), TS(("0.0.0.0", 5432), Sql), TS(("0.0.0.0", 2222), Bulk)]
    for s in servers:
        s.daemon_threads = True
        threading.Thread(target=s.serve_forever, daemon=True).start()
    threading.Event().wait()


if __name__ == "__main__":
    main()
