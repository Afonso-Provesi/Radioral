from __future__ import annotations

import hashlib
import json
import logging
import threading
from pathlib import Path

from models import AlertLevel, PendingExam, utc_now


class PendingExamRegistry:
    def __init__(self, state_file: str | Path, logger: logging.Logger) -> None:
        self._state_file = Path(state_file)
        self._logger = logger
        self._lock = threading.Lock()
        self._exams: dict[str, PendingExam] = {}
        self._load()

    def _load(self) -> None:
        if not self._state_file.exists():
            self._persist()
            return

        try:
            data = json.loads(self._state_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            self._logger.warning(
                "Arquivo de estado invalido em %s. Reinicializando armazenamento local.",
                self._state_file,
            )
            self._persist()
            return

        for item in data.get("pending_exams", []):
            exam = PendingExam.from_dict(item)
            self._exams[exam.exam_id] = exam

    def _persist(self) -> None:
        self._state_file.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "pending_exams": [exam.to_dict() for exam in self._exams.values()],
            "updated_at": utc_now().isoformat(),
        }
        self._state_file.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def has_exam(self, folder_path: str | Path) -> bool:
        exam_id = self._make_exam_id(folder_path)
        with self._lock:
            return exam_id in self._exams

    def register_exam(
        self,
        folder_path: str | Path,
        patient_name: str,
        created_at: str,
    ) -> PendingExam:
        resolved_path = str(Path(folder_path).resolve())
        exam = PendingExam(
            exam_id=self._make_exam_id(resolved_path),
            folder_path=resolved_path,
            folder_name=Path(resolved_path).name,
            patient_name=patient_name,
            created_at=created_at,
            registered_at=utc_now().isoformat(),
        )

        with self._lock:
            if exam.exam_id in self._exams:
                return self._exams[exam.exam_id]

            self._exams[exam.exam_id] = exam
            self._persist()

        self._logger.info(
            "Exame pendente registrado para %s em %s.",
            exam.patient_name,
            exam.folder_path,
        )
        return exam

    def update_alert_level(self, exam_id: str, alert_level: AlertLevel) -> None:
        with self._lock:
            exam = self._exams.get(exam_id)
            if exam is None:
                return

            exam.last_alert_level = alert_level
            self._persist()

    def list_pending(self) -> list[PendingExam]:
        with self._lock:
            return list(self._exams.values())

    @staticmethod
    def _make_exam_id(folder_path: str | Path) -> str:
        resolved = str(Path(folder_path).resolve())
        return hashlib.sha1(resolved.encode("utf-8")).hexdigest()