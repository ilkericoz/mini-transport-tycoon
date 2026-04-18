"""Tests for infra.persistence."""

import sqlite3

from src.core.speed_type import SpeedType
from src.core.game_state import GameState
from src.core.map import Map
from src.core.tile import Tile
from src.infra.persistence import Persistence


def _make_map() -> Map:
    game_map = Map(width=2, height=2)
    game_map._tiles = [
        [Tile(0, 0, height=1.0), Tile(1, 0, height=2.0)],
        [Tile(0, 1, height=3.0), Tile(1, 1, height=4.0)],
    ]
    game_map.get_tile(1, 0).has_road = True
    return game_map


class TestPersistence:
    def test_save_and_load_round_trip(self, tmp_path):
        filepath = tmp_path / "savegame.sqlite"
        state = GameState(
            game_map=_make_map(),
            player_capital=4200,
            built_roads=[[1, 0]],
            demands=["passengers"],
            speed=SpeedType.FAST,
            elapsed_game_time=27.0,
            tick_count=6,
        )
        persistence = Persistence()

        persistence.save_state(state, str(filepath))
        loaded_state = persistence.load_state(str(filepath))
        loaded_tile = loaded_state.game_map.get_tile(1, 0)

        assert filepath.exists()
        assert loaded_state.player_capital == 4200
        assert loaded_state.speed == SpeedType.FAST
        assert loaded_state.elapsed_game_time == 27.0
        assert loaded_state.tick_count == 6
        assert loaded_state.built_roads == [[1, 0]]
        assert loaded_tile is not None
        assert loaded_tile.height == 2.0
        assert loaded_tile.has_road is True

    def test_save_creates_sqlite_tables(self, tmp_path):
        filepath = tmp_path / "savegame.sqlite"
        state = GameState(game_map=_make_map())

        Persistence().save_state(state, str(filepath))

        with sqlite3.connect(filepath) as connection:
            table_names = {
                row[0]
                for row in connection.execute(
                    """
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'
                    """
                )
            }
            saved_state = connection.execute(
                """
                SELECT player_capital, elapsed_game_time, tick_count, map_width, map_height
                FROM game_state
                WHERE id = 1
                """
            ).fetchone()
            tile_count = connection.execute(
                "SELECT COUNT(*) FROM tile WHERE game_state_id = 1"
            ).fetchone()[0]

        assert {"game_state", "tile"}.issubset(table_names)
        assert saved_state == (GameState.INITIAL_CAPITAL, 0.0, 0, 2, 2)
        assert tile_count == 4
