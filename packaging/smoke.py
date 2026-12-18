"""Exercise the installed binary without sending credentials to a live service."""

import json
import os
import queue
import re
import subprocess
import sys
import threading
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener


def check_panel(binary):
    # Read the private startup URL without echoing it into the CI job log.
    started = queue.Queue()
    with subprocess.Popen(
        [binary, "--panel", "--no-browser"],
        stdout=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
    ) as process:

        def watch():
            for line in process.stdout:
                match = re.fullmatch(
                    r"Sakura panel: (http://127\.0\.0\.1:\d+)/#(\S+)", line.strip()
                )
                if match:
                    started.put(match.groups())
                    return
            started.put(None)

        try:
            threading.Thread(target=watch, daemon=True).start()
            address = started.get(timeout=60)
            if address is None:
                raise RuntimeError("Installed control panel did not start")
            origin, token = address
            client = build_opener(ProxyHandler({}))
            with client.open(origin + "/", timeout=10) as response:
                assert "Sakura AI" in response.read().decode("utf-8")
            headers = {
                "Authorization": "Bearer " + token,
                "Content-Type": "application/json",
                "Origin": origin,
            }
            state = Request(origin + "/api/state", headers=headers)
            with client.open(state, timeout=10) as response:
                assert isinstance(json.load(response), dict)
            stop = Request(origin + "/api/quit", data=b"{}", headers=headers)
            with client.open(stop, timeout=10) as response:
                assert 200 <= response.status < 300
            if process.wait(timeout=30):
                raise RuntimeError("Control panel did not exit cleanly")
        finally:
            if process.poll() is None:
                process.kill()


def main(binary):
    output = subprocess.check_output([binary, "--demo"], timeout=60, encoding="utf-8")
    assert "Sakura" in output and "Discord" in output and "QQ" in output
    subprocess.run(
        [binary, "--check"],
        env=dict(
            os.environ, OPENAI_API_KEY="fixture", DISCORD_TOKEN="fixture", DISCORD_USER_IDS="1"
        ),
        check=True,
        timeout=30,
    )
    check_panel(binary)
    print("Installed demo, configuration check, panel, state and shutdown passed.")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
