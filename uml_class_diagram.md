# UML Class Diagram — Mini Transport Tycoon

**Software Technology Practice – Spring 2025/2026 — Group 08 (Geeks)**

---

## Changes from Original Diagram

> [!NOTE]
> **Issues fixed from the original UML PNG:**
> 1. **Removed Java-style interfaces** — Python has no `interface` keyword. `Placable`, `Material`, and `ProduceRule` were converted to abstract base classes or removed where unnecessary.
> 2. **Typos fixed** — `Passangers` → `Passengers`, `Placable` → `Placeable`, `abstarct` → `abstract`, `maintaine` → `maintain`, `gasoline_liters` consistency, `maintance` → `maintenance`.
> 3. **Pygame alignment** — `Sprite` class replaced by inheriting from `pygame.sprite.Sprite`; `draw()` handled by Pygame's sprite system, not custom class.
> 4. **Missing features added** — Terraforming, CityGrowth, and MapGenerator classes added per the README sub-tasks.
> 5. **Simplified entity hierarchy** — Removed the overly complex `Material` interface tree. `Entity` is now a concrete base with `Goods` and `Passengers` as clear subtypes.
> 6. **Direction field fixed** — `direction: 0 <= x <= 360(degree)` changed to proper `direction: float` (degrees).
> 7. **Minimap** — Added proper relationship to `Map` and `GameWindow`.
> 8. **Persistence** — Connected to `GameState` properly.
> 9. **Removed redundant `connect()` on RoadNetwork** — replaced with proper pathfinding method.
> 10. **Vehicle state machine** — Kept `VehicleState` enum but cleaned up transitions.

---

## Class Diagram

