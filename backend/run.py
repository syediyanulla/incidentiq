"""Stop the simulator and live streams before Uvicorn waits for connections."""

import os

import uvicorn
from main import app, shutdown


class Server(uvicorn.Server):
    def handle_exit(self, sig, frame):
        shutdown.set()
        super().handle_exit(sig, frame)


if __name__ == "__main__":
    try:
        Server(
            uvicorn.Config(
                app,
                host=os.getenv("BIND_HOST", "127.0.0.1"),
                port=int(os.getenv("PORT", "8000")),
                access_log=False,
                timeout_graceful_shutdown=5,
            )
        ).run()
    except KeyboardInterrupt:
        # Uvicorn may propagate Ctrl+C after handling the shutdown signal.
        if not shutdown.is_set():
            raise
