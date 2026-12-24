"""Supported public interface; implementation lives in haenv.app.cli."""
import os

if os.name == "nt":
    raise SystemExit("haenv does not run on Windows itself. Install and run it in WSL (https://learn.microsoft.com/windows/wsl).")

from haenv.app.cli import (  # noqa: E402
    CONFIG_OVERLAY_ENV,
    OUT,
    ROOT,
    TEXT_SUFFIXES,
    apply_config_overlay,
    config_layers,
    load_cfg,
    main,
    rebuild_blockers,
)

__all__ = ['CONFIG_OVERLAY_ENV', 'OUT', 'ROOT', 'TEXT_SUFFIXES', 'apply_config_overlay', 'config_layers', 'load_cfg', 'main', 'rebuild_blockers']

if __name__ == "__main__":
    raise SystemExit(main())
