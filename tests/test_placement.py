"""Tests for city and facility placement on the map."""

from src.core.map import Map, CityData, FacilityData
from src.core.map_generator import MapGenerator
from src.core.tile import Plain


class TestCityPlacement:
    def test_places_at_least_3_cities(self):
        m = Map(width=64, height=64)
        m.generate(seed=42)
        assert len(m.cities) >= 3

    def test_cities_are_3x3(self):
        m = Map(width=64, height=64)
        m.generate(seed=42)
        for city in m.cities:
            assert city.rows >= 3
            assert city.cols >= 3

    def test_cities_seeded_with_nonzero_population(self):
        m = Map(width=64, height=64)
        m.generate(seed=42)
        for city in m.cities:
            assert 20 <= city.population <= 50

    def test_cities_not_on_edge(self):
        m = Map(width=64, height=64)
        m.generate(seed=42)
        margin = MapGenerator.EDGE_MARGIN
        for city in m.cities:
            assert city.x >= margin
            assert city.y >= margin
            assert city.x + city.cols <= m.width - margin
            assert city.y + city.rows <= m.height - margin

    def test_cities_dont_overlap(self):
        m = Map(width=64, height=64)
        m.generate(seed=42)
        rects = [(c.x, c.y, c.cols, c.rows) for c in m.cities]
        for i, (x1, y1, w1, h1) in enumerate(rects):
            for j, (x2, y2, w2, h2) in enumerate(rects):
                if i >= j:
                    continue
                # No overlap
                assert (x1 + w1 <= x2 or x2 + w2 <= x1 or
                        y1 + h1 <= y2 or y2 + h2 <= y1)

    def test_city_tiles_cleared(self):
        m = Map(width=64, height=64)
        m.generate(seed=42)
        for city in m.cities:
            for dy in range(city.rows):
                for dx in range(city.cols):
                    tile = m.get_tile(city.x + dx, city.y + dy)
                    assert tile.occupant is None


class TestFacilityPlacement:
    def test_places_at_least_3_facilities(self):
        m = Map(width=64, height=64)
        m.generate(seed=42)
        assert len(m.facilities) >= 3

    def test_facilities_are_2x2(self):
        m = Map(width=64, height=64)
        m.generate(seed=42)
        for fac in m.facilities:
            assert fac.rows >= 2
            assert fac.cols >= 2

    def test_facilities_dont_overlap_cities(self):
        m = Map(width=64, height=64)
        m.generate(seed=42)
        city_rects = [(c.x, c.y, c.cols, c.rows) for c in m.cities]
        fac_rects = [(f.x, f.y, f.cols, f.rows) for f in m.facilities]
        for fx, fy, fw, fh in fac_rects:
            for cx, cy, cw, ch in city_rects:
                assert (fx + fw <= cx or cx + cw <= fx or
                        fy + fh <= cy or cy + ch <= fy)

    def test_facility_types_assigned(self):
        m = Map(width=64, height=64)
        m.generate(seed=42)
        valid_types = {"farm", "mine", "steel_mill"}
        for fac in m.facilities:
            assert fac.facility_type in valid_types


class TestSmallMap:
    def test_small_map_no_crash(self):
        m = Map(width=4, height=4)
        m.generate(seed=42)
        # Too small for placement — should just have no cities/facilities
        assert len(m.cities) == 0
        assert len(m.facilities) == 0
