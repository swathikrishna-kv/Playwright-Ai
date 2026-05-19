from __future__ import annotations

import argparse
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

from src.generator import generate_from_excel
from src.logging_setup import setup_generation_logging

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate Playwright Python test suites from Excel test cases using Claude Agent SDK."
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to the input Excel file (.xlsx) containing test cases.",
    )
    parser.add_argument(
        "--output",
        default="output",
        help="Directory where generated test suites will be written (default: output).",
    )
    parser.add_argument(
        "--model",
        default="claude-sonnet-4-20250514",
        help="Claude model identifier (default: claude-sonnet-4-20250514).",
    )
    return parser


def main() -> int:
    load_dotenv()
    workspace_root = Path(__file__).resolve().parent
    log_path = setup_generation_logging(workspace_root)
    print(f"Logging to {log_path}", flush=True)
    logger.info("Generation logging: %s", log_path)

    parser = build_parser()
    args = parser.parse_args()

    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    if not anthropic_key:
        parser.error("Credentials missing. Set ANTHROPIC_API_KEY in your .env file.")

    # Allow model override via env var
    model = os.getenv("MODEL", args.model)

    outputs = generate_from_excel(
        input_excel=args.input,
        output_dir=args.output,
        model=model,
        workspace_root=workspace_root,
    )

    print(f"Generated suites for {len(outputs)} feature(s):")
    for item in outputs:
        print(f"- {item.feature_name}: {item.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
