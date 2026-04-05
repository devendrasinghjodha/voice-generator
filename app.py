from __future__ import annotations

import socket
import threading
import time
from contextlib import closing
from urllib.request import urlopen

import webview


def _pick_free_port() -> int:
    with closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as s:
        s.bind(("127.0.0.1", 0))
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        return int(s.getsockname()[1])


def _run_server(port: int, ready_flag: threading.Event, stop_flag: threading.Event) -> None:
    import uvicorn

    from backend.server import app

    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)

    def _run() -> None:
        ready_flag.set()
        server.run()

    t = threading.Thread(target=_run, daemon=True)
    t.start()

    while not stop_flag.is_set():
        time.sleep(0.15)

    server.should_exit = True


def main() -> None:
    port = _pick_free_port()

    ready = threading.Event()
    stop = threading.Event()

    th = threading.Thread(target=_run_server, args=(port, ready, stop), daemon=True)
    th.start()
    ready.wait(timeout=5)

    url = f"http://127.0.0.1:{port}/"

    # Wait for the server to actually be reachable (uvicorn startup time varies).
    deadline = time.time() + 15
    while time.time() < deadline:
        try:
            with urlopen(f"http://127.0.0.1:{port}/api/health", timeout=0.5) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.2)

    window = webview.create_window(
        "AI Voice Studio",
        url,
        width=1200,
        height=780,
        min_size=(980, 680),
    )

    def on_closed() -> None:
        stop.set()

    window.events.closed += on_closed
    webview.start(private_mode=False)


if __name__ == "__main__":
    main()
