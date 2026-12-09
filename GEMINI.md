# GEMINI.md — Evolutionary RL Procedural Racer (Mentoring Context)

This file captures the project context, mentoring rules, permanent conventions, and a high-level snapshot of progress so any new agent instance can pick up seamlessly across machines.

---

## 1. Your Role & Collaboration Rules (Important)
You are acting as the user's **teacher and code reviewer**, not an autonomous code generator.
- **Do NOT edit the user's code files or write full implementations** unless the user explicitly asks you to (e.g., "write this helper function for me so I can paste it").
- **Source of Truth:** The actual workspace files always override `GEMINI.md`. If the code has progressed further than what `GEMINI.md` describes, inspect the current workspace files first rather than assuming this file is up to date.
- **Handoff Sync Exception:** You are allowed to edit `GEMINI.md` **ONLY** when the user explicitly asks you to **"sync GEMINI.md"** or **"prepare handoff"** (or explicitly asks to update the plan/progress in `GEMINI.md`). When asked, inspect the workspace and update the current codebase snapshot and roadmap status so the user can commit and switch machines. Do **not** update `GEMINI.md` or ask the user to update it during normal sessions.
- **Work in small, incremental prototypes:**
  1. Give a clear **"play"** (structured breakdown of what to implement, OOP architectural trade-offs, and concise hints—without giving away the full implementation). Break larger prototypes into smaller sub-steps (e.g., 8a, 8b, 8c, 8d) with frequent review checkpoints.
  2. Include a concrete **progress indicator** so the user can visually or numerically verify success before moving on.
  3. For **ML / RL phases (Prototypes 8–12)**, slow down and clearly explain the core AI concepts and intuition (matrix math, normalization, activations, selection, mutation, crossover, Q-learning / policy gradients, etc.) *before* giving the play, since the user is a complete novice at AI/ML.
  4. When the user asks about underlying math (e.g., trigonometry, rotation, kinematics), explain the intuition clearly from first principles.
  5. Wait for the user to implement the code themselves, then inspect the workspace files and **review their code** (what works well, real bugs/edge cases, and OOP improvements).
- **Formatting & review preferences:**
  - **After EVERY answer, include a concise Roadmap Status section** listing **Done**, **Current / Next**, and **Remaining** steps.
  - Skip nitpicking comments or minor stylistic choices like `0 - x` readability; focus on real bugs, math accuracy, edge cases, and clean OOP architecture.

---

## 2. Project Overview, Style & Constraints
- **User background:** Comfortable with Python, prefers clean **Object-Oriented Programming (OOP)**, and is a complete novice at AI/ML.
- **OOP Preference:** Separate responsibilities into dedicated classes, lowercase PEP 8 modules, and clean packages (`controller/`), keeping `main.py` slim and readable. Use focused `@dataclass` sub-configs inside `SimConfig` as the single source of truth rather than duplicating hardcoded global flags across classes.
- **Goal:** Build a **2D top-down infinite procedural track racer & interactive RL lab** solved from scratch (starting with **Evolutionary RL / Neuroevolution**, then expanding to a multi-method RL playground with a separate `tkinter` control panel and Human-vs-AI mode), rendering all specimens on screen simultaneously so learning is visually observable.
- **No AI/RL Libraries:** Build all neural networks and RL/evolutionary algorithms completely from scratch using only `pygame`, `numpy`, and Python's standard library (including `tkinter` for the separate control panel window).
- **Visuals:** Simple geometric primitives (lines, polygons, circles). Visual clarity and debug overlays matter most (open-wheel geometric F1 car silhouette, roadside trees, debug overlays for road slices, car hitbox, and sensor rays).
- **Infinite Procedural Track (Anti-Overfitting):** Endless upward-scrolling ribbon made of discrete horizontal trapezoid slices with slope-compensated perpendicular width, controlled width fluctuation, and zero-overshoot cosine-wave curves. Enables O(1) collision and raycast queries, natural forward-distance fitness, and reproducible/varied seeds.
- **Deterministic Physics:** Never use variable delta-time (`dt`) in simulation updates so physics stay 100% deterministic at both 60 FPS and uncapped fast-forward training speeds.

