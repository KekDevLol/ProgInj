## @file
# @version ЛР 4
"""Фасад: типовые сценарии одним вызовом."""
from __future__ import annotations

from .orchestrator import Orchestrator
from .task import Task


## @brief Объединяет операции типового сценария.
class ControlFacade:
    def __init__(self, orchestrator: Orchestrator) -> None:
        self._orc = orchestrator

    ## @brief Создаёт, назначает и выполняет задачу. При ошибке задача остаётся в достигнутом состоянии.
    # @param description Текст задачи.
    # @param capability Требуемый навык, пустая строка снимает ограничение.
    # @return Завершённая задача.
    # @throws NoSuitableAgentError Нет свободного подходящего агента.
    # @see Orchestrator
    def run_task(self, description: str, capability: str = "") -> Task:
        task = self._orc.create_task(description, capability)
        self._orc.dispatch(task.task_id)
        return self._orc.execute_task(task.task_id)
