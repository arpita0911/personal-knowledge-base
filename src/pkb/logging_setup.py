import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

_FMT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def setup_logging(log_dir: Path, level: str = "INFO", *, console: bool = True) -> None:
    """Idempotent. Logs hold questions and document names, never document text or credentials."""
    root = logging.getLogger("pkb")
    if getattr(root, "_pkb_configured", False):
        return
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        fh = RotatingFileHandler(log_dir / "pkb.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
        fh.setFormatter(logging.Formatter(_FMT))
        root.addHandler(fh)
    except OSError:
        pass  # logging must never stop the app
    if console:
        ch = logging.StreamHandler()
        ch.setFormatter(logging.Formatter(_FMT))
        root.addHandler(ch)
    root._pkb_configured = True  # type: ignore[attr-defined]
