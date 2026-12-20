"""Spec-first tests for work that does not exist yet.

These fail today. They are the contract for the first rounds, so do not delete them:
make them pass by implementing the feature.
"""
import sys, pathlib
from datetime import date
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from app import TodoStore


def test_add_accepts_due_date():
    store = TodoStore()
    todo = store.add("Pay the bill", due=date(2026, 1, 5))
    assert todo.due == date(2026, 1, 5)


def test_overdue_lists_past_due_pending_only():
    store = TodoStore()
    late = store.add("Late one", due=date(2020, 1, 1))
    store.add("Future one", due=date(2099, 1, 1))
    store.complete(late.id)
    assert store.overdue(today=date(2026, 1, 1)) == []


def test_sorted_by_due_puts_undated_last():
    store = TodoStore()
    store.add("No date")
    store.add("Later", due=date(2026, 3, 1))
    store.add("Sooner", due=date(2026, 2, 1))
    assert [t.title for t in store.by_due()] == ["Sooner", "Later", "No date"]


def test_save_and_load_roundtrip(tmp_path):
    store = TodoStore()
    store.add("Persist me", due=date(2026, 4, 1))
    path = tmp_path / "todos.json"
    store.save(path)
    again = TodoStore.load(path)
    assert [(t.title, t.due) for t in again.all()] == [("Persist me", date(2026, 4, 1))]
