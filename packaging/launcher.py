"""Windows package entry point. Keep user state outside the installed app."""

import os
import sys
from pathlib import Path

from sakura.__main__ import main


def launch():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    workspace = Path(os.environ["LOCALAPPDATA"]) / "SakuraAI" / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    os.chdir(workspace)
    if len(sys.argv) == 1:
        sys.argv.append("--panel")
    if "--check" in sys.argv:
        # Validate frozen module discovery without contacting a service.
        from sakura import checks, discord_bot, onebot, provider  # noqa: F401
    main()


if __name__ == "__main__":
    launch()
