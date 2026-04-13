from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value)


class ExamStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"


class AlertLevel(str, Enum):
    NONE = "none"
    LIGHT = "light"
    MODERATE = "moderate"
    CRITICAL = "critical"


@dataclass(slots=True)
class PendingExam:
    exam_id: str
    folder_path: str
    folder_name: str
    patient_name: str
    created_at: str
    registered_at: str
    status: ExamStatus = ExamStatus.PENDING
    last_alert_level: AlertLevel = AlertLevel.NONE

    def minutes_pending(self, now: datetime | None = None) -> int:
        current_time = now or utc_now()
        created_time = parse_timestamp(self.created_at)
        delta = current_time - created_time
        return max(0, int(delta.total_seconds() // 60))

    def to_dict(self) -> dict[str, Any]:
        return {
            "exam_id": self.exam_id,
            "folder_path": self.folder_path,
            "folder_name": self.folder_name,
            "patient_name": self.patient_name,
            "created_at": self.created_at,
            "registered_at": self.registered_at,
            "status": self.status.value,
            "last_alert_level": self.last_alert_level.value,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PendingExam":
        return cls(
            exam_id=data["exam_id"],
            folder_path=data["folder_path"],
            folder_name=data["folder_name"],
            patient_name=data["patient_name"],
            created_at=data["created_at"],
            registered_at=data["registered_at"],
            status=ExamStatus(data.get("status", ExamStatus.PENDING.value)),
            last_alert_level=AlertLevel(data.get("last_alert_level", AlertLevel.NONE.value)),
        )