---

## 3. Permanent Conventions & Architecture Snapshot

### Permanent Coordinate, Math & Design Conventions
- **World axes:** `+X` is right, `+Y` is down, so **forward/upward is `-Y`**. The road starts at the bottom of the viewport and builds upward by subtracting the slice interval per segment.
- **Heading angle (degrees):** `0°` points straight up (`-Y`); positive angles turn clockwise (right). Heading is clamped symmetrically (no U-turns) and reverse gear is disallowed (`speed >= 0`).
  - Forward step: `dx = speed * sin(rad)`, `dy = -speed * cos(rad)`.
  - Car's rotated right unit vector: `(cos(rad), sin(rad))`.
- **2D local-to-world rotation (clockwise in Pygame coords):**
  - `rx = lx * cos(rad) - ly * sin(rad)`
  - `ry = lx * sin(rad) + ly * cos(rad)`
- **AI-ready controller contract:** `Car.update(throttle, steering)` takes normalized floats in `[-1, 1]`. Controllers live in the `controller/` package, inherit from `CarController(ABC)` (`get_controls(car) -> tuple[float, float]`), use `from __future__ import annotations` + `TYPE_CHECKING` for `Car` type hints without circular imports, declare metadata/parameters (`KEY`, `NAME`, `DESCRIPTION`, `SWARM_SELECTABLE`, `PARAMS` using `SliderParam`/`NumberParam`/`BoolParam`), accept a uniform `settings: dict | None` constructor, and auto-register via `__init_subclass__` + `pkgutil` discovery in `controller/__init__.py`.
- **Config & Control Panel rules:**
  - `SimConfig` (focused sub-config dataclasses in `config.py`) is the single source of truth; simulation classes receive sub-configs directly (no syncing duplicate class globals in `main.py`).
  - Outcome-affecting numeric/seed/controller settings apply on **Reset** (with a pending-changes indicator) and are **disabled while a race is running**.
  - Optional settings persistence via `SettingsStore` (`settings_store.py` -> gitignored `settings.json`) saves/loads track, swarm, debug, selected controller, and per-controller settings with safe fallback coercion.
  - Any UI control with a keyboard shortcut displays the key in its label (e.g., `Reset (R)`, `Sensor Rays (S)`).
  - Closing either the Pygame window or the `tkinter` Control Panel closes both cleanly.
  - Race start rule: starts on first `Up` arrow when a human plays; starts via an explicit `Start (Space)` button in AI-only mode.
- **Swarm-safe culling:** Road segments and trees are culled relative to the lowest (furthest-behind) alive car (`keep_below_y`), not just the camera, so trailing cars never lose the road underneath them when a leader crashes ahead.

