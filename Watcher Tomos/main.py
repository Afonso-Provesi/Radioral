from __future__ import annotations

import argparse
import logging
from pathlib import Path
import sys

from app_config import AppSettings, load_settings
from notifier import AlertService
from state_store import PendingExamRegistry
from watcher import FolderMonitorService


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Monitoramento local de tomografias para controle de exames pendentes."
    )
    parser.add_argument(
        "watch_dir",
        nargs="?",
        help="Diretorio que sera monitorado continuamente.",
    )
    parser.add_argument(
        "--config",
        help="Arquivo JSON com configuracao local da aplicacao.",
    )
    parser.add_argument(
        "--state-file",
        help="Arquivo JSON local para persistencia dos exames pendentes.",
    )
    parser.add_argument(
        "--log-file",
        help="Arquivo local para logs operacionais.",
    )
    parser.add_argument(
        "--scan-interval",
        type=int,
        help="Intervalo em segundos para polling e avaliacao de alertas.",
    )
    return parser


def resolve_settings(args: argparse.Namespace) -> tuple[AppSettings, Path]:
    settings, config_path = load_settings(args.config)
    watch_dir = args.watch_dir or settings.watch_dir
    if not watch_dir:
        raise SystemExit(
            "E necessario informar o diretorio monitorado via argumento ou config.json."
        )

    resolved = AppSettings(
        watch_dir=str(Path(str(watch_dir)).expanduser()),
        state_file=str(Path(args.state_file or settings.state_file).expanduser()),
        log_file=str(Path(args.log_file or settings.log_file).expanduser()),
        scan_interval=int(args.scan_interval or settings.scan_interval),
    )
    return resolved, config_path


def configure_logger(log_file: str | Path) -> logging.Logger:
    logger = logging.getLogger("radioral.monitor")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    logger.propagate = False

    Path(log_file).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    if sys.stderr is not None:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    return logger


def main() -> None:
    args = build_argument_parser().parse_args()
    settings, config_path = resolve_settings(args)
    logger = configure_logger(settings.log_file)
    logger.info("Configuracao carregada a partir de %s.", config_path)
    registry = PendingExamRegistry(settings.state_file, logger=logger)
    alert_service = AlertService(logger=logger)
    monitor = FolderMonitorService(
        watch_dir=settings.watch_dir,
        registry=registry,
        alert_service=alert_service,
        logger=logger,
        scan_interval_seconds=settings.scan_interval,
    )
    monitor.start()


if __name__ == "__main__":
    main()