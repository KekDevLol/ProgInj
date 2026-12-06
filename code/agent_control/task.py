## @file
# @version ЛР 4
"""Задача и запись журнала аудита."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

from .exceptions import InvalidTaskStateError


class TaskStatus(str, Enum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    DONE = "done"


## @brief Хранит описание, назначение и результат задачи.
class Task:
    def __init__(self, task_id: str, description: str, capability: str = "") -> None:
        if not task_id.strip() or not description.strip():
            raise ValueError("task_id и description обязательны")
        self._task_id = task_id
        self._description = description
        self._capability = capability.strip().lower()
        self._status = TaskStatus.PENDING
        self._agent_id: Optional[str] = None
        self._result: Optional[str] = None

    ## @brief Идентификатор задачи.
    @property
    def task_id(self) -> str:
        return self._task_id

    ## @brief Исходный текст задачи.
    @property
    def description(self) -> str:
        return self._description

    ## @brief Навык, необходимый для выполнения.
    @property
    def capability(self) -> str:
        return self._capability

    ## @brief Текущее состояние задачи.
    @property
    def status(self) -> TaskStatus:
        return self._status

    ## @brief Идентификатор записи.
    @property
    def agent_id(self) -> Optional[str]:
        return self._agent_id

    ## @brief Ответ исполнителя после выполнения.
    @property
    def result(self) -> Optional[str]:
        return self._result

    ## @brief Назначает исполнителя с проверкой состояния и совместимости.
    def assign(self, agent_id: str) -> None:
        if self._status is not TaskStatus.PENDING:
            raise InvalidTaskStateError(f"Задача {self._task_id} уже имеет статус {self._status.value}")
        self._status, self._agent_id = TaskStatus.ASSIGNED, agent_id

    ## @brief Возвращает задачу в очередь и освобождает занятый слот.
    def unassign(self) -> None:
        if self._status is not TaskStatus.ASSIGNED:
            raise InvalidTaskStateError(f"Задача {self._task_id} не назначена (статус {self._status.value})")
        self._status, self._agent_id = TaskStatus.PENDING, None

    ## @brief Записывает результат назначенной задачи.
    def complete(self, result: str) -> None:
        if self._status is not TaskStatus.ASSIGNED:
            raise InvalidTaskStateError(f"Задача {self._task_id} не назначена (статус {self._status.value})")
        self._status, self._result = TaskStatus.DONE, result

    ## @brief Возвращает строку для консольного вывода.
    def display(self) -> str:
        return (f"[{self._task_id}] {self._description} | навык: {self._capability or 'любой'} | "
                f"статус: {self._status.value} | агент: {self._agent_id or '-'}")

    ## @brief Возвращает данные для записи в JSON.
    def to_dict(self) -> Dict[str, Any]:
        return {"task_id": self._task_id, "description": self._description,
                "capability": self._capability, "status": self._status.value,
                "agent_id": self._agent_id, "result": self._result}

    ## @brief Восстанавливает объект из сохранённых данных.
    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Task":
        t = cls(d["task_id"], d["description"], d.get("capability", ""))
        t._status = TaskStatus(d.get("status", "pending"))
        t._agent_id = d.get("agent_id")
        t._result = d.get("result")
        return t


@dataclass(frozen=True)
class AuditEvent:
    event: str
    details: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    ## @brief Возвращает данные для записи в JSON.
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def __str__(self) -> str:
        return f"{self.timestamp} {self.event}: {self.details}"
