## @file
# @version ЛР 4
"""Фабрика агентов по строковому типу."""
from __future__ import annotations

from typing import Iterable, Tuple

from .base import Agent, agent_types


## @brief Создаёт экземпляры зарегистрированных типов агентов.
class AgentFactory:
    @staticmethod
    def _type(kind: str) -> type:
        try:
            return agent_types()[kind.strip().lower()]
        except KeyError:
            raise ValueError(f"неизвестный тип {kind!r}") from None

    ## @brief Возвращает параметры настройки выбранного типа.
    @staticmethod
    def option_prompts(kind: str) -> Tuple[Tuple[str, str, str], ...]:
        return AgentFactory._type(kind).OPTIONS

    ## @brief Создаёт агента по ключу типа и параметрам.
    @staticmethod
    def create(kind: str, agent_id: str, name: str, capabilities: Iterable[str] = (),
               capacity: int = 1, **options) -> Agent:
        return AgentFactory._type(kind)(agent_id, name, capabilities, capacity, **options)
