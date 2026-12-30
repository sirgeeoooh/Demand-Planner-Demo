"""Shared setup for tests that need a real database. pytest finds this file by its name."""

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from db import get_engine
from history import lock_history
from models import Base
from sample_data import build_items, build_suppliers
from sample_movements import build_movements
from sample_orders import build_orders


@pytest.fixture(scope="session")
def test_connection():
    """A practice copy of the tables, kept apart from yours and thrown away at the end."""
    with get_engine().connect() as connection:
        connection.execute(text("CREATE SCHEMA practice_for_tests"))
        connection.execute(text("SET LOCAL search_path TO practice_for_tests"))
        Base.metadata.create_all(connection)

        with Session(connection, join_transaction_mode="create_savepoint") as session:
            suppliers = build_suppliers()
            items = build_items(preferred=suppliers[0], backup=suppliers[2])
            items_by_sku = {item.sku: item for item in items}
            orders = build_orders(items_by_sku)
            session.add_all([*suppliers, *items, *orders])
            session.add_all(build_movements(items_by_sku, orders))
            session.commit()
        lock_history(connection)

        yield connection
        connection.rollback()  # nothing above was saved for good, so this removes all of it


@pytest.fixture
def session(test_connection):
    """Each test starts from the same sample data. Its own changes are undone afterwards."""
    undo_point = test_connection.begin_nested()
    with Session(test_connection, join_transaction_mode="create_savepoint") as session:
        yield session
    undo_point.rollback()
