# Use Case Diagrams — Mini Transport Tycoon

**Software Technology Practice – Spring 2025/2026 — Group 08 (Geeks)**

---

## Full Use Case Diagram

```mermaid
graph LR
    Actor(("🧑 Player"))

    subgraph SystemBoundary ["Mini Transport Tycoon"]
        direction TB

        subgraph MainMenu ["Main Menu"]
            direction TB
            NewGame(["Start New Game"])
            LoadGame(["Load Saved Game"])
            ExitDesktop(["Exit to Desktop"])
            GenerateMap(["Generate Map"])
            SelectFile(["Select<br/>Save File"])
        end

        subgraph Gameloop ["Gameloop"]
            direction TB

            TakeAction(["Take Action<br/>in Game"])

            ManageTime(["Manage Time"])
            PauseTime(["Pause Time"])
            ChangeSpeed(["Change<br/>Time Speed"])

            Build(["Build"])
            BuildRoad(["Build Roads"])
            PlaceStop(["Place Stops"])

            ManageRoutes(["Manage<br/>Routes"])
            CreateRoute(["Create Route"])
            ModifyRoute(["Modify Route"])
            DeleteRoute(["Delete Route"])

            ManageVehicles(["Manage<br/>Vehicles"])
            PurchaseVehicle(["Purchase<br/>Vehicle"])
            AssignVehicle(["Assign Vehicle<br/>to Route"])
            SellVehicle(["Sell Vehicle"])
            ViewFleet(["View Fleet"])

            ManageEconomy(["Manage<br/>Economy"])
            ViewFinances(["View Finances"])
            CheckSupplyDemand(["Check Supply<br/>& Demand"])

            Demolish(["Demolish"])
            DemolishRoad(["Demolish Road"])
            DemolishStop(["Demolish Stop"])

            InspectMap(["Inspect Map<br/>Elements"])
            InspectCity(["Inspect City"])
            InspectFacility(["Inspect Facility"])
            InspectVehicle(["Inspect Vehicle"])

            ExitMain(["Exit to<br/>Main Menu"])
            SaveGame(["Save Game"])
        end
    end

    Actor --> NewGame
    Actor --> LoadGame
    Actor --> ExitDesktop
    Actor --> TakeAction
    
    %% Vertical alignment trick: connect to nodes at different heights
    Actor ~~~ ManageVehicles
    Actor ~~~ Demolish
    Actor ~~~ SaveGame

    NewGame -.->|"«invokes»"| GenerateMap
    LoadGame -.->|"«invokes»"| SelectFile

    TakeAction -.->|"«includes»"| ManageTime
    TakeAction -.->|"«includes»"| Build
    TakeAction -.->|"«includes»"| ManageRoutes
    TakeAction -.->|"«includes»"| ManageVehicles
    TakeAction -.->|"«includes»"| ManageEconomy
    TakeAction -.->|"«includes»"| Demolish
    TakeAction -.->|"«includes»"| InspectMap

    ManageTime -.->|"«includes»"| PauseTime
    ManageTime -.->|"«includes»"| ChangeSpeed

    Build -.->|"«includes»"| BuildRoad
    Build -.->|"«includes»"| PlaceStop

    ManageRoutes -.->|"«includes»"| CreateRoute
    ManageRoutes -.->|"«includes»"| ModifyRoute
    ManageRoutes -.->|"«includes»"| DeleteRoute

    ManageVehicles -.->|"«includes»"| PurchaseVehicle
    ManageVehicles -.->|"«includes»"| AssignVehicle
    ManageVehicles -.->|"«includes»"| SellVehicle
    ManageVehicles -.->|"«includes»"| ViewFleet

    ManageEconomy -.->|"«includes»"| ViewFinances
    ManageEconomy -.->|"«includes»"| CheckSupplyDemand

    Demolish -.->|"«includes»"| DemolishRoad
    Demolish -.->|"«includes»"| DemolishStop

    InspectMap -.->|"«includes»"| InspectCity
    InspectMap -.->|"«includes»"| InspectFacility
    InspectMap -.->|"«includes»"| InspectVehicle

    ExitMain -.->|"«invokes»"| SaveGame
```

