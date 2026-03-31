# User Stories — Mini Transport Tycoon

**Software Technology Practice – Spring 2025/2026**  
**ELTE Faculty of Informatics — Group 08 (Geeks)**

---

## As a Player

### In Main Menu

#### 1. Game Control

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| Start a new game | I am in the main menu | I click the "New Game" button | The program generates a new map and starts a new game session |
| Load a saved game | I am in the main menu | I click the "Load Game" button | The program opens the load game menu showing available save files |
| Load a saved game | I am in the load game menu | I select a save file and click "Load" | The program loads the selected game state and resumes play |
| Load a saved game | I am in the load game menu | There are no save files available | The program displays a message that no saved games exist |
| Return to main menu | I am in the load game menu | I click the "Back" button | The program returns to the main menu |
| Exit the application | I am in the main menu | I click the "Exit" button | The program closes |

---

### In Game — Road Construction

#### 2. Road Building

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| Build a road | I am in road construction mode | I click on an empty tile | The program places a road on the tile and deducts the cost from my capital |
| Build a road | I am in road construction mode | I click on a tile occupied by a city or facility | The program warns me that a road cannot be built here |
| Build a road | I am in road construction mode | I click on a tile that already has a road | The program warns me that a road already exists here |
| Build a road on a tile with terrain height difference > 1 | I am in road construction mode | I click on a tile adjacent to a tile whose height differs by more than 1 | The program warns me that the terrain must be leveled first |
| Build a road on a tile with terrain height difference of 0 or 1 | I am in road construction mode | I click on an empty tile whose height differs by at most 1 from adjacent road | The program places the road and deducts the cost |
| Build a road on a forested tile | I am in road construction mode | I click on a tile with trees (terrain sub-task) | The program clears the forest and builds the road at a higher cost |
| Cancel road construction | I am in road construction mode | I press the cancel/exit button or switch mode | The program exits road construction mode |

---

### In Game — Stops & Routes

#### 3. Stop Placement

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| Place a stop | I am in stop placement mode | I click on a road tile adjacent to a city or facility | The program places a stop on the tile and deducts the cost |
| Place a stop | I am in stop placement mode | I click on a tile that is not a road or not adjacent to a city/facility | The program warns me that a stop cannot be placed here |
| Remove a stop | I am in demolition mode | I click on a stop with no active routes using it | The program removes the stop |
| Remove a stop | I am in demolition mode | I click on a stop that is part of an active route | The program warns me that the stop is in use and the route must be modified first |

#### 4. Route Management

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| Create a new route | I am in route management mode | I select two or more stops in order and confirm | The program creates a circular route (e.g., A → B → C → A) |
| Create a new route | I am in route management mode | I try to confirm a route with fewer than 2 stops | The program warns me that a route needs at least 2 stops |
| Assign a vehicle to a route | I have a purchased vehicle and an existing route | I select the vehicle and assign it to the route | The vehicle begins traveling along the assigned route |
| Modify a route | I am in route management mode | I select an existing route and edit its stops | The program updates the route; assigned vehicles follow the new path |
| Delete a route | I am in route management mode | I select an existing route and click "Delete" | The program removes the route; assigned vehicles become idle |

---

### In Game — Vehicles

#### 5. Vehicle Purchase

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| Purchase a freight vehicle | I am in the vehicle purchase menu | I select a freight vehicle type and click "Buy" | The program adds the vehicle to my fleet and deducts the purchase cost |
| Purchase a passenger bus | I am in the vehicle purchase menu | I select a bus type and click "Buy" | The program adds the bus to my fleet and deducts the purchase cost |
| Purchase a vehicle | I am in the vehicle purchase menu | I do not have enough capital to buy the selected vehicle | The program warns me that I have insufficient funds |
| View vehicle details | I am in the vehicle purchase menu | I hover over or select a vehicle type | The program shows the vehicle's speed, capacity, and maintenance cost |

