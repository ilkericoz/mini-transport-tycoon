# Milestone 2 — Presentation Cheat Sheets

---

## Mustafa (Ilker) — ~4 min
**Topics:** Map generation, cities/facilities, road building, game controller

### Talking points:
1. **Main Menu** — "We have a main menu with New Game, Load Game, and Exit"
2. **Click New Game** — "Map is procedurally generated using Perlin Noise — 64x64 tiles, 6 height levels"
3. **Cities & Facilities** — "3 cities (3x3 tiles with names) and 3 facilities (2x2, types: farm/mine/steel mill) are placed automatically with spacing rules"
4. **Pan around** — "Camera movement with WASD, frustum culling so only visible tiles render"
5. **Road building** — "Switch to ROAD_BUILD, drag to place roads in L-shaped paths, costs $100 each, capital updates in HUD"
6. **Terraform** — "TERRAFORM mode: left click raises, right click lowers terrain. Costs $100, validates height constraints (max diff 2 with neighbors)"
7. **Demolish** — "DEMOLISH mode: click roads to remove them. Road sprites keep their orientation correctly"
8. **Pause menu** — "ESC opens pause with Resume, Save Game, Quit to Menu. Game state freezes behind a dark overlay"
9. **Save/Load** — "Save persists everything to JSON via SQLite. Load Game from main menu restores the full state"
10. **Game Over** — "If capital hits zero, bankruptcy screen appears with option to return to menu"

### If asked:
- CI/CD: "We have a GitLab pipeline running pytest and ruff lint on every push"
- Architecture: "State machine pattern — Game holds current State, states handle events/update/render"
- Tests: "79 tests covering game state, map, terrain, persistence, tile, placement, and renderer"

---

## Taiga — ~3 min
**Topics:** Core model, terrain visualization, minimap, economy

### Talking points:
1. **Terrain colors** — "6 height levels from dark green lowlands to light gray peaks"
2. **Contour lines** — "Darker/thicker borders between tiles with height differences — makes elevation readable at a glance"
3. **Road build overlay** — "In ROAD_BUILD mode, green tiles = buildable, red = blocked. Based on terrain height constraints"
4. **Terraform overlay** — "In TERRAFORM mode: green = can raise, blue = can lower, split = both, red X = blocked"
5. **Minimap** — "Top-right corner shows full map overview. Cities in red, facilities in yellow, roads as dark lines. White rectangle shows current viewport"
6. **Click minimap** — "Click anywhere on the minimap to jump the camera there"
7. **Road auto-tiling** — "Road sprites automatically orient based on neighboring roads — 16 possible configurations (straight, corner, T-junction, crossroad)"
8. **Economy** — "Player starts with $100,000. Building and terraforming cost money. If capital drops below zero, game over"
9. **Bankruptcy demo** — "Build a lot of roads to drain capital — HUD turns red as warning, then game over screen"

### If asked:
- GameState: "Central class tracking capital, vehicles, roads, speed. tick() advances simulation each frame"
- Persistence: "SQLite backend with JSON serialization for complex objects. Saves map, tiles, roads, capital, speed"
- Road validation: "Roads need height diff <= 1 with adjacent tiles. Terrain validates before placement"

---

## Marharyta — ~3 min
**Topics:** UI layer, toolbar, speed controls, HUD, feedback

### Talking points:
1. **Toolbar** — "Bottom center: 5 mode buttons — Normal, Road Build, Terraform, Demolish, Select. Active mode is highlighted"
2. **Speed controls** — "Bottom left: Pause, 1x, 2x, 4x. Pause freezes simulation, speed multiplier affects tick rate"
3. **Demo speeds** — "Show pause (nothing moves), then switch to 4x"
4. **HUD** — "Top-left overlay shows: camera position, hovered tile info (coordinates, height, buildable check/cross), map size, capital"
5. **Capital display** — "Formatted with commas. Background turns red when capital is low or zero"
6. **Road build feedback** — "Hover: yellow highlight on valid tiles, red on invalid. After building: 'Built X road(s)' label"
7. **Error feedback** — "Trying to build on occupied tile shows error. Insufficient funds shows warning"
8. **Window resize** — "Game window is resizable — all UI elements (toolbar, speed controls, HUD, minimap) reposition correctly"
9. **Theme** — "UI styled with pygame-gui theme file for consistent button appearance"

### If asked:
- Main menu: "3 buttons with pygame-gui, background image scales to window size, title rendered with custom font"
- Road sprites: "Loaded from spritesheet, 48x48 frames, scaled to 32x32 tile size, rotated based on adjacency mask"

---

## General Q&A answers

**"How many use cases are done?"**
> 46% — well above the 30% target

**"How many tests?"**
> 79 tests, all passing

**"What about Milestone 3?"**
> 18 issues already created — stops, routes, vehicles, goods transport, city growth. Target: 90% use cases

**"How did you split the work?"**
> By layer: Taiga on core model + terrain, Marharyta on UI + controls, Mustafa on map generation + integration

**"What subtasks are done?"**
> Terrain + Terraforming (1.0), Minimap (0.5), Persistence (0.5), Map Generation (0.5) = 2.5 out of 3.5 subtask complexity
