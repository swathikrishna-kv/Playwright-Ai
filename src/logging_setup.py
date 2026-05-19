"""Configure logging for Excel → agent generation runs."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

_CONFIGURED = False


def setup_generation_logging(workspace_root: Path) -> Path:
    """
    Log to stderr and logs/generation.log under the workspace root.
    Safe to call once per process; subsequent calls are no-ops.
    """
    global _CONFIGURED
    log_dir = workspace_root / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "generation.log"

    if _CONFIGURED:
        return log_file

    fmt = logging.Formatter(
        "%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    root = logging.getLogger()
    root.setLevel(logging.INFO)

    stderr_handler = logging.StreamHandler(sys.stderr)
    stderr_handler.setFormatter(fmt)
    stderr_handler.setLevel(logging.INFO)
    root.addHandler(stderr_handler)

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(fmt)
    file_handler.setLevel(logging.INFO)
    root.addHandler(file_handler)

    _CONFIGURED = True
    return log_file
