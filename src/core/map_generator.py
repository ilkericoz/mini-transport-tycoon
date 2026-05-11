"""MapGenerator — procedural terrain generation using Perlin noise."""

from __future__ import annotations

import math
import random
from typing import TYPE_CHECKING

from src.core.tile import Plain, Tile

if TYPE_CHECKING:
    from src.core.map import Map


# ══════════════════════════════════════════════════════════════════
# Perlin Noise (2D)
# ══════════════════════════════════════════════════════════════════


class _PerlinNoise:
    """Simple 2D Perlin noise generator."""

    def __init__(self, seed: int = 0) -> None:
        """Initialise the permutation table from seed for deterministic noise output."""
        self._seed = seed
        # Build a permutation table
        rng = random.Random(seed)
        self._perm = list(range(256))
        rng.shuffle(self._perm)
        self._perm *= 2  # duplicate for overflow handling

    def noise(self, x: float, y: float) -> float:
        """Return noise value in [-1, 1] for coordinates (x, y)."""
        # Grid cell coordinates
        xi = int(math.floor(x)) & 255
        yi = int(math.floor(y)) & 255

        # Relative position within the cell
        xf = x - math.floor(x)
        yf = y - math.floor(y)

        # Fade curves
        u = self._fade(xf)
        v = self._fade(yf)

        # Hash corners
        aa = self._perm[self._perm[xi] + yi]
        ab = self._perm[self._perm[xi] + yi + 1]
        ba = self._perm[self._perm[xi + 1] + yi]
        bb = self._perm[self._perm[xi + 1] + yi + 1]

        # Gradient + interpolation
        x1 = self._lerp(self._grad(aa, xf, yf), self._grad(ba, xf - 1, yf), u)
        x2 = self._lerp(
            self._grad(ab, xf, yf - 1), self._grad(bb, xf - 1, yf - 1), u
        )
        return self._lerp(x1, x2, v)

    @staticmethod
    def _fade(t: float) -> float:
        return t * t * t * (t * (t * 6 - 15) + 10)

    @staticmethod
    def _lerp(a: float, b: float, t: float) -> float:
        return a + t * (b - a)

    @staticmethod
    def _grad(hash_val: int, x: float, y: float) -> float:
        h = hash_val & 3
        if h == 0:
            return x + y
        elif h == 1:
            return -x + y
        elif h == 2:
            return x - y
        else:
            return -x - y


# ══════════════════════════════════════════════════════════════════
# MapGenerator
# ══════════════════════════════════════════════════════════════════


