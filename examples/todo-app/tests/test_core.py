import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import pytest
from app import TodoStore


def test_add_returns_todo_with_id():
    store = TodoStore()
    todo = store.add("Buy milk")
    assert todo.id == 1 and todo.title == "Buy milk" and todo.done is False


def test_empty_title_rejected():
    with pytest.raises(ValueError):
        TodoStore().add("   ")


def test_complete_marks_done():
    store = TodoStore()
    todo = store.add("Ship it")
    store.complete(todo.id)
    assert store.get(todo.id).done is True


def test_pending_excludes_done():
    store = TodoStore()
    a = store.add("a")
    store.add("b")
    store.complete(a.id)
    assert [t.title for t in store.pending()] == ["b"]
