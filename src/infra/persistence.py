"""Persistence - save and load game state with SQLite."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from src.core.game_state import GameState


class Persistence:
    """SQLite-backed persistence for ``GameState``."""

    def save_state(self, state: GameState, filepath: str) -> None:
        """Write the provided state to an SQLite database."""
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = state.to_dict()

        with sqlite3.connect(path) as connection:
            connection.execute("PRAGMA foreign_keys = ON")
            self._create_schema(connection)
            self._migrate_schema(connection)
            self._replace_game_state(connection, payload)
            self._replace_tiles(connection, payload["map"]["tiles"])
            connection.commit()

    def load_state(self, filepath: str) -> GameState:
        """Read a saved state from an SQLite database."""
        path = Path(filepath)
        with sqlite3.connect(path) as connection:
            connection.row_factory = sqlite3.Row
            self._create_schema(connection)
            self._migrate_schema(connection)
            state_row = connection.execute(
                """
                SELECT
                    player_capital,
                    owned_vehicles_json,
                    built_roads_json,
                    demands_json,
                    running,
                    speed,
                    is_over,
                    elapsed_game_time,
                    tick_count,
                    routes_json,
                    income_log_json,
                    expense_log_json,
                    total_income,
                    total_expenses,
                    map_width,
                    map_height,
                    cities_json,
                    facilities_json
                FROM game_state
                WHERE id = 1
                """
            ).fetchone()
            if state_row is None:
                raise ValueError(f"No saved game state found in {filepath}")

            tile_rows = connection.execute(
                """
                SELECT x, y, height, has_road, occupant_type, occupant_json
                FROM tile
                WHERE game_state_id = 1
                ORDER BY y, x
                """
            ).fetchall()

        payload = {
            "player_capital": int(state_row["player_capital"]),
            "owned_vehicles": json.loads(state_row["owned_vehicles_json"]),
            "built_roads": json.loads(state_row["built_roads_json"]),
            "demands": json.loads(state_row["demands_json"]),
            "running": bool(state_row["running"]),
            "speed": state_row["speed"],
            "is_over": bool(state_row["is_over"]),
            "elapsed_game_time": float(state_row["elapsed_game_time"]),
            "tick_count": int(state_row["tick_count"]),
            "routes": json.loads(state_row["routes_json"] or "[]"),
            "income_log": json.loads(state_row["income_log_json"] or "{}"),
            "expense_log": json.loads(state_row["expense_log_json"] or "{}"),
            "total_income": float(state_row["total_income"] or 0.0),
            "total_expenses": float(state_row["total_expenses"] or 0.0),
            "map": {
                "width": int(state_row["map_width"]),
                "height": int(state_row["map_height"]),
                "tiles": self._build_tile_payload(
                    width=int(state_row["map_width"]),
                    height=int(state_row["map_height"]),
                    tile_rows=tile_rows,
                ),
                "cities": json.loads(state_row["cities_json"] or "[]"),
                "facilities": json.loads(state_row["facilities_json"] or "[]"),
            },
        }
        return GameState.from_dict(payload)

    @staticmethod
    def _migrate_schema(connection: sqlite3.Connection) -> None:
        existing = {
            row[1]
            for row in connection.execute("PRAGMA table_info(game_state)")
        }
        if "cities_json" not in existing:
            connection.execute(
                "ALTER TABLE game_state ADD COLUMN cities_json TEXT NOT NULL DEFAULT '[]'"
            )
        if "facilities_json" not in existing:
            connection.execute(
                "ALTER TABLE game_state ADD COLUMN facilities_json TEXT NOT NULL DEFAULT '[]'"
            )
        if "routes_json" not in existing:
            connection.execute(
                "ALTER TABLE game_state ADD COLUMN routes_json TEXT NOT NULL DEFAULT '[]'"
            )
        if "income_log_json" not in existing:
            connection.execute(
                "ALTER TABLE game_state ADD COLUMN income_log_json TEXT NOT NULL DEFAULT '{}'"
            )
        if "expense_log_json" not in existing:
            connection.execute(
                "ALTER TABLE game_state ADD COLUMN expense_log_json TEXT NOT NULL DEFAULT '{}'"
            )
        if "total_income" not in existing:
            connection.execute(
                "ALTER TABLE game_state ADD COLUMN total_income REAL NOT NULL DEFAULT 0"
            )
        if "total_expenses" not in existing:
            connection.execute(
                "ALTER TABLE game_state ADD COLUMN total_expenses REAL NOT NULL DEFAULT 0"
            )

    @staticmethod
    def _create_schema(connection: sqlite3.Connection) -> None:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS game_state (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                player_capital INTEGER NOT NULL,
                owned_vehicles_json TEXT NOT NULL,
                built_roads_json TEXT NOT NULL,
                demands_json TEXT NOT NULL,
                running INTEGER NOT NULL,
                speed TEXT NOT NULL,
                is_over INTEGER NOT NULL,
                map_width INTEGER NOT NULL,
                map_height INTEGER NOT NULL,
                routes_json TEXT NOT NULL DEFAULT '[]',
                income_log_json TEXT NOT NULL DEFAULT '{}',
                expense_log_json TEXT NOT NULL DEFAULT '{}',
                total_income REAL NOT NULL DEFAULT 0,
                total_expenses REAL NOT NULL DEFAULT 0,
                cities_json TEXT NOT NULL DEFAULT '[]',
                facilities_json TEXT NOT NULL DEFAULT '[]'
            );

            CREATE TABLE IF NOT EXISTS tile (
                game_state_id INTEGER NOT NULL,
                x INTEGER NOT NULL,
                y INTEGER NOT NULL,
                height REAL NOT NULL,
                has_road INTEGER NOT NULL,
                occupant_type TEXT,
                occupant_json TEXT,
                PRIMARY KEY (game_state_id, x, y),
                FOREIGN KEY (game_state_id) REFERENCES game_state(id) ON DELETE CASCADE
            );
            """
        )
        Persistence._ensure_game_state_columns(connection)
        Persistence._ensure_tile_columns(connection)

    @staticmethod
    def _ensure_game_state_columns(connection: sqlite3.Connection) -> None:
        existing_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(game_state)")
        }
        required_columns = {
            "elapsed_game_time": "elapsed_game_time REAL NOT NULL DEFAULT 0",
            "tick_count": "tick_count INTEGER NOT NULL DEFAULT 0",
        }
        for column_name, column_sql in required_columns.items():
            if column_name not in existing_columns:
                connection.execute(f"ALTER TABLE game_state ADD COLUMN {column_sql}")

    @staticmethod
    def _ensure_tile_columns(connection: sqlite3.Connection) -> None:
        existing_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(tile)")
        }
        required_columns = {
            "occupant_json": "occupant_json TEXT",
        }
        for column_name, column_sql in required_columns.items():
            if column_name not in existing_columns:
                connection.execute(f"ALTER TABLE tile ADD COLUMN {column_sql}")

    @staticmethod
    def _replace_game_state(
        connection: sqlite3.Connection,
        payload: dict[str, object],
    ) -> None:
        map_payload = payload["map"]
        connection.execute("DELETE FROM tile WHERE game_state_id = 1")
        connection.execute("DELETE FROM game_state WHERE id = 1")
        connection.execute(
            """
            INSERT INTO game_state (
                id,
                player_capital,
                owned_vehicles_json,
                built_roads_json,
                demands_json,
                running,
                speed,
                is_over,
                elapsed_game_time,
                tick_count,
                map_width,
                map_height,
                routes_json,
                income_log_json,
                expense_log_json,
                total_income,
                total_expenses,
                cities_json,
                facilities_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                1,
                payload["player_capital"],
                json.dumps(payload["owned_vehicles"]),
                json.dumps(payload["built_roads"]),
                json.dumps(payload["demands"]),
                int(bool(payload["running"])),
                payload["speed"],
                int(bool(payload["is_over"])),
                payload["elapsed_game_time"],
                payload["tick_count"],
                map_payload["width"],
                map_payload["height"],
                json.dumps(payload.get("routes", [])),
                json.dumps(payload.get("income_log", {})),
                json.dumps(payload.get("expense_log", {})),
                payload.get("total_income", 0.0),
                payload.get("total_expenses", 0.0),
                json.dumps(map_payload.get("cities", [])),
                json.dumps(map_payload.get("facilities", [])),
            ),
        )

    @staticmethod
    def _replace_tiles(
        connection: sqlite3.Connection,
        tile_rows: list[list[dict[str, object]]],
    ) -> None:
        serialized_tiles = []
        for row in tile_rows:
            for tile in row:
                occupant = tile["occupant"]
                serialized_tiles.append(
                    (
                        1,
                        tile["x"],
                        tile["y"],
                        tile["height"],
                        int(bool(tile["has_road"])),
                        None if occupant is None else occupant["type"],
                        None if occupant is None else json.dumps(occupant),
                    )
                )

        connection.executemany(
            """
            INSERT INTO tile (
                game_state_id,
                x,
                y,
                height,
                has_road,
                occupant_type,
                occupant_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            serialized_tiles,
        )

    @staticmethod
    def _build_tile_payload(
        *,
        width: int,
        height: int,
        tile_rows: list[sqlite3.Row],
    ) -> list[list[dict[str, object]]]:
        tiles_by_position = {(int(row["x"]), int(row["y"])): row for row in tile_rows}
        payload_rows: list[list[dict[str, object]]] = []

        for y in range(height):
            row_payload: list[dict[str, object]] = []
            for x in range(width):
                row = tiles_by_position.get((x, y))
                if row is None:
                    raise ValueError(
                        f"Incomplete save data: missing tile at ({x}, {y})"
                    )
                occupant_type = row["occupant_type"]
                occupant_json = row["occupant_json"]
                occupant_payload = None
                if occupant_json is not None:
                    occupant_payload = json.loads(occupant_json)
                elif occupant_type is not None:
                    occupant_payload = {"type": occupant_type, "x": x, "y": y}
                row_payload.append(
                    {
                        "x": x,
                        "y": y,
                        "height": float(row["height"]),
                        "has_road": bool(row["has_road"]),
                        "occupant": occupant_payload,
                    }
                )
            payload_rows.append(row_payload)

        return payload_rows