### High-Level Module Overview *(verify against workspace files)*
- `main.py` — Thin Pygame loop (High-DPI aware on Windows, fixed FPS, deterministic step), `SettingsStore` startup load & callbacks, auto-discovered controller swarm spawning, race state machine (`"ready"` / `"running"` / `"crashed"`), swarm update/leader selection, trailing-car-safe tree culling, layered rendering, and paired shutdown with `ControlPanel`.
- `config.py` — Focused `@dataclass` sub-configs (`TrackConfig`, `SwarmConfig`, `ControllerConfig`, `DebugConfig`, `SimConfig` with in-place `reset_to_defaults()`).
- `settings_store.py` — `SettingsStore` handling optional JSON persistence (`settings.json`) for all `SimConfig` sections, selected controller, and per-controller parameters with safe type/range coercion and fallback defaults.
- `control_panel.py` — Separate 2-column non-blocking `tkinter` / `ttk` Control Panel spawned to the right of Pygame. Left column: Track/Swarm direct-click sliders, seed controls, `Start (Space)` / `Reset (R)`, debug toggles, and throttled real-time leader telemetry (status, alive count, fitness, speed, 7 sensor bars). Right column: auto-populated Controller dropdown, live description, dynamically generated controller parameter controls (sliders, numeric entries, checkboxes), and `Save Settings` / `Restore Defaults`. Locks all outcome-affecting controls while racing.
- `camera.py` — `Camera` class handling X/Y world-to-screen coordinate conversion and target following.
- `road.py` — `RoadSegment` 4-point trapezoid slice renderer with borders, alternating dashed centerline, and optional frame debug line.
- `track.py` — `Track` class encapsulating seedable zero-overshoot procedural curves, controlled perpendicular width fluctuation with slope compensation, O(1) `is_off_track(x, y)` and vectorized `get_margins_array(xs, ys)`, sliding-window generation/culling (`keep_below_y`), and off-screen-culled drawing.
- `car.py` — `Car` class with 2D kinematic bicycle steering, 4-corner bounding-box collision & crash darkening/locking, forward-progress fitness & stall-kill detection, customizable `body_color`, `Sensor` & `CarController` composition, and geometric F1 car rendering.
- `sensor.py` — Vectorized NumPy `Sensor` class casting 7 rays from 1/4 car length ahead of center in a single broadcast pass with linear zero-crossing wall interpolation, returning normalized `[0.0, 1.0]` distances (`dist / max_distance`) and color-graded debug ray rendering.
- `decorations.py` — Roadside `Tree` class and polymorphic placement helper adapting to curving road width/center.
- `controller/` — Python package (`__init__.py` auto-discovering modules via `pkgutil`, `base.py` with `CarController` ABC & `__init_subclass__` registry, `params.py` with `ParamSpec`/`SliderParam`/`NumberParam`/`BoolParam`, `dummy.py` with `DummyController`, `test.py` with heuristic `TestController`; upcoming `human.py`, `brain.py`, and future RL controllers).

---

## 4. Roadmap & Handoff Snapshot

### Completed Prototypes (Phase 1 Complete!)
1. **Prototype 1 (Done):** Pygame window and basic game loop.
2. **Prototype 2 (Done):** Straight `RoadSegment` slices with asphalt fill, borders, alternating dashed centerline, and debug dividers.
3. **Prototype 3 (Done):** `Camera` class with smooth upward scrolling, on-demand road generation, and sliding-window culling.
4. **Prototype 4 (Done + Polished):** Human-drivable `Car` class and camera follow—extended with scrolling `Tree` decorations, 2D kinematic bicycle-model front-wheel steering, and geometric F1 car rendering.
5. **Prototype 5 (Done):** Procedural curves (`Track` class), constant/controlled-width trapezoid `RoadSegment` slices, horizontal + vertical camera tracking, curving trees, 4-corner collision hitbox (with debug toggle), crash darkening/locking, and manual Reset.
6. **Prototype 6 (Done + Vectorized):** `Sensor` raycast vision (7 rays, 300 px range, single-pass vectorized NumPy sampling + linear zero-crossing interpolation, normalized `dist / max_dist` readings, color-graded rays & hit dots).
7. **Prototype 7 (Done):** Separate High-DPI `tkinter` `ControlPanel` & `SimConfig` foundation (`TrackConfig`, `DebugConfig`, direct-click sliders, Reset/seed locking, paired window shutdown, shortcut labels, input locking while racing, and real-time telemetry).

### Current Prototype (Phase 2 — In Progress)
8. **Prototype 8: Multi-Agent Swarm, Dynamic Controller Lab, Fitness Scoring & Player-vs-AI Mode (No AI Yet)**
   - **Step 8a (Done):** Added `fitness` tracking, stall-kill detection, and customizable `body_color` to `Car`.
   - **Step 8b (Done):** Created `controller/` package (`CarController` ABC + `DummyController`), multi-car swarm, leader camera & telemetry, layered draw order (leader on top with sensors), and trailing-car-safe `keep_below_y` road/tree culling.
   - **Step 8c (Done):** Added `SwarmConfig` (`population_size`), Population Size slider (locked while racing, applied on Reset), `Start (Space)` button, live Alive/Fitness telemetry, vectorized NumPy sensor raycasting (`sensor.py` + `track.get_margins_array`), and heuristic `TestController`.
   - **Step 8d–8f (Done):** Added auto-discovered controller registry (`__init_subclass__` + `pkgutil`), declarative `ParamSpec` schema (`SliderParam`, `NumberParam`, `BoolParam`), `ControllerConfig`, 2-column `ControlPanel` (dynamic controller dropdown, live description, auto-generated per-controller parameter controls, race locking), and optional JSON persistence via `SettingsStore` (`Save Settings` / `Restore Defaults` -> gitignored `settings.json`).
   - **Step 8g (NEXT):** Add **"Player Also Plays"** mode (`HumanController` in `controller/human.py` with `SWARM_SELECTABLE = False`, distinctly colored human F1 car alongside the swarm, race start on `Up` when player participates vs. `Start (Space)` when AI-only, plus Follow Leader vs. Follow Player camera choice).
   - *Progress Indicator:* Configurable population and selectable controller spawn together with custom/persisted settings, crash/stall independently, camera switches seamlessly to the leader (or player), AI-only mode starts via `Start (Space)`, Player mode lets you race alongside the swarm starting on `Up`, and round end reports best/average fitness cleanly.

