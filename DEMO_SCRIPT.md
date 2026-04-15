# Milestone 2 — Live Demo Script

## Before the Demo
- Make sure `development` is merged into `master`
- Run `python -m pytest tests/` to confirm all 79 tests pass
- Run the game: `python -m src.main`

---

## Demo Flow (~10 minutes)

### 1. Mustafa (Ilker) — Map, Cities, Roads, Game Controller (~4 min)

**What you built:** CI/CD, map generation, city/facility placement and rendering, road drag-to-build, L-shaped routing, window resize fix, game controller (pause/game-over/save-load/terraform/demolish wiring)

**Demo steps:**
1. **Launch the game** — show the Main Menu (New Game / Load Game / Exit)
2. **Click New Game** — map generates procedurally
3. **Point out the map** — show cities (3x3 with names), facilities (2x2 with type labels), terrain height colors
4. **Pan around** with WASD — show camera movement, frustum culling (smooth performance)
5. **Switch to ROAD_BUILD mode** — drag to build roads, show L-shaped path routing
6. **Show cost deduction** in HUD (capital decreases)
7. **Switch to TERRAFORM mode** — left-click to raise, right-click to lower terrain, show cost
8. **Switch to DEMOLISH mode** — remove some roads
9. **Press ESC** — show Pause Menu (Resume / Save Game / Quit to Menu)
10. **Save the game** — show feedback label
11. **Quit to Menu** — back to main menu
12. **Click Load Game** — previous state restored

---

### 2. Taiga — Model Layer, Terrain Visualization, Minimap, Economy (~3 min)

**What you built:** GameState, Persistence, economy/bankruptcy, road placement validation, vehicle travel skeleton, terrain height visualization (contour lines + overlays), minimap, road auto-tiling, import fixes

**Demo steps:**
1. **Start a new game**
2. **Point out terrain visualization** — contour lines between different height tiles, color coding (green plains to gray mountains)
3. **Switch to ROAD_BUILD mode** — show the green/red overlay (buildable vs non-buildable tiles)
4. **Switch to TERRAFORM mode** — show the overlay system:
   - Green top = can raise
   - Blue bottom = can lower
   - Split = can do both
   - Red X = blocked (occupied or at height limit)
5. **Show minimap** (top-right) — terrain colors, cities (red), facilities (yellow), roads
6. **Click on minimap** — camera jumps to that location
7. **Show road auto-tiling** — build a few roads, show how sprites orient based on neighbors (straight, corner, T-junction, crossroad)
8. **Show economy** — build many roads to drain capital, show low-funds warning (red HUD), go bankrupt to trigger Game Over screen

---

### 3. Marharyta — UI Layer, Toolbar, Speed Controls, HUD (~3 min)

**What you built:** Main menu screen, game mode toolbar, speed controls, HUD (capital + low funds warning), road construction UI (hover highlights, feedback labels), road sprites, type hints

**Demo steps:**
1. **Show the toolbar** (bottom center) — click through modes: NORMAL, ROAD_BUILD, TERRAFORM, DEMOLISH, SELECT
2. **Show speed controls** (bottom left) — Pause, 1x, 2x, 4x
   - Pause the game — simulation stops
   - Set to 4x — point out speed indicator
3. **Show the HUD** (top-left):
   - Camera coordinates
   - Hovered tile info (coordinates, height, buildability check/cross)
   - Map dimensions
   - Capital display with formatting
4. **Show road build feedback**:
   - Hover over tiles — yellow highlight for valid, red for invalid
   - Build roads — "Built X road(s)" feedback label
   - Try building on occupied tile — error feedback
5. **Show window resize** — resize the window, everything repositions correctly

---

## Key Numbers to Mention
- **46% use cases** implemented (target was 30%)
- **79 tests** passing
- **40+ issues** closed across 3 team members
- **CI/CD pipeline** running tests and lint on every push
- **Sub-tasks included:** Terrain+Terraforming (1.0), Minimap (0.5), Persistence (0.5), Map Generation (0.5)

## If Asked About Milestone 3
- Stops, routes, vehicles, goods transport, and city growth are planned
- 18 issues already created in GitLab for Milestone 3
- Target: 90% use cases by Week 10
