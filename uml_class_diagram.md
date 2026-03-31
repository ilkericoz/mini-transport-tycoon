# UML Class Diagram — Mini Transport Tycoon

**Software Technology Practice – Spring 2025/2026 — Group 08 (Geeks)**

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

    class PlaceRoadResult {
        <<enumeration>>
        SUCCESS
        TILE_OCCUPIED
        TERRAIN_TOO_STEEP
        INSUFFICIENT_FUNDS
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
        + INITIAL_CAPITAL: int
        + ROAD_CONSTRUCTION_COST: int
        + TERRAFORM_RAISE_COST: int
        + TERRAFORM_LOWER_COST: int
        - map: Map
        - terrain: Terrain
        - player_capital: int
        - is_over: bool
        - road_construction_cost: int
        - terraform_raise_cost: int
        - terraform_lower_cost: int
        + spend(amount: int) bool
        + place_road(x: int, y: int) PlaceRoadResult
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
    GameState "1" *-- "1" Terrain
    GameState ..> PlaceRoadResult : returns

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
flowchart TB
    core[core: Simulation Logic]
    ui[ui: Rendering and Input]
    infra[infra: Persistence and Config]

    ui --> core
    infra --> core
```
