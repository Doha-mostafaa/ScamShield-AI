"""Share the web app for a short demo, through ngrok.

    export NGROK_AUTHTOKEN=...            # from your ngrok dashboard
    export SCAMSHIELD_DEMO_PASSWORD=...   # visitors must type this
    python scripts/demo.py                # Ctrl+C closes the public address

This is for demonstrations only, not a way to host the project.
"""

from __future__ import annotations

import os
import sys
import threading
import time

from _path import ROOT  # noqa: F401  (makes "server" importable)

PORT = int(os.getenv("PORT", "8000"))


def main() -> None:
    token = os.getenv("NGROK_AUTHTOKEN", "")
    password = os.getenv("SCAMSHIELD_DEMO_PASSWORD", "")
    if not token:
        sys.exit("Set NGROK_AUTHTOKEN first. The token is on your ngrok dashboard.")
    if len(password) < 8:
        sys.exit("Set SCAMSHIELD_DEMO_PASSWORD to at least 8 characters. Anyone with the address can reach the site.")

    import uvicorn
    from pyngrok import conf, ngrok

    from server import app

    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=PORT, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        if not thread.is_alive():
            sys.exit(f"The server could not start. Is port {PORT} already in use?")
        time.sleep(0.1)

    # Kept in memory only, so the token is not written to a config file.
    conf.get_default().auth_token = token
    tunnel = ngrok.connect(str(PORT), "http")
    try:
        print(f"\nPublic address: {tunnel.public_url}\nPress Ctrl+C to close it.\n")
        while thread.is_alive():
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        ngrok.disconnect(tunnel.public_url)
        ngrok.kill()
        server.should_exit = True
        thread.join(timeout=5)


if __name__ == "__main__":
    main()
