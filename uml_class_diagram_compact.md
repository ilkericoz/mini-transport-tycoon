# UML Class Diagram (Compact) — Mini Transport Tycoon

---

```mermaid
classDiagram
    direction LR

    %% ── Enums ──
    class SpeedType { <<enum>> PAUSE; NORMAL; FAST; VERY_FAST }
    class VehicleState { <<enum>> NORMAL; BROKEN; OUT_OF_GASOLINE; MOVE_TO_GARAGE; IN_GARAGE }
    class FacilityType { <<enum>> FARM; MINE; FACTORY; STEEL_MILL }
    class BusType { <<enum>> LARGE; SMALL }
    class GoodsType { <<enum>> STEEL_LARGE; STEEL_SMALL; RICE_LARGE; RICE_SMALL; IRON_LARGE; IRON_SMALL }
    class PlaceRoadResult { <<enum>> SUCCESS; TILE_OCCUPIED; TERRAIN_TOO_STEEP; INSUFFICIENT_FUNDS }

    %% ── Core Loop ──
    class Game {
        -game : GameState
        +run()
        +quit()
    }
    class GameState {
        +INITIAL_CAPITAL : int
        +ROAD_CONSTRUCTION_COST : int
        +TERRAFORM_RAISE_COST : int
        +TERRAFORM_LOWER_COST : int
        -map : Map
        -terrain : Terrain
        -player_capital : int
        -is_over : bool
        -road_construction_cost : int
        -terraform_raise_cost : int
        -terraform_lower_cost : int
        +spend(amount : int) bool
        +place_road(x : int, y : int) PlaceRoadResult
    }
    class GameWindow {
        -screen : Surface
        +render()
        +handle_input()
    }
    class Minimap {
        -scale : float
        +render(Map, camera)
        +click_to_position(pos) tuple
    }
    class Persistence {
        +save_state(GameState, str)
        +load_state(str) GameState
    }

    %% ── Map & Tiles ──
    class Map {
        -width : int
        -height : int
        -tiles : list
        +get_tile(x, y) Tile
    }
    class MapGenerator {
        -seed : int
        +generate_terrain() list
        +place_cities(Map)
        +place_facilities(Map)
    }
    class Tile {
        -x : int
        -y : int
        -height : float
        -content : TileContent
        +is_empty() bool
        +set_content(TileContent)
    }
    class TileContent {
        <<abstract>>
        #x : int
        #y : int
        #name : str
    }
    class Road { -cost : int }
    class Plain { }
    class Terrain {
        +can_build(Tile) bool
        +terraform_raise(Tile) bool
        +terraform_lower(Tile) bool
    }

    %% ── Multi-Tile Structures ──
    class MultiTile {
        <<abstract>>
        -area : list
        -demand : Entity
    }
    class Facility {
        -type : FacilityType
        +produce(Entity) Entity
    }
    class City {
        -name : str
        -population : int
        -growth_rate : float
        +demand(Entity)
        +grow()
    }

    %% ── Road Network ──
    class RoadNetwork {
        +find_path(Road, Road) list
        +is_connected(Road, Road) bool
    }
    class Stop {
        -id : int
        -position : Tile
    }
    class Route {
        -id : int
        -stops : list
        +get_next_stop(Stop) Stop
    }

    %% ── Player ──
    class Player {
        -capital : int
        -owned_vehicles : list
        -owned_stops : list
        +build_road(Map, int)
        +buy_vehicle(Vehicle)
        +sell_goods(Entity, float)
        +terraform(Tile) bool
        +check_capital() bool
    }

    %% ── Vehicles ──
    class Vehicle {
        <<abstract>>
        #speed : float
        #capacity : float
        #state : VehicleState
        #direction : float
        #gasoline_liters : float
        #price : int
        #current_position : Tile
        +travel(x, y)
        +load_entity(Entity)
        +unload()
    }
    class Bus { -bus_type : BusType }
    class HeavyGoods { -cargo_size : int }
    class Garage {
        -cost : int
        -vehicles : list
        +maintain_vehicle(Vehicle)
        +buy_vehicle(Vehicle)
        +sell_vehicle(Vehicle)
    }

    %% ── Entities ──
    class Entity {
        <<abstract>>
        #price : float
        #weight : float
    }
    class Goods {
        <<abstract>>
        #goods_type : GoodsType
    }
    class Steel { }
    class Rice { }
    class IronOre { }
    class Passengers {
        -count : int
        -destination : City
    }

    %% ═══ Relationships ═══

    Game *-- GameState
    Game *-- GameWindow
    Game --> Persistence
    GameWindow *-- Minimap
    GameState *-- Map
    GameState *-- Terrain
    GameState ..> PlaceRoadResult : returns
    Minimap --> Map

    Map *-- "1..*" Tile
    Map --> RoadNetwork
    Map --> Terrain
    Tile o-- "0..1" TileContent
    MapGenerator ..> Map : generates
    Terrain --> Tile

    TileContent <|-- Road
    TileContent <|-- Plain
    TileContent <|-- MultiTile
    MultiTile <|-- Facility
    MultiTile <|-- City
    Facility --> FacilityType

    RoadNetwork --> Road
    Route *-- "2..*" Stop
    Route --> Road
    Stop --> Tile

    Player "1" --> "0..*" Vehicle : owns
    Player "1" --> "0..*" Stop : owns
    Player --> Garage : manages

    Vehicle <|-- Bus
    Vehicle <|-- HeavyGoods
    Vehicle --> VehicleState
    Vehicle --> Tile
    Vehicle --> Entity : carries
    Bus --> BusType
    Garage --> Vehicle

    Entity <|-- Goods
    Entity <|-- Passengers
    Goods <|-- Steel
    Goods <|-- Rice
    Goods <|-- IronOre
    Goods --> GoodsType
    City --> Entity : demands
    Facility --> Entity : produces
    Passengers --> City : destination
```
