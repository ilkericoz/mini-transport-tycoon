"""Tests for infra.persistence."""

import sqlite3

from src.core.action_stop_result import ActionStopResult
from src.core.speed_type import SpeedType
from src.core.game_state import GameState
from src.core.map import CityData, FacilityData, Map
from src.core.stop import Stop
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

    def test_round_trip_restores_cities_and_facilities(self, tmp_path):
        filepath = tmp_path / "savegame.sqlite"
        game_map = _make_map()
        city = CityData(x=0, y=0, rows=2, cols=2, name="Ankara", population=1200, demand=500)
        city._waiting_passengers = 3.5
        city._expanded_tiles = {(2, 1)}
        city._recent_traffic = 0.7
        city._expansion_progress = 0.4
        game_map._cities.append(city)
        game_map._facilities.append(
            FacilityData(
                x=1, y=1, rows=1, cols=1, name="Farm", facility_type="farm",
                demand=40, storage={"rice": 2.0},
            )
        )
        state = GameState(game_map=game_map)

        Persistence().save_state(state, str(filepath))
        loaded = Persistence().load_state(str(filepath))

        assert len(loaded.game_map.cities) == 1
        loaded_city = loaded.game_map.cities[0]
        assert loaded_city.name == "Ankara"
        assert loaded_city.population == 1200
        assert loaded_city.demand == 500
        assert loaded_city._waiting_passengers == 3.5
        assert (2, 1) in loaded_city._expanded_tiles

        assert len(loaded.game_map.facilities) == 1
        loaded_facility = loaded.game_map.facilities[0]
        assert loaded_facility.facility_type == "farm"
        assert loaded_facility.storage == {"rice": 2.0}

    def test_round_trip_restores_stops_inventory_and_targets(self, tmp_path):
        filepath = tmp_path / "savegame.sqlite"
        game_map = _make_map()
        game_map._cities.append(
            CityData(x=0, y=0, rows=1, cols=1, name="Ankara", population=1200)
        )
        state = GameState(game_map=game_map)

        result = state.place_stop(1, 0)
        assert result is ActionStopResult.SUCCESS

        tile = state.game_map.get_tile(1, 0)
        assert tile is not None
        stop = tile.occupant
        assert isinstance(stop, Stop)
        stop.add_cargo("rice", 3.5)
        stop.add_cargo("passenger", 1.0)

        Persistence().save_state(state, str(filepath))
        loaded = Persistence().load_state(str(filepath))
        loaded_tile = loaded.game_map.get_tile(1, 0)

        assert loaded_tile is not None
        loaded_stop = loaded_tile.occupant
        assert isinstance(loaded_stop, Stop)
        assert loaded.stops == [loaded_stop]
        assert loaded_stop.inventory == {"rice": 3.5, "passenger": 1.0}
        assert loaded_stop.get_neighbour_object() is loaded.game_map.cities[0]