---

## Sub-Tasks Use Case Diagram

```mermaid
graph LR
    subgraph Actors [" "]
        direction TB
        Actor(("🧑 Player"))
        System(("⚙️ System"))
    end
    style Actors fill:none,stroke:none

    subgraph Gameloop ["Gameloop — Sub-Tasks"]
        direction TB

        TakeAction(["Take Action<br/>in Game"])

        Terraform(["Terraform<br/>Terrain"])
        RaiseTerrain(["Raise Terrain"])
        LowerTerrain(["Lower Terrain"])
        ValidateHeight(["Validate Height<br/>Constraint"])

        BuildRoad2(["Build Road"])
        CheckTerrain(["Check Terrain<br/>Height"])
        DeductCost(["Deduct Cost"])

        Navigate(["Navigate Map"])
        ScrollMap(["Scroll Map"])
        UseMinimap(["Use Minimap"])
        ClickMinimap(["Click to<br/>Jump to Location"])

        Persistence(["Manage<br/>Save Files"])
        SaveState(["Save Game<br/>State"])
        LoadState(["Load Game<br/>State"])
        ManageSaves(["Manage Multiple<br/>Save Files"])
        DeleteSave(["Delete<br/>Save File"])

        CityGrowth(["City Growth"])
        GrowFromTraffic(["Grow from<br/>Goods/Passenger Traffic"])
        ExpandTiles(["Expand into<br/>Adjacent Tiles"])
        MaintainRoads(["Maintain Internal<br/>Road Network"])

        SmoothMovement(["Continuous<br/>Movement"])
        AnimateVehicle(["Animate Vehicle<br/>Between Tiles"])
        ShowSpeedDiff(["Show Speed<br/>Differences"])
        SlowOnHills(["Slow on<br/>Uphill Slopes"])

        MapGen(["Map<br/>Generation"])
        ProceduralAlgo(["Run Procedural<br/>Algorithm"])
        PlaceCities(["Place Cities<br/>Logically"])
        GenerateTerrain(["Generate Terrain<br/>Variety"])
    end

    Actor --> TakeAction

    TakeAction -.->|"«includes»"| Terraform
    TakeAction -.->|"«includes»"| BuildRoad2
    TakeAction -.->|"«includes»"| Navigate
    TakeAction -.->|"«includes»"| Persistence

    Terraform -.->|"«includes»"| RaiseTerrain
    Terraform -.->|"«includes»"| LowerTerrain
    RaiseTerrain -.->|"«includes»"| ValidateHeight
    LowerTerrain -.->|"«includes»"| ValidateHeight

    BuildRoad2 -.->|"«includes»"| CheckTerrain
    BuildRoad2 -.->|"«includes»"| DeductCost

    Navigate -.->|"«includes»"| ScrollMap
    Navigate -.->|"«includes»"| UseMinimap
    UseMinimap -.->|"«includes»"| ClickMinimap

    Persistence -.->|"«includes»"| SaveState
    Persistence -.->|"«includes»"| LoadState
    Persistence -.->|"«includes»"| ManageSaves
    ManageSaves -.->|"«extends»"| DeleteSave

    System --> CityGrowth
    CityGrowth -.->|"«includes»"| GrowFromTraffic
    CityGrowth -.->|"«includes»"| ExpandTiles
    CityGrowth -.->|"«includes»"| MaintainRoads

    System --> SmoothMovement
    SmoothMovement -.->|"«includes»"| AnimateVehicle
    SmoothMovement -.->|"«includes»"| ShowSpeedDiff
    SmoothMovement -.->|"«extends»"| SlowOnHills

    System --> MapGen
    MapGen -.->|"«includes»"| ProceduralAlgo
    MapGen -.->|"«includes»"| PlaceCities
    MapGen -.->|"«includes»"| GenerateTerrain
```