```mermaid
classDiagram
    direction TB

    %% ══════════════════════════════════════════
    %% ENUMS
    %% ══════════════════════════════════════════

    class SpeedType {
        <<enumeration>>
        PAUSE
        NORMAL
        FAST
        VERY_FAST
    }

    class VehicleState {
        <<enumeration>>
        NORMAL
        BROKEN
        OUT_OF_GASOLINE
        MOVE_TO_GARAGE
        IN_GARAGE
    }

    class FacilityType {
        <<enumeration>>
        FARM
        MINE
        FACTORY
        STEEL_MILL
    }

    class BusType {
        <<enumeration>>
        LARGE
        SMALL
    }

    class GoodsType {
        <<enumeration>>
        STEEL_LARGE
        STEEL_SMALL
        RICE_LARGE
        RICE_SMALL
        IRON_LARGE
        IRON_SMALL
    }

    %% ══════════════════════════════════════════
    %% CORE GAME LOOP
    %% ══════════════════════════════════════════

    class Game {
        - game: GameState
        + run()
        + quit()
    }

    class GameState {
        - player_capital: int
        - owned_vehicles: list
        - built_roads: list
        - demands: list
        - running: bool
        - speed: SpeedType
        - is_over: bool
        + run() void
        + pause() void
        + set_speed(SpeedType) void
        + save_game_state()
        + load_game_state()
    }

    class GameWindow {
        - screen: Surface
        - width: int
        - height: int
        + render()
        + handle_input()
    }

    class Minimap {
        - surface: Surface
        - scale: float
        - viewport_rect: Rect
        + render(map: Map, camera: tuple)
        + click_to_position(mouse_pos: tuple) tuple
    }

    class Persistence {
        + save_state(state: GameState, filepath: str)
        + load_state(filepath: str) GameState
    }

    %% ══════════════════════════════════════════
    %% MAP & TILES
    %% ══════════════════════════════════════════

    class Map {
        - width: int
        - height: int
        - tiles: list
        + generate()
        + get_tile(x: int, y: int) Tile
    }

    class MapGenerator {
        - seed: int
        - width: int
        - height: int
        + generate_terrain() list
        + place_cities(map: Map)
        + place_facilities(map: Map)
    }

    class Tile {
        - x: int
        - y: int
        - height: float
        - content: TileContent
        + is_empty() bool
        + set_content(content: TileContent)
        + clear()
    }

    class TileContent {
        <<abstract>>
        # x: int
        # y: int
        # height: float
        # name: str
        + get_position() tuple
    }

    class Road {
        - cost: int
    }

    class Plain {
    }

    %% ══════════════════════════════════════════
    %% MULTI-TILE STRUCTURES
    %% ══════════════════════════════════════════

    class MultiTile {
        <<abstract>>
        - area: list
        - demand: Entity
    }

    class Facility {
        - type: FacilityType
        + produce(material: Entity) Entity
    }

    class City {
        - name: str
        - population: int
        - growth_rate: float
        + demand(entity: Entity)
        + change_demand()
        + grow()
    }

    %% ══════════════════════════════════════════
    %% ROAD NETWORK & ROUTING
    %% ══════════════════════════════════════════

    class RoadNetwork {
        + find_path(start: Road, end: Road) list
        + is_connected(r1: Road, r2: Road) bool
    }

    class Stop {
        - id: int
        - position: Tile
        - occupant: Vehicle
    }

    class Route {
        - id: int
        - stops: list
        - roads: list
        + get_next_stop(current: Stop) Stop
    }

    %% ══════════════════════════════════════════
    %% PLAYER
    %% ══════════════════════════════════════════

    class Player {
        - capital: int
        - goods: list
        - owned_vehicles: list
        - owned_stops: list
        + build_road(map: Map, cost: int)
        + buy_vehicle(vehicle: Vehicle)
        + sell_goods(entity: Entity, amount: float)
        + maintain_vehicle()
        + check_capital() bool
        + create_garage()
        + terraform(tile: Tile) bool
        + get_player_state() list
    }

    %% ══════════════════════════════════════════
    %% VEHICLES
    %% ══════════════════════════════════════════

    class Vehicle {
        <<abstract>>
        # load: list
        # speed: float
        # maintenance_cost: int
        # capacity: float
        # category: str
        # direction: float
        # state: VehicleState
        # gasoline_liters: float
        # gasoline_capacity: float
        # price: int
        # age: float
        # maintenance_interval: float
        # name: str
        # current_position: Tile
        + travel(x: int, y: int)
        + load_entity(entity: Entity)
        + unload()
        + check_gasoline(route: Route) bool
        + check_oldness() bool
    }

    class Bus {
        - bus_type: BusType
        - load: list
        + load_passengers(passengers: Passengers)
    }

    class HeavyGoods {
        - load: list
        - cargo_size: int
        + load_cargo(goods: Goods)
    }

    class Garage {
        - cost: int
        - vehicles: list
        - buses: list
        - cargo: list
        + maintain_vehicle(vehicle: Vehicle)
        + buy_vehicle(vehicle: Vehicle)
        + sell_vehicle(vehicle: Vehicle)
    }

    %% ══════════════════════════════════════════
    %% ENTITIES (GOODS & PASSENGERS)
    %% ══════════════════════════════════════════

    class Entity {
        <<abstract>>
        # price: float
        # weight: float
    }

    class Goods {
        <<abstract>>
        # goods_type: GoodsType
        + is_finished() bool
    }

    class Steel {
    }

    class Rice {
    }

    class IronOre {
    }

    class Passengers {
        - count: int
        - destination: City
    }

    %% ══════════════════════════════════════════
    %% TERRAIN & TERRAFORMING (Sub-task)
    %% ══════════════════════════════════════════

    class Terrain {
        + get_height(x: int, y: int) float
        + can_build(tile: Tile) bool
        + terraform_raise(tile: Tile) bool
        + terraform_lower(tile: Tile) bool
        + validate_height_constraint(tile: Tile) bool
    }

    %% ══════════════════════════════════════════
    %% RELATIONSHIPS
    %% ══════════════════════════════════════════

    %% Core game loop
    Game "1" *-- "1" GameState
    Game "1" *-- "1" GameWindow
    Game "1" --> "1" Persistence
    GameWindow "1" *-- "1" Minimap
    GameState "1" *-- "1" Map
    GameState --> SpeedType

    %% Map structure
    Map "1" *-- "1..*" Tile
    Tile "1" o-- "0..1" TileContent
    MapGenerator ..> Map : generates

    %% TileContent hierarchy
    TileContent <|-- Road
    TileContent <|-- Plain
    TileContent <|-- MultiTile
    MultiTile <|-- Facility
    MultiTile <|-- City
    Facility --> FacilityType

    %% Road network
    Map "1" --> "1" RoadNetwork
    RoadNetwork --> Road : uses
    Route "1" *-- "2..*" Stop
    Route --> Road : follows
    Stop --> Tile : located on
    Stop "0..1" --> "0..1" Vehicle : occupant

    %% Player
    GameState "1" --> "1" Player
    Player "1" --> "0..*" Vehicle : owns
    Player "1" --> "0..*" Stop : owns
    Player --> Garage : manages

    %% Vehicles
    Vehicle <|-- Bus
    Vehicle <|-- HeavyGoods
    Vehicle --> VehicleState
    Vehicle --> Tile : current position
    Bus --> BusType

    %% Garage
    Garage "0..*" --> "0..*" Vehicle : stores

    %% Entity hierarchy
    Entity <|-- Goods
    Entity <|-- Passengers
    Goods <|-- Steel
    Goods <|-- Rice
    Goods <|-- IronOre
    Goods --> GoodsType

    %% Entities in the world
    Vehicle --> Entity : carries
    City --> Entity : demands
    Facility --> Entity : produces
    Passengers --> City : destination

    %% Terrain
    Map "1" --> "1" Terrain
    Terrain --> Tile : modifies

    %% Minimap
    Minimap --> Map : renders overview
```

---

## Package Overview

```mermaid
graph TB
    subgraph core ["core — Simulation Logic"]
        Map_
        Tile_
        RoadNetwork_
        Vehicle_
        Entity_
        GameState_
        Player_
        Terrain_
    end

    subgraph ui ["ui — Rendering & Input"]
        GameWindow_
        Minimap_
    end

    subgraph infra ["infra — Persistence & Config"]
        Persistence_
        MapGenerator_
    end

    ui --> core
    infra --> core
    core --> core
```
