## @file
# @version ЛР 4
"""Исключения системы."""


## @brief Базовое исключение системы централизованного управления агентами.
class AgentControlError(Exception):
    """Базовое исключение системы централизованного управления агентами."""


## @brief Агент с таким id уже зарегистрирован.
class DuplicateIdError(AgentControlError):
    """Агент с таким id уже зарегистрирован."""


## @brief Агент не найден в реестре.
class AgentNotFoundError(AgentControlError):
    """Агент не найден в реестре."""


## @brief Задача не найдена.
class TaskNotFoundError(AgentControlError):
    """Задача не найдена."""


## @brief У агента исчерпан лимит одновременных задач.
class AgentBusyError(AgentControlError):
    """У агента исчерпан лимит одновременных задач."""


## @brief Агент не умеет выполнять задачу такого типа.
class CapabilityMismatchError(AgentControlError):
    """Агент не умеет выполнять задачу такого типа."""


## @brief Операция недопустима в текущем статусе задачи (например, повторное назначение).
class InvalidTaskStateError(AgentControlError):
    """Операция недопустима в текущем статусе задачи (например, повторное назначение)."""


## @brief Для задачи нет подходящего свободного агента.
class NoSuitableAgentError(AgentControlError):
    """Для задачи нет подходящего свободного агента."""


## @brief У агента нет подключённой реализации (локальная модель / API-клиент).
class AgentNotConnectedError(AgentControlError):
    """У агента нет подключённой реализации (локальная модель / API-клиент)."""


## @brief Ошибка сохранения или загрузки данных.
class StorageError(AgentControlError):
    """Ошибка сохранения или загрузки данных."""
