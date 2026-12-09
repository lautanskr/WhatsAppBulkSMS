"""Entry point for the IC-ECASA 2027 WhatsApp Invitation Manager."""

from __future__ import annotations

from pathlib import Path

from app.ui import run_app


def main() -> None:
    """Start the desktop application rooted at the project directory."""
    project_root = Path(__file__).resolve().parent
    run_app(base_dir=project_root)


if __name__ == "__main__":
    main()
