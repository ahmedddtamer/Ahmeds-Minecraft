<div align="center">

<img src="assets/loading_logo.png" alt="Ahmed's Minecraft" width="720">

# Ahmed's Minecraft

**A basic Minecraft game built from scratch in Python with Pygame and OpenGL.**

Procedurally generated worlds · Survival & Creative modes · Hostile mobs · Day/night cycle · Instant structure building

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Pygame](https://img.shields.io/badge/Pygame-2.x-00AA00)
![OpenGL](https://img.shields.io/badge/PyOpenGL-3.1-5586A4)
![Educational](https://img.shields.io/badge/Purpose-Educational-blue)

</div>

---

## Table of Contents

- [Overview](#overview)
- [Gameplay](#gameplay)
- [Features](#features)
- [Getting Started](#getting-started)
- [Controls](#controls)
- [Game Modes](#game-modes)
- [World Generation](#world-generation)
- [Saving & Worlds](#saving--worlds)
- [Configuration & Modding](#configuration--modding)
- [Project Structure](#project-structure)
- [Technical Overview](#technical-overview)
- [Known Limitations](#known-limitations)
- [Contributing](#contributing)
- [Credits](#credits)
- [Disclaimer](#disclaimer)

---

## Overview

**Ahmed's Minecraft** is a Minecraft-inspired voxel game written entirely in Python (~5,500 lines). It features its own chunked world engine, a multithreaded mesher, a custom terrain generator, a survival system with enemies and hunger, a creative building mode, and a fully custom GUI — all rendered with PyOpenGL on top of Pygame.

It is built on top of [simplecode3's Minecraft-Clone](https://github.com/simplecode3/Minecraft-Clone) voxel engine and extends it with a survival mode, enemies, a creative build menu, a multi-world menu, a day/night cycle, undo, settings and a custom GUI (see [Credits](#credits)).

The project is data-driven: blocks, textures, sounds and the hotbar layout are defined in plain JSON files, so adding a new block takes a few lines and no code changes.

## Gameplay

<!--
HOW TO ADD THE VIDEO (delete this comment afterwards):
1. On GitHub, open README.md and click the pencil icon (Edit).
2. Drag and drop your screen recording into the editor, right under this comment.
   GitHub uploads it and inserts a link on its own line.
3. Commit the change. The video then plays directly on the page.
(Videos must be under 100 MB.)
-->



## Features

### Gameplay
- **Two game modes** — *Survival* (health, hunger, enemies) and *Creative* (free flight, no threats).
- **Multiple worlds** — create, load and delete worlds from an in-game world-select menu.
- **Place and break blocks** with a voxel raycast, block outline highlight, and per-block sounds and break particles.
- **Creative Build menu** — instantly construct a **house**, **tree**, **bridge** or **tower** in front of you.
- **Undo** — revert block edits (and entire structures) with <kbd>Ctrl</kbd>+<kbd>Z</kbd>.
- **Day/night cycle** with a smooth sky-colour gradient, fog that matches the sky, and a night tint.
- **43 block types** including ores, wool in 16 colours, glass, bricks, bookshelf, TNT, crafting table and furnace.

### Survival
- **Health & hunger** system with starvation damage and slow natural regeneration.
- **Two enemy types** that hunt the player, hop over one-block obstacles, take knockback and animate their attacks:
  - **Scout** — fast to kill, light damage.
  - **Brute** — larger, tougher, hits harder.
- **Melee combat** with a first-person animated wooden sword.
- **Burger drops** from defeated enemies, used to restore hunger.
- **Death & respawn** screens, plus a glass **world boundary** and a countdown if you wander out of the map.

### Engine & Technology
- **Chunked world** (16×16×16) with a sparse block store.
- **Multithreaded chunk meshing** (10 worker threads) with debounced rebuilds so mining bursts stay smooth.
- **Face culling, ambient occlusion and directional face shading** baked into the mesh.
- **Frustum culling**, opaque/transparent render passes and VBO-based drawing.
- **Custom glTF 2.0 model loader** for the 3D sword, food and enemy models.
- **Procedural terrain** using layered Perlin noise, worm-tunnel caves and depth-based ore veins.
- **Crash-safe saves** — LZMA-compressed worlds written atomically via a temp file.
- **Polished UI** — pixel-art HUD, hotbar, loading screen, pause/death menus, settings, resizable window and fullscreen.
- **Accessibility options** — high-contrast menus, reduced camera shake, adjustable HUD scale.

## Getting Started

### Requirements

| Requirement | Notes |
|---|---|
| **Python** | 3.10 or newer (developed on Python 3.12) |
| **GPU / drivers** | OpenGL-capable GPU with up-to-date drivers (the game uses the legacy fixed-function OpenGL pipeline) |
| **OS** | Developed on Windows. Linux and macOS should work wherever PyOpenGL and Pygame 2 are supported, but have not been verified |

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/ahmedddtamer/Ahmeds-Minecraft.git
cd Ahmeds-Minecraft

# 2. (Recommended) create a virtual environment
python -m venv venv

# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt
```

### Run

```bash
python __main__.py
```

> The game loads its assets using relative paths. `__main__.py` automatically switches to the project directory, so it can be launched from anywhere.

### Optional: package as a single file

`__main__.py` also supports running from a zipped application. You can bundle the project into a `.pyz` with Python's built-in `zipapp` module:

```bash
python -m zipapp . -o AhmedsMinecraft.pyz
python AhmedsMinecraft.pyz
```

On launch the game extracts itself to a temporary folder and runs from there. Worlds created in that mode are saved inside that temporary folder, so use the regular launch method if you want your worlds to persist.

## Controls

| Action | Input |
|---|---|
| Move | <kbd>W</kbd> <kbd>A</kbd> <kbd>S</kbd> <kbd>D</kbd> |
| Look | Mouse |
| Jump / Fly up | <kbd>Space</kbd> |
| Sprint / Fly down | <kbd>Left Shift</kbd> |
| Crouch (toggle) | <kbd>C</kbd> |
| Toggle flight | <kbd>O</kbd> |
| **Place block** | **Left mouse button** |
| **Break block** | **Right mouse button** |
| Select hotbar slot | <kbd>1</kbd>–<kbd>9</kbd>, <kbd>0</kbd> or mouse wheel |
| Attack *(Survival)* | <kbd>F</kbd> |
| Eat a burger *(Survival)* | <kbd>E</kbd> |
| Open Build menu | <kbd>T</kbd> |
| Undo last edit | <kbd>Ctrl</kbd> + <kbd>Z</kbd> |
| Pause menu | <kbd>Esc</kbd> |
| Toggle fullscreen | <kbd>F11</kbd> |

> **Note:** Mouse buttons are intentionally mapped *place = left, break = right*.

**Default hotbar:** Grass · Stone · Oak Leaves · Dirt · Cobblestone · Oak Planks · Glass · Oak Log · Bricks · Obsidian

## Game Modes

### Survival

| Mechanic | Details |
|---|---|
| Health | 20 points (10 hearts). Regenerates +2 every 15 s while hurt |
| Hunger | 20 points. Drops 1 every 25 s; at 0, you take 1 damage every 8 s |
| Food | Start with 3 burgers. Each restores 6 hunger |
| Attack | <kbd>F</kbd> — 1 damage, 0.45 s cooldown, 3.5-block range, must be facing the target |
| Scout | 5 HP · deals 1 heart of damage |
| Brute | 7 HP · deals 2 hearts of damage · larger hitbox |
| Spawning | Up to 7 enemies, one attempt every 10 s, 12–25 blocks away from the player (35 % chance of a Brute) |
| Drops | Defeated enemies drop a burger |
| Respawn | Returns you to the spawn point with full health and reduced hunger |

### Creative

- Free flight enabled from the start (<kbd>O</kbd> toggles it at any time).
- No enemies, no hunger, no damage.
- Build menu (<kbd>T</kbd>) to drop in ready-made structures:

| Structure | Description |
|---|---|
| **House** | 9×9 starter cabin with windows, a doorway and a pitched plank roof |
| **Tree** | Oak tree with a layered leaf canopy |
| **Bridge** | 5×13 wooden crossing with log supports and railings |
| **Tower** | 7×7 stone lookout with arrow slits and a crenellated top |

Select a structure, click it twice to confirm, then click a surface to place it. Structures are oriented to the direction you are facing and are undone in a single <kbd>Ctrl</kbd>+<kbd>Z</kbd>.

## World Generation

Each new world is generated from a random seed in a few seconds (`128 × 64 × 128` blocks by default):

1. **Heightmap** — multi-octave Perlin noise, generated at low resolution and cubic-upscaled, then Gaussian-smoothed.
2. **Layers** — bedrock (noise-varied), stone, a dirt layer and grass; sand for low-lying areas.
3. **Caves** — connected worm-like tunnels, funnel-shaped surface entrances, and link tunnels that stitch cave systems together.
4. **Ores** — coal, iron, gold and diamond veins distributed by depth, with rarer ores generated deeper.
5. **Boundary** — a continuous 18-block-high glass wall surrounds the map.

The generator is fully vectorised with NumPy for the base terrain, keeping memory flat and generation fast.

## Saving & Worlds

- Worlds are listed in `saves/worlds.json`; each world is stored as a `.ls` file in `saves/`.
- The game **autosaves every 60 seconds**, and on pause-to-menu or quit.
- Saves include blocks, player position/rotation, health, hunger and food.
- Writes are **atomic** (temp file + `os.replace`), so a crash mid-save will not corrupt your world.
- Settings are stored in `saves/settings.json`.

> ⚠️ **Security note:** world files use Python's `pickle` format (LZMA-compressed). Only load `.ls` files that you created yourself or fully trust.

## Configuration & Modding

### In-game settings

Available from the world-select screen: **sound volume**, **mouse sensitivity**, **render distance** (2–8 chunks), **HUD scale** (1–4), **high-contrast menus** and **reduced camera shake**.

### Engine constants — `core/settings.py`

| Setting | Default | Description |
|---|---|---|
| `FPS` | `240` | Frame-rate cap |
| `VSYNC` | `True` | Vertical sync |
| `RENDER_DISTANCE` | `4` | Chunks rendered around the player |
| `DAY_LENGTH_SECONDS` | `360.0` | Length of a full day/night cycle |
| `PLAYER_MOVE_SPEED` | `5` | Blocks per second |
| `PLAYER_REACH` | `5` | Block interaction distance |
| `GRAVITY` | `26.0` | Downward acceleration |
| `LEVEL_SIZE` / `LEVEL_HEIGHT` | `128` / `64` | World dimensions for new worlds |
| `FOG` | `True` | Distance fog |
| `START_FOOD_ITEMS` | `3` | Burgers in a new survival game |

### Adding a block

Drop a JSON file into `assets/blocks/`. The game loads every `.json` file in that folder at startup:

```json
{
  "id": 50,
  "name": "my_block",
  "transparent": false,
  "unbreakable": false,
  "texture": {
    "top":    { "x": 0, "y": 0 },
    "bottom": { "x": 2, "y": 0 },
    "sides":  { "x": 3, "y": 0 }
  },
  "sounds": {
    "break": "stone/stone_break.ogg",
    "place": "stone/stone_place.ogg"
  }
}
```

- `texture` coordinates are tile positions (16×16 px each) in the `assets/terrain.png` atlas. Use `"all"` for a single texture on every face, or `top` / `bottom` / `sides` / `north` / `south` / `east` / `west` for individual faces.
- `sounds` paths are relative to `assets/sounds/`. Omitted sounds fall back to the default stone sounds.
- Use a unique `id`.

### Customising the hotbar

`assets/inv.json` maps hotbar slot index (`"0"`–`"9"`) to a block ID:

```json
{ "0": 2, "1": 1, "2": 18, "3": 3, "4": 4, "5": 5, "6": 20, "7": 17, "8": 45, "9": 49 }
```

## Project Structure

```
.
├── __main__.py            # Entry point (also supports running from a .pyz bundle)
├── game.py                # Application loop: menus, events, update, rendering, saving
├── requirements.txt
├── assets/
│   ├── blocks/            # One JSON definition per block (43 blocks)
│   ├── sounds/            # Break / place / walk sounds per material
│   ├── terrain.png        # Block texture atlas
│   ├── gui.png            # HUD / hotbar sprites
│   ├── font.ttf           # UI font
│   ├── inv.json           # Hotbar layout
│   └── <model folders>/   # glTF models (sword, burger, enemies) with licenses
├── core/
│   ├── level.py           # World container, block access, undo, save/load
│   ├── chunk.py           # Chunk storage and mesh building (AO, face culling)
│   ├── render.py          # Chunk streaming, threaded meshing, day/night, fog
│   ├── terrain.py         # Procedural terrain, caves and ore generation
│   ├── player.py          # Movement, collision, raycasting, hunger/health
│   ├── survival.py        # Hostile mobs and food drops
│   ├── prefabs.py         # House / tree / bridge / tower builders
│   ├── gui.py             # HUD, menus, loading screen, settings UI
│   ├── gltf_model.py      # glTF 2.0 model loader and renderer
│   ├── frustum.py         # View-frustum culling
│   ├── particle.py        # Block-break particles
│   ├── blocks.py          # JSON block registry
│   ├── block.py, AABB.py  # Block helper and collision boxes
│   ├── settings.py        # Tunable constants
│   └── globals.py         # Shared runtime state
└── saves/                 # Created at runtime (worlds and settings)
```

## Technical Overview

| Area | Approach |
|---|---|
| **World storage** | Sparse chunks of 16³ blocks, keyed by chunk coordinate; each chunk holds a `{(x, y, z): block_id}` map |
| **Meshing** | Background worker threads build chunk vertex data (hidden faces are skipped, ambient occlusion and per-face lighting are baked into vertex colours); the main thread uploads at most 4 finished meshes per frame |
| **Rendering** | OpenGL VBOs, frustum culling, separate opaque and alpha-blended passes, linear fog matched to render distance |
| **Block picking** | Voxel grid traversal (DDA) raycast with a 5-block reach |
| **Physics** | Axis-separated AABB collision against the voxel grid, gravity, jumping, crouching under 1-block gaps |
| **Game loop** | Variable-step update and render; a fixed 20 TPS accumulator drives world ticks |
| **Entities** | Hostile mobs use line-of-sight checks, obstacle hopping, knockback and animated attacks; models are loaded from glTF with a block-built fallback |
| **Persistence** | `pickle` + LZMA, written atomically; world index kept in JSON |
| **Undo** | Grouped edit history (last 100 actions) so whole structures revert in one step |

## Known Limitations

This is a learning-oriented, single-player project. Currently:

- There is no multiplayer.
- There is no inventory or crafting — the hotbar is fixed and blocks are unlimited. Crafting tables and furnaces are decorative.
- There are no fluids, natural vegetation or falling-block physics, and TNT does not explode.
- Background music support exists in the code but is disabled and no music track is included.
- Rendering uses the legacy fixed-function OpenGL pipeline, so performance in very large views is limited by Python.

## Contributing

Contributions, bug reports and feature ideas are welcome.

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m "Add my feature"`
4. Push the branch: `git push origin feature/my-feature`
5. Open a Pull Request

Please keep changes focused, and describe how you tested them.

## Credits

**Created by [Ahmed](https://github.com/ahmedddtamer).**

### Base project

Ahmed's Minecraft is based on **[Minecraft-Clone](https://github.com/simplecode3/Minecraft-Clone)** by [SimpleCode](https://simplecode.rf.gd). The base project provides the core voxel engine and the original texture atlas, GUI sprites and sound effects. Thank you to SimpleCode for making it available.

### 3D models

The following models are from [Sketchfab](https://sketchfab.com) and used under the [Creative Commons Attribution 4.0 License (CC BY 4.0)](http://creativecommons.org/licenses/by/4.0/). Their original license files are kept in each model's folder under `assets/`.

- This work is based on ["Minecraft Wooden Sword"](https://sketchfab.com/3d-models/minecraft-wooden-sword-a079d87841f440ea9aa5f98d23916f96) by [EnvyMe2010](https://sketchfab.com/EnvyMe2010) licensed under [CC-BY-4.0](http://creativecommons.org/licenses/by/4.0/) — *first-person weapon*
- This work is based on ["minecraft pixel Burger"](https://sketchfab.com/3d-models/minecraft-pixel-burger-2e7eca95885f4e67a849df6e36831a48) by [Maps](https://sketchfab.com/MapsKurlk) licensed under [CC-BY-4.0](http://creativecommons.org/licenses/by/4.0/) — *food drop*
- This work is based on ["BATIM Tom"](https://sketchfab.com/3d-models/batim-tom-5fb48b7e431148dfa0793a0879d5974d) by [Fazer Bear](https://sketchfab.com/fazer-bear) licensed under [CC-BY-4.0](http://creativecommons.org/licenses/by/4.0/) — *Scout enemy*
- This work is based on ["Endersent ( PLEASE FOLLOW )"](https://sketchfab.com/3d-models/endersent-please-follow-aa7d6b64cfa74828a7703892aedf16af) by [anshrawat14072010](https://sketchfab.com/uTCAMERAMAN) licensed under [CC-BY-4.0](http://creativecommons.org/licenses/by/4.0/) — *Brute enemy*

### Libraries

[Pygame](https://www.pygame.org) · [PyOpenGL](https://pyopengl.sourceforge.net) · [NumPy](https://numpy.org) · [SciPy](https://scipy.org) · [perlin-noise](https://pypi.org/project/perlin-noise/)

## Disclaimer

This is an independent, fan-made project for **educational, non-commercial purposes**. It is **not affiliated with, endorsed by, or associated with Mojang Studios or Microsoft**. *Minecraft* is a trademark of Mojang Studios, and Minecraft-related assets (textures, GUI sprites and sounds inherited from the base project) belong to Mojang Studios. The 3D models listed above remain under their own CC BY 4.0 licenses.
