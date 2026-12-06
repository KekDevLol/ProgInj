## @file
# @version ЛР 4
"""Агент-заглушка для отладки и тестов."""
from __future__ import annotations

from typing import Any, Dict

from .base import Agent, register_agent


@register_agent
class DummyAgent(Agent):
    TYPE = "dummy"

    ## @brief Возвращает отображаемое название типа.
    def get_type(self) -> str:
        return "Заглушка"

    ## @brief Возвращает строку для консольного вывода.
    def display(self) -> str:
        return self._summary()

    ## @brief Передаёт текст исполнителю и возвращает ответ.
    def execute(self, prompt: str) -> str:
        if self._runner is not None:
            return self._runner(prompt)
        return f"[dummy:{self._agent_id}] выполнено: {prompt}"

    def _extra_dict(self) -> Dict[str, Any]:
        return {}

    ## @brief Восстанавливает объект из сохранённых данных.
    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "DummyAgent":
        return cls(d["agent_id"], d["name"], d.get("capabilities", ()), d.get("capacity", 1))
