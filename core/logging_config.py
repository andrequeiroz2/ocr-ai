import inspect
import logging
import sys
from pathlib import Path

from loguru import logger

from core.config import get_settings


def setup_logging() -> None:
    """Configura Loguru: console colorido + arquivo JSON rotativo. Intercepta uvicorn."""
    settings = get_settings()

    # Remove handler padrão do loguru
    logger.remove()

    # Console: formato legível para desenvolvimento
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | {message}",
        level=settings.log_level,
        colorize=True,
    )

    # Arquivo: JSON serializado para análise
    log_path = Path(settings.log_dir)
    log_path.mkdir(parents=True, exist_ok=True)
    logger.add(
        log_path / "app.log",
        format="{message}",
        level=settings.log_level,
        serialize=True,
        rotation="100 MB",
        retention="30 days",
        compression="zip",
    )

    # Intercepta logs do uvicorn e do logging padrão
    _intercept_standard_logging()


def _intercept_standard_logging() -> None:
    """Redireciona logs do stdlib e uvicorn para o Loguru."""
    standard_loggers = ("uvicorn", "uvicorn.error", "uvicorn.access")
    for name in standard_loggers:
        logging_logger = logging.getLogger(name)
        logging_logger.handlers = [_InterceptHandler()]
        logging_logger.propagate = False


class _InterceptHandler(logging.Handler):
    """Handler que envia logs do stdlib para o Loguru."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno  # type: ignore[assignment]

        frame, depth = inspect.currentframe(), 0
        while frame and (depth == 0 or frame.f_code.co_filename == logging.__file__):
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )
