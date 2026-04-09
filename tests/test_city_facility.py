"""Tests for City and Facility classes."""

from unittest.mock import patch, MagicMock
import pytest

from src.core.FacilityType import FacilityType
from src.core.entities import Rice, IronOre, Steel, Passenger


def _make_mock_surface():
    surf = MagicMock()
    surf.get_size.return_value = (256, 256)
    surf.convert_alpha.return_value = surf
    sub = MagicMock()
    sub.get_height.return_value = 32
    sub.get_width.return_value = 32
    surf.subsurface.return_value = sub
    return surf


@patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
class TestCity:
    def _make_city(self, **kwargs):
        from src.core.City import City
        defaults = dict(
            x=0, y=0, frame_height=32, frame_width=32,
            name="city", rows_occupied=3, columns_occupied=3,
            demand=100, population=50,
        )
        defaults.update(kwargs)
        return City(**defaults)

    def test_create_city(self, _m):
        city = self._make_city()
        assert city._population == 50
        assert city._demand == 100

    def test_city_min_size(self, _m):
        from src.core.City import City
        with pytest.raises(ValueError):
            City(0, 0, 32, 32, "tiny", rows_occupied=2, columns_occupied=2, demand=10)

    def test_internal_roads(self, _m):
        city = self._make_city(rows_occupied=3, columns_occupied=3)
        assert city.is_road(1, 1)  # center
        assert city.is_road(0, 1)  # middle row

    def test_update_grows_population(self, _m):
        city = self._make_city(population=50)
        city.update(supply_factor=1.0)
        assert city._population > 50

    def test_update_capped_at_demand(self, _m):
        city = self._make_city(population=99, demand=100)
        for _ in range(200):
            city.update(supply_factor=1.0)
        assert city._population <= 100

    def test_receive_rice(self, _m):
        city = self._make_city(population=50)
        rice = Rice(10.0)
        city.receive_cargo(rice)
        assert city._population == 52.0  # 50 + 10 * 0.2

    def test_receive_passenger(self, _m):
        city = self._make_city(population=50)
        p = Passenger(20.0)
        city.receive_cargo(p)
        assert city._population == 51.0  # 50 + 20 * 0.05

    @patch("src.core.City.pygame.transform.scale", return_value=MagicMock())
    def test_draw(self, _mock_scale, _m):
        city = self._make_city()
        mock_screen = MagicMock()
        city.draw(mock_screen, 32)
        assert mock_screen.blit.called


@patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
class TestFacility:
    def _make_facility(self, ftype=FacilityType.FARM, **kwargs):
        from src.core.Facility import Facility
        defaults = dict(
            x=0, y=0, frame_height=32, frame_width=32,
            name="factory", rows_occupied=2, columns_occupied=2,
            demand=50, facility_type=ftype,
        )
        defaults.update(kwargs)
        return Facility(**defaults)

    def test_create_farm(self, _m):
        f = self._make_facility(FacilityType.FARM)
        assert f._facility_type == FacilityType.FARM

    def test_create_mine(self, _m):
        f = self._make_facility(FacilityType.MINE)
        assert f._facility_type == FacilityType.MINE

    def test_create_steel_mill(self, _m):
        f = self._make_facility(FacilityType.STEEL_MILL)
        assert f._facility_type == FacilityType.STEEL_MILL

    def test_min_size(self, _m):
        from src.core.Facility import Facility
        with pytest.raises(ValueError):
            Facility(0, 0, 32, 32, "tiny", rows_occupied=1, columns_occupied=1,
                     demand=10, facility_type=FacilityType.FARM)

    def test_update_produces(self, _m):
        f = self._make_facility(FacilityType.FARM)
        f.update()
        assert f._storage.get(Rice, 0) == 1

    def test_take_material(self, _m):
        f = self._make_facility(FacilityType.FARM)
        f._storage[Rice] = 10
        taken = f.take_material(Rice, 3)
        assert taken == 3
        assert f._storage[Rice] == 7

    def test_take_more_than_available(self, _m):
        f = self._make_facility(FacilityType.FARM)
        f._storage[Rice] = 2
        taken = f.take_material(Rice, 5)
        assert taken == 2
        assert f._storage[Rice] == 0

    def test_add_entity(self, _m):
        f = self._make_facility(FacilityType.STEEL_MILL)
        ore = IronOre(5.0)
        f.add(ore)
        assert f._storage[IronOre] == 5.0

    def test_take_entity(self, _m):
        f = self._make_facility(FacilityType.STEEL_MILL)
        f._storage[IronOre] = 10
        taken = f.take(IronOre, 4)
        assert taken == 4
        assert f._storage[IronOre] == 6

    @patch("src.core.Facility.pygame.transform.scale", return_value=MagicMock())
    def test_draw(self, _mock_scale, _m):
        f = self._make_facility()
        mock_screen = MagicMock()
        f.draw(mock_screen, 32)
        mock_screen.blit.assert_called_once()

    def test_invalid_facility_type(self, _m):
        from src.core.Facility import Facility
        with pytest.raises(ValueError):
            Facility(0, 0, 32, 32, "factory", 2, 2, 50,
                     facility_type=FacilityType.FACTORY)
