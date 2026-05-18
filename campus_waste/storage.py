from __future__ import annotations

import sqlite3
from pathlib import Path

from .models import CampusModel
from .simulation import SimulationResult


SCHEMA = """
CREATE TABLE IF NOT EXISTS bins (
    id TEXT PRIMARY KEY,
    node_id TEXT NOT NULL,
    building TEXT NOT NULL,
    floor INTEGER NOT NULL,
    stream TEXT NOT NULL,
    capacity_l REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS snapshots (
    run_id TEXT NOT NULL,
    hour INTEGER NOT NULL,
    bin_id TEXT NOT NULL,
    fill_ratio REAL NOT NULL,
    fill_l REAL NOT NULL,
    collected_l REAL NOT NULL,
    sensor_reported INTEGER NOT NULL DEFAULT 1,
    overflow_l REAL NOT NULL DEFAULT 0,
    uncollected_l REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS routes (
    run_id TEXT NOT NULL,
    route_index INTEGER NOT NULL,
    distance_m REAL NOT NULL,
    collected_liters REAL NOT NULL,
    travel_minutes REAL NOT NULL DEFAULT 0,
    service_minutes REAL NOT NULL DEFAULT 0,
    traffic_delay_minutes REAL NOT NULL DEFAULT 0,
    total_minutes REAL NOT NULL DEFAULT 0,
    path TEXT NOT NULL
);
"""


def initialize(path: str | Path) -> None:
    with sqlite3.connect(path) as connection:
        connection.executescript(SCHEMA)
        _ensure_column(connection, "snapshots", "sensor_reported", "INTEGER NOT NULL DEFAULT 1")
        _ensure_column(connection, "snapshots", "overflow_l", "REAL NOT NULL DEFAULT 0")
        _ensure_column(connection, "snapshots", "uncollected_l", "REAL NOT NULL DEFAULT 0")
        _ensure_column(connection, "routes", "travel_minutes", "REAL NOT NULL DEFAULT 0")
        _ensure_column(connection, "routes", "service_minutes", "REAL NOT NULL DEFAULT 0")
        _ensure_column(connection, "routes", "traffic_delay_minutes", "REAL NOT NULL DEFAULT 0")
        _ensure_column(connection, "routes", "total_minutes", "REAL NOT NULL DEFAULT 0")


def _ensure_column(connection: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    columns = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
    if column not in columns:
        connection.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def save_model(path: str | Path, model: CampusModel) -> None:
    initialize(path)
    with sqlite3.connect(path) as connection:
        connection.executemany(
            "INSERT OR REPLACE INTO bins VALUES (?, ?, ?, ?, ?, ?)",
            [(bin.id, bin.node_id, bin.building, bin.floor, bin.stream, bin.capacity_l) for bin in model.bins],
        )


def save_result(path: str | Path, result: SimulationResult) -> None:
    initialize(path)
    with sqlite3.connect(path) as connection:
        connection.executemany(
            """
            INSERT INTO snapshots
            (run_id, hour, bin_id, fill_ratio, fill_l, collected_l, sensor_reported, overflow_l, uncollected_l)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    snapshot.run_id,
                    snapshot.hour,
                    snapshot.bin_id,
                    snapshot.fill_ratio,
                    snapshot.fill_l,
                    snapshot.collected_l,
                    int(snapshot.sensor_reported),
                    snapshot.overflow_l,
                    snapshot.uncollected_l,
                )
                for snapshot in result.snapshots
            ],
        )
        connection.executemany(
            """
            INSERT INTO routes
            (run_id, route_index, distance_m, collected_liters, travel_minutes, service_minutes, traffic_delay_minutes, total_minutes, path)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    result.config.run_id,
                    index,
                    route.distance_m,
                    route.collected_liters,
                    route.travel_minutes,
                    route.service_minutes,
                    route.traffic_delay_minutes,
                    route.total_minutes,
                    "->".join(route.path),
                )
                for index, route in enumerate(result.routes)
            ],
        )
