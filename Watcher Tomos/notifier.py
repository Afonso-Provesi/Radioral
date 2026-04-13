from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime

from models import AlertLevel, PendingExam


@dataclass(slots=True)
class AlertDecision:
    level: AlertLevel
    minutes_pending: int
    message: str


class AlertPolicy:
    def evaluate(self, exam: PendingExam, now: datetime | None = None) -> AlertDecision:
        minutes_pending = exam.minutes_pending(now=now)

        if minutes_pending >= 30:
            level = AlertLevel.CRITICAL
        elif minutes_pending >= 20:
            level = AlertLevel.MODERATE
        elif minutes_pending >= 10:
            level = AlertLevel.LIGHT
        else:
            level = AlertLevel.NONE

        message = (
            f"Tomografia de {exam.patient_name} nao foi enviada ha {minutes_pending} minutos"
        )
        return AlertDecision(level=level, minutes_pending=minutes_pending, message=message)


class AlertService:
    def __init__(self, logger: logging.Logger, policy: AlertPolicy | None = None) -> None:
        self._logger = logger
        self._policy = policy or AlertPolicy()

    def process(self, exam: PendingExam) -> AlertDecision:
        decision = self._policy.evaluate(exam)
        if decision.level == exam.last_alert_level:
            return decision

        if decision.level == AlertLevel.NONE:
            self._logger.info("Exame %s ainda sem alerta ativo.", exam.exam_id)
        elif decision.level == AlertLevel.LIGHT:
            self._logger.warning("ALERTA LEVE: %s", decision.message)
        elif decision.level == AlertLevel.MODERATE:
            self._logger.warning("ALERTA MODERADO: %s", decision.message)
        else:
            self._logger.error("ALERTA CRITICO: %s", decision.message)

        return decision