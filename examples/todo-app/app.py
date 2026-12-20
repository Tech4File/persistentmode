"""Core to-do logic.

Deliberately small: no due dates, no persistence, no priorities yet.
Those are the jobs of the first few persistent-mode rounds (see TASKS.md).
"""
from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class Todo:
    id: int
    title: str
    done: bool = False


class TodoStore:
    def __init__(self) -> None:
        self._items: Dict[int, Todo] = {}
        self._next_id = 1

    def add(self, title: str) -> Todo:
        if not title or not title.strip():
            raise ValueError("title must not be empty")
        todo = Todo(id=self._next_id, title=title.strip())
        self._items[todo.id] = todo
        self._next_id += 1
        return todo

    def all(self) -> List[Todo]:
        return list(self._items.values())

    def get(self, todo_id: int) -> Optional[Todo]:
        return self._items.get(todo_id)

    def complete(self, todo_id: int) -> Todo:
        todo = self._items.get(todo_id)
        if todo is None:
            raise KeyError(f"no todo with id {todo_id}")
        todo.done = True
        return todo

    def remove(self, todo_id: int) -> None:
        if todo_id not in self._items:
            raise KeyError(f"no todo with id {todo_id}")
        del self._items[todo_id]

    def pending(self) -> List[Todo]:
        return [t for t in self._items.values() if not t.done]