class MapGenerator:
    """Generates terrain height maps and places world objects."""

    # How many octaves of Perlin noise to layer for natural-looking terrain
    OCTAVES = 4
    PERSISTENCE = 0.5   # amplitude decay per octave
    LACUNARITY = 2.0    # frequency growth per octave
    SCALE = 24.0        # base sampling scale (higher = smoother)

    CITY_SEED_OFFSET = 1
    FACILITY_SEED_OFFSET = 2

    # Height levels (normalized 0–1 → integer levels)
    MAX_HEIGHT_LEVEL = 5

    def __init__(
        self,
        seed: int | None = None,
        width: int = 64,
        height: int = 64,
    ) -> None:
        """Set up the noise generator and placed-rect tracker for the given grid size and seed."""
        self._seed = seed if seed is not None else random.randint(0, 2**31)
        self._width = width
        self._height = height
        self._placed_rects: list[tuple[int, int, int, int]] = []
        self._noise = _PerlinNoise(self._seed)

    @property
    def seed(self) -> int:
        """The random seed used for this map generation."""
        return self._seed

    # ── Public ──────────────────────────────────────────────────

    def generate_terrain(self) -> list[list[Tile]]:
        """
        Create a 2D grid of Tiles with Perlin-noise-based height values.

        Returns:
            tiles[y][x] — list of rows, each row a list of Tiles.
        """
        # Step 1: generate raw noise values
        raw = self._generate_noise_map()

        # Step 2: normalize to [0, 1]
        min_val = min(min(row) for row in raw)
        max_val = max(max(row) for row in raw)
        span = max_val - min_val if max_val != min_val else 1.0

        # Step 3: build tiles with quantized height levels
        tiles: list[list[Tile]] = []
        for y in range(self._height):
            row: list[Tile] = []
            for x in range(self._width):
                normalized = (raw[y][x] - min_val) / span
                # Quantize to integer levels (0 to MAX_HEIGHT_LEVEL)
                height_level = int(normalized * self.MAX_HEIGHT_LEVEL)
                height_level = min(height_level, self.MAX_HEIGHT_LEVEL)

                tile = Tile(x, y, height=float(height_level))
                tile.set_content(Plain(x, y))
                row.append(tile)
            tiles.append(row)

        return tiles

    # Placement constants
    NUM_CITIES = 3
    CITY_SIZE = 3           # 3×3 minimum
    NUM_FACILITIES = 3
    FACILITY_SIZE = 2       # 2×2 minimum
    EDGE_MARGIN = 2         # keep away from map edges
    MIN_DISTANCE = 6        # minimum distance between placed objects
    BUILDABLE_MAX_HEIGHT = 3  # only place on height levels 0–3

    _CITY_NAMES = ["Riverside", "Hilltown", "Lakeside", "Millfield", "Greendale",
                   "Oldport", "Newbridge", "Stonewall", "Foxhill", "Ashford"]
    _FACILITY_TYPES = ["farm", "mine", "steel_mill"]

    def place_cities(self, game_map: Map) -> None:
        """Place cities on the map — at least NUM_CITIES, each CITY_SIZE×CITY_SIZE."""
        from src.core.map import CityData

        rng = random.Random(self._seed + self.CITY_SEED_OFFSET)
        placed: list[tuple[int, int, int, int]] = []  # (x, y, w, h) of all placed objects
        names = list(self._CITY_NAMES)
        rng.shuffle(names)

        for i in range(self.NUM_CITIES):
            pos = self._find_placement(
                game_map, rng, self.CITY_SIZE, self.CITY_SIZE, placed
            )
            if pos is None:
                continue
            x, y = pos
            city = CityData(
                x=x, y=y,
                rows=self.CITY_SIZE, cols=self.CITY_SIZE,
                name=names[i % len(names)],
                population=rng.randint(20, 50),
            )
            game_map.cities.append(city)
            placed.append((x, y, self.CITY_SIZE, self.CITY_SIZE))
            self._mark_tiles_occupied(game_map, x, y, self.CITY_SIZE, self.CITY_SIZE)

        # Store placed rects for facility placement to use
        self._placed_rects = placed

    def place_facilities(self, game_map: Map) -> None:
        """Place facilities on the map — at least NUM_FACILITIES, each FACILITY_SIZE×FACILITY_SIZE."""
        from src.core.map import FacilityData

        rng = random.Random(self._seed + self.CITY_SEED_OFFSET)
        placed = self._placed_rects

        for i in range(self.NUM_FACILITIES):
            ftype = self._FACILITY_TYPES[i % len(self._FACILITY_TYPES)]
            pos = self._find_placement(
                game_map, rng, self.FACILITY_SIZE, self.FACILITY_SIZE, placed
            )
            if pos is None:
                continue
            x, y = pos
            facility = FacilityData(
                x=x, y=y,
                rows=self.FACILITY_SIZE, cols=self.FACILITY_SIZE,
                name=ftype,
                facility_type=ftype,
            )
            game_map.facilities.append(facility)
            placed.append((x, y, self.FACILITY_SIZE, self.FACILITY_SIZE))
            self._mark_tiles_occupied(game_map, x, y, self.FACILITY_SIZE, self.FACILITY_SIZE)

    def _find_placement(
        self,
        game_map: Map,
        rng: random.Random,
        w: int,
        h: int,
        placed: list[tuple[int, int, int, int]],
        max_attempts: int = 200,
    ) -> tuple[int, int] | None:
        """Find a valid position for a w×h object on the map."""
        margin = self.EDGE_MARGIN
        x_max = game_map.width - w - margin
        y_max = game_map.height - h - margin
        if x_max < margin or y_max < margin:
            return None  # map too small
        for _ in range(max_attempts):
            x = rng.randint(margin, x_max)
            y = rng.randint(margin, y_max)

            if not self._area_is_buildable(game_map, x, y, w, h):
                continue
            if self._too_close_to_existing(x, y, w, h, placed):
                continue
            return (x, y)
        return None

    def _area_is_buildable(self, game_map: Map, x: int, y: int, w: int, h: int) -> bool:
        """Check that all tiles in the area are flat enough and empty."""
        heights = []
        for dy in range(h):
            for dx in range(w):
                tile = game_map.get_tile(x + dx, y + dy)
                if tile is None:
                    return False
                if tile.height > self.BUILDABLE_MAX_HEIGHT:
                    return False
                if tile.has_road:
                    return False
                if tile.occupant is not None and not isinstance(tile.occupant, Plain):
                    return False
                heights.append(tile.height)
        # Require relatively flat terrain (max height difference ≤ 1)
        if max(heights) - min(heights) > 1:
            return False
        return True

    def _too_close_to_existing(
        self, x: int, y: int, w: int, h: int,
        placed: list[tuple[int, int, int, int]],
    ) -> bool:
        """Check if the proposed rect is too close to any already-placed rect."""
        for px, py, pw, ph in placed:
            # Check if bounding boxes (expanded by MIN_DISTANCE) overlap
            if (x + w + self.MIN_DISTANCE > px and
                px + pw + self.MIN_DISTANCE > x and
                y + h + self.MIN_DISTANCE > py and
                py + ph + self.MIN_DISTANCE > y):
                return True
        return False

    @staticmethod
    def _mark_tiles_occupied(game_map: Map, x: int, y: int, w: int, h: int) -> None:
        """Mark tiles as occupied so nothing else is placed on them."""
        for dy in range(h):
            for dx in range(w):
                tile = game_map.get_tile(x + dx, y + dy)
                if tile is not None:
                    # Clear the Plain occupant — tile is now part of a city/facility
                    tile.clear()

    # ── Private ─────────────────────────────────────────────────

    def _generate_noise_map(self) -> list[list[float]]:
        """Generate raw multi-octave Perlin noise values."""
        raw: list[list[float]] = []
        for y in range(self._height):
            row: list[float] = []
            for x in range(self._width):
                amplitude = 1.0
                frequency = 1.0
                value = 0.0

                for _ in range(self.OCTAVES):
                    sx = x / self.SCALE * frequency
                    sy = y / self.SCALE * frequency
                    value += self._noise.noise(sx, sy) * amplitude
                    amplitude *= self.PERSISTENCE
                    frequency *= self.LACUNARITY

                row.append(value)
            raw.append(row)
        return raw
