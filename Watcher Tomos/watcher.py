from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from notifier import AlertService
from state_store import PendingExamRegistry
from validator import extract_patient_name, is_exam_directory

try:
    from watchdog.events import FileSystemEventHandler
    from watchdog.observers import Observer

    WATCHDOG_AVAILABLE = True
except ImportError:  # pragma: no cover - fallback for offline bootstrap
    FileSystemEventHandler = object
    Observer = None
    WATCHDOG_AVAILABLE = False


class FolderMonitorService:
    def __init__(
        self,
        watch_dir: str | Path,
        registry: PendingExamRegistry,
        alert_service: AlertService,
        logger: logging.Logger,
        scan_interval_seconds: int = 30,
    ) -> None:
        self._watch_dir = Path(watch_dir).expanduser().resolve()
        self._registry = registry
        self._alert_service = alert_service
        self._logger = logger
        self._scan_interval_seconds = scan_interval_seconds
        self._known_directories: set[str] = set()
        self._observer: Observer | None = None
        self._stop_event = threading.Event()

    def start(self) -> None:
        self._stop_event.clear()
        self._ensure_watch_dir()
        self._bootstrap_existing_folders()

        if WATCHDOG_AVAILABLE:
            self._start_watchdog()
        else:
            self._logger.warning(
                "Biblioteca watchdog indisponivel. Monitoramento continuara em modo polling."
            )

        self._logger.info("Monitoramento iniciado em %s.", self._watch_dir)

        try:
            while not self._stop_event.is_set():
                self._poll_for_new_directories()
                self._process_alerts()
                self._stop_event.wait(self._scan_interval_seconds)
        except KeyboardInterrupt:
            self._logger.info("Encerrando monitoramento por interrupcao manual.")
        finally:
            self.stop()

    def stop(self) -> None:
        self._stop_event.set()
        if self._observer is not None:
            self._observer.stop()
            self._observer.join()
            self._observer = None

    def register_exam_folder(self, folder_path: str | Path) -> None:
        path = Path(folder_path).resolve()
        resolved_path = str(path)
        self._known_directories.add(resolved_path)

        if not is_exam_directory(path):
            return

        if self._registry.has_exam(path):
            return

        try:
            patient_name = extract_patient_name(path.name)
            created_at = self._resolve_created_at(path)
            self._registry.register_exam(
                folder_path=path,
                patient_name=patient_name,
                created_at=created_at,
            )
        except ValueError as error:
            self._logger.warning("Pasta ignorada em %s: %s", path, error)

    def _ensure_watch_dir(self) -> None:
        if not self._watch_dir.exists() or not self._watch_dir.is_dir():
            raise FileNotFoundError(
                f"Diretorio monitorado nao encontrado: {self._watch_dir}"
            )

    def _bootstrap_existing_folders(self) -> None:
        for child in self._watch_dir.iterdir():
            if child.is_dir():
                self.register_exam_folder(child)

    def _poll_for_new_directories(self) -> None:
        current_directories = {
            str(path.resolve())
            for path in self._watch_dir.iterdir()
            if path.is_dir()
        }

        for new_directory in sorted(current_directories - self._known_directories):
            self.register_exam_folder(new_directory)

        self._known_directories.update(current_directories)

    def _process_alerts(self) -> None:
        for exam in self._registry.list_pending():
            decision = self._alert_service.process(exam)
            self._registry.update_alert_level(exam.exam_id, decision.level)

    def _start_watchdog(self) -> None:
        event_handler = _ExamFolderEventHandler(self)
        observer = Observer()
        observer.schedule(event_handler, str(self._watch_dir), recursive=False)
        observer.start()
        self._observer = observer

    @staticmethod
    def _resolve_created_at(path: Path) -> str:
        stat_result = path.stat()
        timestamp = getattr(stat_result, "st_birthtime", None) or stat_result.st_ctime
        return datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat()


class _ExamFolderEventHandler(FileSystemEventHandler):
    def __init__(self, service: FolderMonitorService) -> None:
        self._service = service

    def on_created(self, event) -> None:
        if event.is_directory:
            self._service.register_exam_folder(event.src_path)