#### 6. Vehicle Management

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| View my fleet | I am in the game | I open the fleet management panel | The program shows all my vehicles, their status, current location, and assigned route |
| Stop a vehicle | I have a vehicle in transit | I select the vehicle and click "Stop" | The vehicle finishes its current tile movement and becomes idle |
| Resume a vehicle | I have an idle vehicle with an assigned route | I select the vehicle and click "Resume" | The vehicle resumes traveling along its route |
| Sell a vehicle | I have an idle vehicle | I select the vehicle and click "Sell" | The program removes the vehicle from my fleet and refunds a portion of its value |

---

### In Game — Goods & Transport

#### 7. Goods and Passengers

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| Transport raw materials | A facility produces goods and a vehicle on a route visits its stop | The vehicle arrives at the stop | The vehicle loads available cargo up to its capacity |
| Deliver goods | A vehicle is carrying cargo and arrives at a stop near a consuming facility/city | The vehicle arrives at the delivery stop | The vehicle unloads its cargo and I receive income based on the delivery |
| Transport passengers | A city has passenger demand and a bus on a route visits its stop | The bus arrives at the stop | The bus loads available passengers up to its capacity |
| Deliver passengers | A bus is carrying passengers and arrives at another city's stop | The bus arrives at the destination stop | The bus unloads passengers and I receive income |
| Check supply/demand | I am in the game | I click on a city or facility | The program shows what goods/passengers the entity produces and/or demands |

---

### In Game — Economy

#### 8. Financial Management

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| Check my balance | I am in the game | I look at the HUD / click on the finances panel | The program displays my current capital |
| View income and expenses | I am in the game | I open the finances panel | The program shows a breakdown of income (deliveries) and expenses (construction, maintenance, purchases) |
| Be warned about low funds | My capital is getting low | My balance drops below a warning threshold | The program displays a low-funds warning |
| Go bankrupt | My capital becomes negative | The balance goes below zero | The program ends the game and shows a "Bankruptcy" screen |

---

### In Game — Demolition

#### 9. Destruction

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| Demolish a road | I am in demolition mode | I click on a road tile not connected to any active stop/route | The program removes the road |
| Demolish a road | I am in demolition mode | I click on a road tile that is part of an active route | The program warns me that the road is in use |
| Demolish a stop | I am in demolition mode | I click on a stop | The program removes the stop (if no active routes use it) |

---

### In Game — Information & Display

#### 10. Information Query

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| Inspect a city | I am in selection mode | I click on a city | The program shows the city's name, population, demands, and growth status |
| Inspect a facility | I am in selection mode | I click on an industrial facility | The program shows the facility's type, production, and consumption details |
| Inspect a vehicle | I am in selection mode | I click on a vehicle | The program shows the vehicle's type, cargo, route, speed, and status |
| Inspect a road tile | I am in selection mode | I click on a road tile | The program shows the tile's coordinates and terrain height |

---

### In Game — Mode Selection

#### 11. Mode Switching

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| Switch to road construction mode | I am in the game | I click the road construction button in the toolbar | The program enters road construction mode |
| Switch to stop placement mode | I am in the game | I click the stop placement button in the toolbar | The program enters stop placement mode |
| Switch to demolition mode | I am in the game | I click the demolition button in the toolbar | The program enters demolition mode |
| Switch to selection mode | I am in the game | I click the selection/inspect button in the toolbar | The program enters selection mode |
| Switch to route management | I am in the game | I click the route management button | The program opens the route management interface |
| Switch to vehicle purchase | I am in the game | I click the vehicle purchase button | The program opens the vehicle purchase menu |
| Switch to terraforming mode | I am in the game | I click the terraforming button | The program enters terraforming mode |

---

### In Game — Time Management

#### 12. Time Control

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| Pause the game | The game is running | I click the pause button | The program stops the simulation; all vehicles, economy, and growth freeze |
| Set normal speed | The game is paused or at a different speed | I click the 1× speed button | The program runs the simulation at normal speed |
| Set fast speed | The game is running | I click the 2× speed button | The program runs the simulation at double speed |
| Set very fast speed | The game is running | I click the 4× speed button | The program runs the simulation at quadruple speed |

---

### In Game — Map Navigation

#### 13. Camera / Map Scrolling

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| Scroll the map | I am in the game | I use arrow keys or drag the map | The game view pans in the corresponding direction |
| Scroll the map | I am in the game | The map reaches its edge | The game view stops scrolling further in that direction |

