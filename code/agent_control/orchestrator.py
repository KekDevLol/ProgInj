## @file
# @version ЛР 4
"""Центр управления: все действия с агентами и задачами идут через него."""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Dict, List, Optional, Union

from .agents import Agent, agent_from_dict
from .exceptions import (AgentBusyError, AgentNotFoundError, CapabilityMismatchError,
                         DuplicateIdError, InvalidTaskStateError, NoSuitableAgentError,
                         StorageError, TaskNotFoundError)
from .policies import DispatchPolicy, LeastLoadedPolicy
from .search import SearchByCapability, SearchByName, SearchByType, SearchStrategy
from .task import AuditEvent, Task, TaskStatus


## @brief Управляет реестром, состояниями задач и журналом.
class Orchestrator:
    _instance: Optional["Orchestrator"] = None
    _lock = threading.Lock()

    ## @brief Возвращает общий экземпляр для консольной сессии.
    @classmethod
    def instance(cls) -> "Orchestrator":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    ## @brief Сбрасывает ссылку на общий экземпляр.
    @classmethod
    def reset_instance(cls) -> None:
        with cls._lock:
            cls._instance = None

    def __init__(self, policy: Optional[DispatchPolicy] = None) -> None:
        self._agents: Dict[str, Agent] = {}
        self._tasks: Dict[str, Task] = {}
        self._audit: List[AuditEvent] = []
        self._policy: DispatchPolicy = policy or LeastLoadedPolicy()
        self._task_counter = 0

    ## @brief Текущая стратегия распределения.
    @property
    def policy(self) -> DispatchPolicy:
        return self._policy

    ## @brief Заменяет стратегию распределения.
    def set_policy(self, policy: DispatchPolicy) -> None:
        self._policy = policy
        self._log("policy", f"установлена политика {policy.name}")

    ## @brief Возвращает агента по ID. Неизвестный ID вызывает AgentNotFoundError.
    def get_agent(self, agent_id: str) -> Agent:
        try:
            return self._agents[agent_id]
        except KeyError:
            raise AgentNotFoundError(f"Агент {agent_id!r} не найден") from None

    ## @brief Возвращает задачу по ID. Неизвестный ID вызывает TaskNotFoundError.
    def get_task(self, task_id: str) -> Task:
        try:
            return self._tasks[task_id]
        except KeyError:
            raise TaskNotFoundError(f"Задача {task_id!r} не найдена") from None

    ## @brief Копия списка агентов.
    @property
    def agents(self) -> List[Agent]:
        return list(self._agents.values())

    ## @brief Копия списка задач.
    @property
    def tasks(self) -> List[Task]:
        return list(self._tasks.values())

    ## @brief Копия журнала операций.
    @property
    def audit_log(self) -> List[AuditEvent]:
        return list(self._audit)

    def _log(self, event: str, details: str) -> None:
        self._audit.append(AuditEvent(event, details))

    ## @brief Добавляет агента. Повторный идентификатор отклоняется.
    def register_agent(self, agent: Agent) -> None:
        if agent.agent_id in self._agents:
            raise DuplicateIdError(f"Агент {agent.agent_id} уже зарегистрирован")
        self._agents[agent.agent_id] = agent
        self._log("register", f"{agent.agent_id} ({agent.get_type()})")

    ## @brief Добавляет задачу в очередь и выдаёт новый идентификатор.
    def create_task(self, description: str, capability: str = "") -> Task:
        self._task_counter += 1
        task = Task(f"T{self._task_counter}", description, capability)
        self._tasks[task.task_id] = task
        self._log("create", f"{task.task_id}: {description}")
        return task

    ## @brief Фильтрует реестр по названию, навыку и типу.
    def find_agents(self, query: str = "", capability: str = "", type_name: str = "") -> List[Agent]:
        filters = ((SearchByName(), query), (SearchByCapability(), capability), (SearchByType(), type_name))
        return [a for a in self._agents.values() if all(s.matches(a, q) for s, q in filters)]

    ## @brief Применяет переданный критерий к реестру агентов.
    def search(self, query: str, strategy: SearchStrategy) -> List[Agent]:
        return [a for a in self._agents.values() if strategy.matches(a, query)]

    ## @brief Назначает исполнителя с проверкой состояния и совместимости.
    def assign(self, task_id: str, agent_id: str) -> None:
        task = self.get_task(task_id)
        agent = self.get_agent(agent_id)
        self._require_pending(task)
        if not agent.can_handle(task.capability):
            raise CapabilityMismatchError(
                f"Агент {agent_id} не обладает навыком {task.capability!r}")
        if not agent.has_capacity:
            raise AgentBusyError(f"У агента {agent_id} нет свободных слотов ({agent.load}/{agent.capacity})")
        task.assign(agent_id)
        agent.assign_task(task_id)
        self._log("assign", f"{task_id} -> {agent_id}")

    @staticmethod
    def _require_pending(task: Task) -> None:
        if task.status is not TaskStatus.PENDING:
            raise InvalidTaskStateError(f"Задача {task.task_id} уже имеет статус {task.status.value}")

    ## @brief Выбирает доступного агента по навыку и текущей политике.
    # @param task_id Идентификатор задачи.
    def dispatch(self, task_id: str) -> Agent:
        task = self.get_task(task_id)
        self._require_pending(task)
        candidates = [a for a in self._agents.values()
                      if a.can_handle(task.capability) and a.has_capacity]
        if not candidates:
            raise NoSuitableAgentError(f"Для задачи {task_id} нет свободного агента с навыком "
                                       f"{task.capability or 'любой'!r}")
        agent = self._policy.select(candidates, task)
        self.assign(task_id, agent.agent_id)
        return agent

    ## @brief Возвращает задачу в очередь и освобождает занятый слот.
    def unassign(self, task_id: str) -> None:
        task = self.get_task(task_id)
        agent_id = task.agent_id
        task.unassign()
        if agent_id:
            self.get_agent(agent_id).finish_task(task_id)
        self._log("unassign", f"{task_id} <- {agent_id}")

    ## @brief Выполняет назначенную задачу и освобождает слот при успехе.
    # @param task_id Идентификатор задачи.
    def execute_task(self, task_id: str) -> Task:
        task = self.get_task(task_id)
        if task.status is not TaskStatus.ASSIGNED:
            raise InvalidTaskStateError(f"Задача {task_id} не назначена (статус {task.status.value})")
        agent = self.get_agent(task.agent_id)   # type: ignore[arg-type]
        try:
            result = agent.execute(task.description)
        except Exception as exc:
            self._log("execute_failed", f"{task_id} @ {agent.agent_id}: {exc}")
            raise
        task.complete(result)
        agent.finish_task(task_id)
        self._log("execute", f"{task_id} @ {agent.agent_id} -> готово")
        return task

    ## @brief Формирует сводку по агентам и задачам.
    def report(self) -> str:
        by_status = {s: sum(1 for t in self._tasks.values() if t.status is s) for s in TaskStatus}
        lines = [f"Политика: {self._policy.name}",
                 f"Агентов: {len(self._agents)}, задач: {len(self._tasks)} "
                 f"(ожидают: {by_status[TaskStatus.PENDING]}, в работе: {by_status[TaskStatus.ASSIGNED]}, "
                 f"готово: {by_status[TaskStatus.DONE]})", "", "Агенты:"]
        lines += [f"  {a.display()}" for a in self._agents.values()]
        lines += ["", "Задачи:"] + [f"  {t.display()}" for t in self._tasks.values()]
        return "\n".join(lines)

    ## @brief Записывает состояние в JSON по указанному пути.
    # @param path Путь к файлу состояния.
    def save(self, path: Union[str, Path]) -> None:
        data = {"policy": self._policy.name, "task_counter": self._task_counter,
                "agents": [a.to_dict() for a in self._agents.values()],
                "tasks": [t.to_dict() for t in self._tasks.values()],
                "audit": [e.to_dict() for e in self._audit]}
        try:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:
            raise StorageError(f"Не удалось сохранить: {exc}") from exc

    ## @brief Возвращает состояние из JSON или сообщает о нарушении формата.
    @classmethod
    def load(cls, path: Union[str, Path], policy: Optional[DispatchPolicy] = None) -> "Orchestrator":
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            orch = cls(policy)
            for a in data["agents"]:
                agent = agent_from_dict(a)
                orch._agents[agent.agent_id] = agent
            for t in data["tasks"]:
                task = Task.from_dict(t)
                orch._tasks[task.task_id] = task
                if task.status is TaskStatus.ASSIGNED:
                    if task.agent_id not in orch._agents:
                        raise ValueError(f"задача {task.task_id} назначена неизвестному агенту {task.agent_id}")
                    orch._agents[task.agent_id].assign_task(task.task_id)
            orch._audit = [AuditEvent(**e) for e in data.get("audit", [])]
            orch._task_counter = int(data.get("task_counter", len(orch._tasks)))
            return orch
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise StorageError(f"Не удалось загрузить {path}: {exc}") from exc
