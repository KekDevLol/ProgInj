# Руководство программиста

`Menu` принимает пользовательский ввод, `Orchestrator` хранит агентов и задачи и проверяет переходы, `Agent` задаёт контракт исполнителя. `Task` содержит статус и результат. Вызов из пункта 15 проходит через `ControlFacade`.

![Диаграмма классов](diagrams/class_diagram.png)

Фабрика создаёт агента по зарегистрированному типу. Стратегии определяют поиск и выбор агента. Фасад объединяет создание, назначение и выполнение задачи. Точка входа получает общий экземпляр оркестратора через `Orchestrator.instance()`.

Для нового типа реализуется подкласс `Agent` с уникальным `TYPE`, методом восстановления `from_dict` и регистрацией через декоратор `register_agent`. Модуль импортируется из пакета `agents`. Новый критерий поиска реализуется методом `SearchStrategy.matches` и передаётся в `Orchestrator.search`.

```python
from agent_control import ControlFacade, DummyAgent, Orchestrator

control = Orchestrator()
control.register_agent(DummyAgent("d1", "Тест", ["text"]))
task = ControlFacade(control).run_task("Подготовить аннотацию", "text")
print(task.result)
```

В каталоге `code` устанавливаются зависимости для разработки командой `python -m pip install -r requirements-dev.txt`. Тесты запускаются командой `python -m pytest -q`. После изменения публичного API обновляются комментарии и из корня выполняется `doxygen Doxyfile`.