---

### In Pause Menu

#### 14. Pause Menu Controls

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| Open the pause menu | I am in the game | I press the Escape key or the menu button | The program pauses the game and shows the pause menu |
| Resume the game | I am in the pause menu | I click "Resume" | The program closes the pause menu and resumes gameplay |
| Save the game | I am in the pause menu | I click "Save Game" and enter/select a save name | The program saves the current game state to a file |
| Save the game | I am in the pause menu | I click "Save Game" and choose an existing save name | The program asks for overwrite confirmation, then saves |
| Return to main menu | I am in the pause menu | I click "Main Menu" | The program returns to the main menu (unsaved progress is warned about) |
| Exit to desktop | I am in the pause menu | I click "Exit to Desktop" | The program asks for confirmation, then closes the application |

---

## Sub-Task User Stories

---

### Sub-Task: Terrain + Terraforming [1.0]

#### 15. Terrain

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| See terrain elevation | I am in the game | I look at the map | The program visually represents different tile heights with slope/elevation graphics |
| Understand road restrictions | I am in road construction mode | I hover over tiles | The program indicates whether a road can be built based on height differences (max ±1) |

#### 16. Terraforming

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| Raise terrain | I am in terraforming mode | I click on an empty tile and choose "Raise" | The program raises the tile height by 1 and deducts the cost (if max height difference with neighbors ≤ 2) |
| Lower terrain | I am in terraforming mode | I click on an empty tile and choose "Lower" | The program lowers the tile height by 1 and deducts the cost (if max height difference with neighbors ≤ 2) |
| Terraform a tile | I am in terraforming mode | I click on a tile occupied by a city, facility, or road | The program warns me that this tile cannot be terraformed |
| Terraform a tile | I am in terraforming mode | Raising/lowering would create a height difference > 2 with a neighbor | The program warns me that the operation would violate the height constraint |
| Terraform with insufficient funds | I am in terraforming mode | I try to terraform but lack funds | The program warns me of insufficient funds |

---

### Sub-Task: City Growth [0.5]

#### 17. City Growth

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| See cities grow over time | The game is running | Time passes and a city has regular goods/passenger traffic | The city expands into adjacent empty tiles with new buildings and internal roads |
| See cities grow slowly | The game is running | Time passes but a city has little to no traffic | The city grows slowly or not at all |
| Notice city expansion | A city is growing | The city expands into a tile | The new tile is connected to the city's internal road network, maintaining continuity |
| Observe growth blocking | A city is trying to grow | Adjacent tiles are occupied by my roads or stops | The city does not expand into player-built tiles |

---

### Sub-Task: Minimap [0.5]

#### 18. Minimap Navigation

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| See the full map overview | I am in the game | I look at the minimap panel | The program displays a small overview of the entire map showing cities, facilities, roads, and vehicles |
| Navigate using the minimap | I am in the game | I click on a location on the minimap | The main game view scrolls/jumps to that location |
| See my current view on the minimap | I am in the game | I look at the minimap | The minimap highlights a rectangle showing my current viewport |

---

### Sub-Task: Persistence (Save/Load) [0.5]

#### 19. Save & Load

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| Save the game | I am in the pause menu | I click "Save Game" | The program saves all game state (map, vehicles, routes, economy, time) to a file |
| Load a saved game | I am in the main menu or pause menu | I select a save file and click "Load" | The program restores the full game state; vehicles resume from their saved positions |
| Manage multiple saves | I am in the save/load menu | I see a list of all saved games | The program shows save file names and timestamps |
| Delete a save file | I am in the load game menu | I select a save file and click "Delete" | The program asks for confirmation, then deletes the selected save |
| Overwrite a save | I am saving the game | I choose an existing save file name | The program asks for overwrite confirmation, then replaces the old save |

---

### Sub-Task: Continuous Movement [0.5]

