"""Migration 0013: sites.state and sites.city take over the State / City keys of details, and give them back."""
import json

from alembic import command
from conftest import alembic_cfg
from sqlalchemy import text

DETAILS = {"State": " Perak ", "City": "Ipoh", "Other": "x"}


def read(engine):
    with engine.connect() as conn:
        return conn.execute(text("SELECT details FROM sites WHERE name = 'MIG13'")).scalar_one()


def read_place(engine):
    with engine.connect() as conn:
        return tuple(conn.execute(text("SELECT state, city, details FROM sites WHERE name = 'MIG13'")).one())


def test_state_and_city_move_out_of_details_and_back(engine):
    cfg = alembic_cfg()
    command.downgrade(cfg, "0012")
    try:
        with engine.begin() as conn:
            conn.execute(text("INSERT INTO sites (name, kind, details) VALUES ('MIG13', 'site', CAST(:d AS jsonb))"),
                         {"d": json.dumps(DETAILS)})
            conn.execute(text("INSERT INTO sites (name, kind, details) VALUES ('MIG13B', 'site', "
                              "CAST('{\"STATE\": \"  \", \"city\": \"Klang\"}' AS jsonb))"))
        command.upgrade(cfg, "0013")
        assert read_place(engine) == ("Perak", "Ipoh", {"Other": "x"})
        with engine.connect() as conn:
            other = conn.execute(text("SELECT state, city, details FROM sites WHERE name = 'MIG13B'")).one()
        assert tuple(other) == (None, "Klang", {})  # a blank value is no state; keys are matched in any case
        command.downgrade(cfg, "0012")
        assert read(engine) == {"State": "Perak", "City": "Ipoh", "Other": "x"}
        command.upgrade(cfg, "0013")
        assert read_place(engine) == ("Perak", "Ipoh", {"Other": "x"})
    finally:
        command.upgrade(cfg, "head")
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM sites WHERE name LIKE 'MIG13%'"))
