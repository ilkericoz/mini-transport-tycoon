# Architecture Notes — Mustafa's Part

## 1. Overall Architecture: The State Pattern

The game uses the **State pattern** to manage different screens. The `Game` class in `main.py` is the top-level controller. It owns a single `_state` variable that can be any subclass of `State` — MainMenuState, PlayState, PauseState, or GameOverState.

Every frame, the main loop does three things: passes events to the current state, calls update, and calls render. The state decides what to do with those. This means menu logic, gameplay logic, and pause logic never mix — each state is self-contained.

When something needs to change screen (like pressing ESC during gameplay), the state just calls `game.change_state(PauseState(...))` and the next frame starts using the new state.

### State transitions:
- **MainMenuState** — the starting state. "New Game" creates a PlayState. "Load Game" loads from disk and creates a PlayState. "Exit" quits.
- **PlayState** — the actual game. ESC pauses the game and switches to PauseState. If the player goes bankrupt, switches to GameOverState.
- **PauseState** — holds a reference to the PlayState it came from. "Resume" goes back to that PlayState. "Save Game" writes to disk. "Quit to Menu" calls `game.reset()` which rebuilds everything fresh and goes to MainMenuState.
- **GameOverState** — shows "Game Over" / "You went bankrupt!" with a button that calls `game.reset()`.

### Why this works well:
Each state handles its own input and rendering independently. Adding a new screen (like a settings menu) just means adding a new State subclass — nothing else changes. The Game class stays simple.

## 2. Shared Object Model

Game creates all the core objects once: Map, GameState, Terrain, and GameWindow. These are passed by reference, not copied. So when PlayState calls `game_state.place_road(x, y)`, it sets `tile.has_road = True` on the actual tile object. The MapRenderer, which reads from the same Map, sees the change immediately on the next frame.

This is important because it means there is one source of truth. GameState holds the simulation state (capital, roads, vehicles, speed), Map holds the tile grid, Terrain holds the height validation rules, and GameWindow handles all rendering. They all point to the same objects.

When the player saves and loads, `game.load_game()` rebuilds all of these from the saved data — new Map, new GameState, new Terrain, new GameWindow — and points the current state at the new objects.

## 3. Map Generation: Perlin Noise

Map generation happens in `MapGenerator` when you click "New Game". The algorithm has three phases:

### Phase 1: Terrain height generation
We use **Perlin noise** to generate natural-looking terrain. Perlin noise is a gradient noise algorithm — instead of pure random values, it generates smooth, continuous values that look like natural terrain.

The way it works: imagine a grid where each grid point has a random gradient vector. For any point on the map, we find the four surrounding grid points, compute how much each gradient "pushes" toward that point, and smoothly interpolate between them using a fade curve (`6t^5 - 15t^4 + 10t^3`). This gives us a smooth value between -1 and 1.

To make the terrain more interesting, we layer **4 octaves** of noise on top of each other. The first octave gives the broad shape (large hills and valleys), and each subsequent octave adds finer detail at higher frequency but lower amplitude. The parameters are:
- **Scale = 24** — how zoomed in the noise is (higher = smoother terrain)
- **Persistence = 0.5** — each octave's amplitude is halved
- **Lacunarity = 2.0** — each octave's frequency is doubled

After generating raw noise values for every tile, we normalize them to 0-1 and quantize into 6 integer height levels (0-5). This gives us the height-colored map you see in-game.

### Phase 2: City placement
We place 3 cities, each 3x3 tiles. The algorithm tries random positions (up to 200 attempts per city) and checks three constraints:
- **Buildable area**: all tiles in the 3x3 area must have height <= 3 (no cities on mountains), no existing roads or buildings, and height difference within the area <= 1 (relatively flat)
- **Edge margin**: cities stay at least 2 tiles from map edges
- **Minimum distance**: cities must be at least 6 tiles apart from each other (bounding box check with padding)

Cities get names from a shuffled pool (Riverside, Hilltown, etc.) and the tiles they occupy are cleared of their Plain occupant to mark them as taken.

### Phase 3: Facility placement
Same algorithm as cities, but 2x2 tiles instead of 3x3. We place 3 facilities, one of each type: farm, mine, steel mill. They also respect the distance constraint — they won't overlap with cities or each other.

The seed is deterministic: same seed produces the same map every time. Cities use `seed + 1` and facilities use `seed + 2` for their random generators, so they are reproducible but independent.

## 4. Game Controller Wiring (Issue #20)

This is what ties everything together. Before this work, the subsystems existed but were disconnected. Here is what I wired:

### Terraform mode
PlayState listens for clicks when the toolbar is in TERRAFORM mode. Left click calls `game_state.terraform_raise(x, y)`, right click calls `terraform_lower(x, y)`. These methods in GameState first try to spend money, then call `terrain.terraform_raise/lower()` which validates the height constraints. If the terrain method fails (e.g. height difference would exceed 2 with a neighbor), the money is refunded. A feedback label shows the result.

### Demolish mode
In DEMOLISH mode, left click calls `game_state.demolish_road(x, y)`. This sets `tile.has_road = False` and removes the coordinates from the built_roads list. The MapRenderer sees the change next frame and updates road sprites. I also fixed a visual bug where the last remaining road tile would snap to the default sprite — now it remembers its previous orientation.

### Pause menu (ESC)
When the player presses ESC in PlayState, we pause the game state and switch to PauseState. The PauseState holds a reference to the PlayState it came from, so "Resume" can go back to exactly where the player was. "Save Game" serializes the entire GameState to JSON via the Persistence class (SQLite backend). "Quit to Menu" calls `game.reset()`.

### Game Over
Every frame in PlayState.update(), we check `game_state.is_over`. GameState sets this flag in `_check_bankruptcy()` whenever capital drops below zero. When it triggers, we transition to GameOverState.

### Load Game
The MainMenuState "Load Game" button calls `game.load_game(filepath)`, which uses `GameState.load_game_state()` to deserialize from disk, then rebuilds Map, Terrain, and GameWindow from the loaded state, and switches to PlayState.

## 5. If the professor asks...

**"Why State pattern?"** — Clean separation of screens. Each state is independent. Easy to add new states. The main loop stays the same regardless of which screen is active.

**"Why shared objects instead of message passing?"** — Simpler. Everything reads from the same Map and GameState. No sync issues, no event buses. When a tile changes, every system sees it immediately.

**"Why Perlin noise for terrain?"** — It produces natural-looking continuous terrain without manual design. The multi-octave approach gives both large-scale features (mountain ranges) and fine detail (small hills). It is deterministic with a seed, so maps are reproducible.

**"How is save/load implemented?"** — GameState serializes to a dictionary (to_dict), which stores capital, speed, vehicles, roads, and the full tile grid with heights. Persistence writes this to SQLite with a hybrid relational + JSON approach. Loading deserializes and reconstructs all objects.
