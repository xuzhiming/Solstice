#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ -d "../out/preview/walk" ] && [ ! -d "walk" ]; then cd ../out/preview; fi
exec python3 -c '
import http.server
import webbrowser

with http.server.ThreadingHTTPServer(("127.0.0.1", 0), http.server.SimpleHTTPRequestHandler) as server:
    url = f"http://127.0.0.1:{server.server_port}/walk/"
    print(url, flush=True)
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
'