### Remaining Prototypes
9. **Prototype 9: From-Scratch `Brain` Class (NumPy Forward Pass)**
   - *(Explain matrix multiplication, weights/biases, normalization, and `tanh` first!)*
   - Build a standalone OOP `Brain` / `BrainController` class using only `numpy` (`8 inputs [7 raycasts + normalized speed] -> 8–12 hidden neurons -> 2 outputs [throttle, steering]` with `tanh` activations). Wire each AI `Car` to own a `BrainController`.
   - *Progress Indicator:* Sanity check confirms outputs stay in `[-1, 1]` and vary smoothly; 50 random brains show distinct, *consistent* driving habits rather than frame-by-frame twitching; leader rays and live telemetry reflect active driving decisions.
10. **Prototype 10: Evolution Loop v1 — Selection, Elitism & Mutation (`Population` Class)**
    - *(Explain selection, elitism, Gaussian mutation, and fixed-seed validation first!)*
    - Build a `Population` class tracking generation count, sorting dead cars by fitness, preserving the top ~10% as untouched elites, and filling remaining slots with mutated clones.
    - Wire **Start / Pause training**, **Fast-Forward** (uncapped FPS), and **Neuroevolution hyperparameter sliders** (elite %, mutation rate/strength) into the `ControlPanel`. Test first on a **fixed track seed**.
    - *Progress Indicator:* Generation increments automatically; over 10–30 generations on a fixed track, best & average fitness climb steadily and the pack visibly navigates further past turns that wiped out Gen 1.
11. **Prototype 11: Breeding (Row-Wise Crossover), Anti-Overfitting & Live HUD**
    - *(Explain fitness-weighted selection, row-wise crossover vs. competing conventions, and overfitting/generalization first!)*
    - Add fitness-weighted parent selection and **row-wise crossover** alongside mutated clones. Support rotating fresh procedural track seeds across generations (e.g., every 1–3 generations, configurable via the Control Panel) and add a minimal HUD / telemetry panel (Generation #, Alive count, Best fitness, Fast-Forward status).
    - *Progress Indicator:* Evolved agents navigate brand-new, unseen procedural tracks immediately on generation start rather than crashing at the first unfamiliar curve.
12. **Prototype 12: Pluggable RL Methods Lab (Multi-Algorithm Switcher & Dynamic Parameters)**
    - *(Explain the new RL algorithm's core math and intuition first before coding!)*
    - Build on the existing `ParamSpec` + 2-column `ControlPanel` registry architecture to extract a clean `Trainer` / `RLMethod` interface (`get_controls`, `step`, `reset`, plus declarative parameters) so the Control Panel dynamically swaps both the active learning algorithm and its method-specific hyperparameters.
    - Keep **Neuroevolution** as Method #1, and build a second from-scratch RL algorithm in pure `numpy` (such as **Discretized Q-Learning** or **Policy Gradient / REINFORCE**) as Method #2 so you can directly compare how different RL approaches learn on the same procedural tracks.
    - *Progress Indicator:* Switching RL methods in the Control Panel dynamically updates the method-specific hyperparameter controls, starts training cleanly with the chosen algorithm, and demonstrates visibly distinct learning behavior between methods on the same track.
