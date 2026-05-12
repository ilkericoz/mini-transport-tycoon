# Mini Transport Tycoon
 
Software Technology Practice – Spring 2025/2026  
ELTE Faculty of Informatics  
 
A simplified transportation–economic simulation game inspired by Transport Tycoon / OpenTTD.  
The goal of the game is to organize road freight and passenger transport between cities and industrial facilities to maximize profit.
 
---
 
# Team Members

| Name |
|------|
| Taiga Mizutani |
| Hrabilina Marharyta |
| Icoz Ilker |

---

# How to Run

## Requirements
- Python 3.12+
- pip

## Setup
```bash
pip install -r requirements.txt
```

## Run the game
```bash
python -m src.main
```

## Run tests
```bash
python -m pytest tests/ -v
```

## Controls
- **WASD / Arrow keys** — pan the map
- **ESC** — pause menu
- **Left click** — build / terraform raise / demolish (depending on mode)
- **Right click** — terraform lower (in terraform mode)
- **Minimap click** — jump camera to location

---
 
# 🧰 Tech Stack
 
## 💻 Programming Language
- ** Python 3.12+**
 
## 🖥 UI & Graphics
- **Pygame2**
 
## 🧠 Architecture
- Layered Architecture (MVVM-inspired)
 
### Layers
- `core` → simulation logic (map, economy, vehicles, routing)
- `ui` → rendering, input handling, interface
- `infra` → persistence, configuration, logging
 
---
 
# 🎮 Core Features
 
- 2D grid-based map
- Pre-placed cities (min. 3×3) and facilities (min. 2×2)
- Road construction system
- Stops and circular routes
- Multiple goods + passengers
- At least 2 vehicle types per category
- Real-time economy system
- Bankruptcy condition
- Time control: pause / normal / fast / very fast
- Continuous simulation loop
 
---
 
# 🧩 Selected Sub-Tasks
 
| Sub-task | Complexity |
|----------|------------|
| City Growth | 0.5 |
| Terrain + Terraforming | 1.0 |
| Minimap | 0.5 |
| Persistence | 0.5 |
| Continuous Movement | 0.5 |
| Map Generation | 0.5 |
 
**Main Task:** 1.5
**Sub-Tasks Total:** 3.5  
**Overall Project Complexity:** **5.0**

# Screenshots

![Screenshot 1](https://szofttech.inf.elte.hu/software-technology-2026/group-08/geeks/-/wikis/uploads/7a67b56a0b462c8992b1342d611b2334/Screenshot_2026-05-12_120525.png)

![Screenshot 2](https://szofttech.inf.elte.hu/software-technology-2026/group-08/geeks/-/wikis/uploads/a38cf42e633277adbba4ecdd5d2ee38e/image.png)

![Screenshot 3](https://szofttech.inf.elte.hu/software-technology-2026/group-08/geeks/-/wikis/uploads/a977d678c31c162e9ea51e9e7756de6b/image.png)


![Screenshot 4](https://szofttech.inf.elte.hu/software-technology-2026/group-08/geeks/-/wikis/uploads/3e1fb4393d07a876eef68e75d2f90c50/Screenshot_2026-05-12_143718.png)

# Gameplay video

- https://youtu.be/LDtidGSBJIM