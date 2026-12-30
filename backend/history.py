"""Protects the stock history and the forecast changes. seed.py runs this, and it is safe to run again."""

from sqlalchemy import inspect, text

LOCKED_TABLES = ["stock_movements", "forecast_changes"]


def add_entered_on(connection):
    """Upgrades a stock_movements table made before the entered_on column existed."""
    columns = [column["name"] for column in inspect(connection).get_columns("stock_movements")]
    if "entered_on" in columns:
        return False
    connection.execute(text("ALTER TABLE stock_movements ADD COLUMN entered_on DATE"))
    # Most sample rows were entered the day they happened. The two July corrections came later.
    connection.execute(
        text(
            """
            UPDATE stock_movements
            SET entered_on = CASE
                WHEN moved_on = '2026-07-31' AND reason IN ('Sale recorded late', 'Count found one more')
                THEN DATE '2026-08-03'
                ELSE moved_on
            END
            """
        )
    )
    connection.execute(text("ALTER TABLE stock_movements ALTER COLUMN entered_on SET NOT NULL"))
    connection.execute(
        text(
            "ALTER TABLE stock_movements ADD CONSTRAINT entered_on_or_after_it_happened"
            " CHECK (entered_on >= moved_on)"
        )
    )
    return True


def lock_history(connection):
    """Makes PostgreSQL refuse to change or delete rows in these two tables, whoever asks."""
    connection.execute(
        text(
            """
            CREATE OR REPLACE FUNCTION refuse_history_change() RETURNS trigger AS $$
            BEGIN
                -- The % puts in the name of the table, such as stock_movements
                RAISE EXCEPTION 'Rows in % can''t be changed or deleted. Add a new one to fix a mistake.', TG_TABLE_NAME;
            END;
            $$ LANGUAGE plpgsql
            """
        )
    )
    for table in LOCKED_TABLES:
        connection.execute(text(f"DROP TRIGGER IF EXISTS history_is_locked ON {table}"))
        connection.execute(
            text(
                f"""
                CREATE TRIGGER history_is_locked
                BEFORE UPDATE OR DELETE OR TRUNCATE ON {table}
                FOR EACH STATEMENT EXECUTE FUNCTION refuse_history_change()
                """
            )
        )