#### 20. Smooth Vehicle Animation

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| See smooth vehicle movement | A vehicle is traveling between tiles | The vehicle moves from one tile to another | The vehicle animates smoothly across the tile boundary instead of jumping |
| See vehicles respect tile occupancy | Two vehicles approach the same tile from the same direction | One vehicle is already on the tile | The second vehicle waits until the tile is free, visually stopping at the edge |
| See speed differences visually | Two vehicles with different speeds are on the map | Both vehicles are moving | The faster vehicle visually moves more quickly across tiles |
| See vehicles slow on hills | A vehicle moves uphill (terrain sub-task) | The vehicle transitions to a higher-elevation tile | The vehicle visually slows down while climbing |

---

### Sub-Task: Map Generation [0.5]

#### 21. Procedural Map Generation

| I WANT TO | GIVEN | WHEN | THEN |
|-----------|-------|------|------|
| Get a unique map each game | I click "New Game" | The game starts | The program generates a new map using a procedural algorithm (e.g., Perlin Noise / Wave Function Collapse) |
| See logical map layouts | A new game is started | I look at the generated map | Cities and facilities are placed logically (not overlapping, with reasonable spacing) |
| See terrain variety | A new game is started | I look at the generated map | The map features varied terrain heights and natural-looking geography |
| Get a playable map | A new game is started | I look at the generated map | The map has enough cities and facilities placed to make the game viable |

---

## Use Cases

### Use Case 1: Start a New Game
- **Actor:** Player  
- **Precondition:** Application is open, main menu is displayed  
- **Main Flow:**
  1. Player clicks "New Game"
  2. System generates a procedural map with cities, facilities, and terrain
  3. System initializes the economy with starting capital
  4. System displays the game view with the generated map
- **Postcondition:** A new game session is running with a unique generated map

### Use Case 2: Build a Road
- **Actor:** Player  
- **Precondition:** Player is in a running game  
- **Main Flow:**
  1. Player selects road construction mode from the toolbar
  2. Player clicks on an empty tile adjacent to existing roads or city/facility edges
  3. System validates terrain height constraints (≤ 1 difference)
  4. System deducts the construction cost
  5. System places the road tile on the map
- **Alternative Flow:**
  - 3a. Tile is occupied → System warns the player
  - 3b. Height difference > 1 → System warns player to terraform first
  - 4a. Insufficient funds → System warns the player

### Use Case 3: Set Up a Transport Route
- **Actor:** Player  
- **Precondition:** Player has built roads and placed at least 2 stops  
- **Main Flow:**
  1. Player opens route management
  2. Player selects stops in order (e.g., A → B → C)
  3. Player confirms the circular route (A → B → C → A)
  4. Player purchases a vehicle from the vehicle menu
  5. Player assigns the vehicle to the route
  6. Vehicle begins travelling the route, loading/unloading at stops
- **Postcondition:** Vehicle is autonomously repeating the route, generating income from deliveries

### Use Case 4: Terraform the Land
- **Actor:** Player  
- **Precondition:** Player is in a running game, terraforming mode selected  
- **Main Flow:**
  1. Player clicks on an empty tile
  2. Player selects "Raise" or "Lower"
  3. System validates the height constraint (neighbor difference ≤ 2)
  4. System deducts the terraforming cost
  5. System updates the tile height and visual representation
- **Alternative Flow:**
  - 1a. Tile is occupied by a city/facility/road → System warns player
  - 3a. Constraint violated → System warns player
  - 4a. Insufficient funds → System warns player

### Use Case 5: Save and Load a Game
- **Actor:** Player  
- **Precondition:** Player is in a running game  
- **Main Flow (Save):**
  1. Player presses Escape to open the pause menu
  2. Player clicks "Save Game"
  3. Player enters a save name or selects an existing slot
  4. System saves all game state to a file
  5. System confirms the save was successful
- **Main Flow (Load):**
  1. Player opens "Load Game" from main menu or pause menu
  2. Player selects a save file from the list
  3. System loads the game state
  4. Vehicles resume from their saved positions with smooth movement
- **Postcondition:** Game state is persisted/restored accurately

### Use Case 6: Navigate with the Minimap
- **Actor:** Player  
- **Precondition:** Player is in a running game  
- **Main Flow:**
  1. Player views the minimap in the corner of the screen
  2. Player clicks on a location on the minimap
  3. System scrolls the main game view to center on that location
- **Postcondition:** The main viewport is centered on the selected minimap location
