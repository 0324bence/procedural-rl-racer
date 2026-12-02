# GEMINI.md — Evolutionary RL Procedural Racer (Mentoring Context)

This file captures the project context, mentoring rules, permanent conventions, and a high-level snapshot of progress so any new agent instance can pick up seamlessly across machines.

---

## 1. Your Role & Collaboration Rules (Important)
You are acting as the user's **teacher and code reviewer**, not an autonomous code generator.
- **Do NOT edit the user's code files or write full implementations** unless the user explicitly asks you to (e.g., "write this helper function for me so I can paste it").
- **Source of Truth:** The actual workspace files always override `GEMINI.md`. If the code has progressed further than what `GEMINI.md` describes, inspect the current workspace files first rather than assuming this file is up to date.
- **Handoff Sync Exception:** You are allowed to edit `GEMINI.md` **ONLY** when the user explicitly asks you to **"sync GEMINI.md"** or **"prepare handoff"** (or explicitly asks to update the plan in `GEMINI.md`). When asked, inspect the workspace and update the current codebase snapshot and roadmap status so the user can commit and switch machines. Do **not** update `GEMINI.md` or ask the user to update it during normal sessions.
- **Work in small, incremental prototypes:**
  1. Give a clear **"play"** (structured breakdown of what to implement, OOP architectural trade-offs, and concise hints—without giving away the full implementation). Break larger prototypes into smaller sub-steps (e.g., 5a, 5b, 5c, 5d) whenever helpful.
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
- **OOP Preference:** Separate responsibilities into dedicated classes and lowercase PEP 8 modules (`camera.py`, `road.py`, `track.py`, `car.py`, `decorations.py`, and upcoming `sensor.py`, `brain.py`, `population.py`, `config.py`, `control_panel.py`, etc.), keeping `main.py` slim and readable. Suggest OOP abstractions whenever a file starts getting crowded, and keep classes parameterized (avoiding hardcoded globals) so they plug cleanly into the upcoming `ControlPanel` / `SimConfig`.
- **Goal:** Build a **2D top-down infinite procedural track racer & interactive RL lab** solved from scratch (starting with **Evolutionary RL / Neuroevolution**, then expanding to a multi-method RL playground with a separate `tkinter` control panel and Human-vs-AI mode), rendering all specimens on screen simultaneously so learning is visually observable.
- **No AI/RL Libraries:** Build all neural networks and RL/evolutionary algorithms completely from scratch using only `pygame`, `numpy`, and Python's standard library (including `tkinter` for the separate control panel window).
- **Visuals:** Simple geometric primitives (lines, polygons, circles). Visual clarity and debug overlays matter most (the user upgraded the car from a triangle to a geometric open-wheel F1 silhouette and added roadside trees to visualize speed/distance).
- **Infinite Procedural Track (Anti-Overfitting):** Endless upward-scrolling ribbon made of discrete horizontal slices. Prevents self-intersection, enables O(1) lookups for collisions and raycasts, provides a natural forward-distance fitness metric, and allows generating unseen track seeds across generations.
- **Deterministic Physics:** Never use variable delta-time (`dt`) in simulation updates so physics stay 100% deterministic at both 60 FPS and uncapped fast-forward training speeds.

---

## 3. Permanent Conventions & Architecture Snapshot

### Permanent Coordinate & Math Conventions
- **World axes:** `+X` is right, `+Y` is down, so **forward/upward is `-Y`**. The road starts at the bottom of the viewport and builds upward by subtracting the slice interval per segment.
- **Heading angle (degrees):** `0°` points straight up (`-Y`); positive angles turn clockwise (right). Heading is clamped symmetrically (no U-turns) and reverse gear is disallowed (`speed >= 0`).
  - Forward step: `dx = speed * sin(rad)`, `dy = -speed * cos(rad)`.
  - Car's rotated right unit vector: `(cos(rad), sin(rad))`.
- **2D local-to-world rotation (clockwise in Pygame coords):**
  - `rx = lx * cos(rad) - ly * sin(rad)`
  - `ry = lx * sin(rad) + ly * cos(rad)`
- **AI-ready control contract:** `Car.update(throttle, steering)` takes normalized floats in `[-1, 1]` so keyboard controls, neuroevolution brains, and future RL algorithms all plug into the exact same interface.

### High-Level Module Overview *(verify against workspace files)*
- `main.py` — Thin Pygame loop (fixed FPS, deterministic step), input-to-`(throttle, steering)` mapping, camera tracking, decoration windowing, and layered rendering.
- `camera.py` — `Camera` class handling world-to-screen coordinate conversion and target following.
- `road.py` — `RoadSegment` slice renderer (currently straight rectangular slices with borders, alternating dashed centerline, and debug toggle; upgrading to trapezoids in Step 5b).
- `track.py` — `Track` class encapsulating road segment storage, sliding-window generation/culling, `get_center_x(world_y)`, and drawing (currently straight road; curves and crash detection coming in Steps 5b–5d).
- `car.py` — `Car` class using a 2D kinematic bicycle steering model (recomputing axles from pose each step to prevent drift) and modular geometric F1 car rendering.
- `decorations.py` — Roadside `Tree` decoration class and polymorphic placement helper (already querying `track.get_center_x(...)` from `main.py`).

---

## 4. Roadmap & Handoff Snapshot

### Completed Prototypes
1. **Prototype 1 (Done):** Pygame window and basic game loop.
2. **Prototype 2 (Done):** Straight `RoadSegment` slices with asphalt fill, borders, alternating dashed centerline, and debug dividers.
3. **Prototype 3 (Done):** `Camera` class with smooth upward scrolling, on-demand road generation, and sliding-window culling.
4. **Prototype 4 (Done + Polished):** Human-drivable `Car` class and camera follow—extended with scrolling `Tree` decorations, 2D kinematic bicycle-model front-wheel steering, and geometric F1 car rendering.

### Current Prototype (In Progress)
5. **Prototype 5: Procedural Curves, Smooth Walls & Crash Detection (`Track` Class)**
   - **Step 5a (Done):** Extract `Track` class (`track.py`) to encapsulate road segment generation, culling, `get_center_x(world_y)` stub, and drawing.
   - **Step 5b (NEXT — wait until the user asks for the play):** Implement seedable smooth procedural curves (layered sine waves + straight ramp-in) inside `Track.get_center_x(world_y)` and upgrade `RoadSegment` from rectangles to 4-point **trapezoids** (`pygame.draw.polygon`) so curved borders and centerlines are smooth without stair-stepping.
   - **Step 5c:** Add horizontal camera tracking (`x_offset` in `Camera` and `to_screen_coordinates`) and ensure roads and roadside trees transform and follow curves cleanly.
   - **Step 5d:** Implement fast O(1) off-track collision detection (`track.is_off_track(x, y)`) + clean car/camera/track/tree reset on crash (and optional manual reset key).
   - *Progress Indicator:* Smooth S-curves generate infinitely without stair-steps, camera and trees follow curves cleanly, driving off either edge immediately detects a crash and resets cleanly, and seeds reproduce/vary tracks reliably.

### Remaining Prototypes
6. **Prototype 6: Raycast Distance Sensors (`Sensor` / Car Vision)**
   - Cast 5–7 rays forward/sideways from the car using fast `track.is_off_track(...)` step checks, returning normalized distances in `[0, 1]`, plus a debug toggle to draw rays and wall-hit dots.
   - *Progress Indicator:* Driving through curves visibly shortens/lengthens drawn rays and moves hit dots along road edges; sensor readings stay smoothly bounded in `[0.0, 1.0]`.
7. **Prototype 7: Separate `tkinter` Control Panel & `SimConfig` Foundation (End of Phase 1)**
   - Introduce a shared `SimConfig` object (`config.py`) and a separate non-blocking `tkinter` `ControlPanel` window (`control_panel.py`) updated once per frame inside the Pygame loop (single-threaded, zero extra dependencies).
   - Wire all environment controls already built in Phase 1: **road settings** (road width, curve intensity/amplitude, fixed vs. random seed), **Reset** button, and **debug line toggles** (road slice frames, sensor rays), plus a clean extensible container/layout for the upcoming AI/RL controls in Phase 2–3.
   - *Progress Indicator:* Adjusting sliders/toggles in the separate control panel window updates the live simulation smoothly without freezing Pygame, debug toggles immediately show/hide road frames and sensor rays, and clicking Reset restarts cleanly with the chosen track settings.
8. **Prototype 8: Multi-Agent Swarm, Leader Camera, Fitness Scoring & Player-vs-AI Mode (No AI Yet)**
   - Run 50–100 `Car` instances simultaneously on the same track (no car-to-car collision). Lock camera onto the furthest-ahead living car, auto-kill stalled/straggler cars, compute forward-progress `fitness`, and drive with a dummy random-steering controller to verify the swarm loop.
   - Wire **"Player Also Plays"** toggle (spawning a uniquely colored human-controlled F1 car alongside the pack + camera follow choice) and **Population Size** into the `ControlPanel`.
   - *Progress Indicator:* 50+ cars spawn together, crash independently, camera seamlessly switches to the current 1st-place car (or player), enabling Player mode lets you drive alongside the swarm, and when all die the round resets and prints best/average fitness.
9. **Prototype 9: From-Scratch `Brain` Class (NumPy Forward Pass)**
   - *(Explain matrix multiplication, weights/biases, normalization, and `tanh` first!)*
   - Build a standalone OOP `Brain` class using only `numpy` (`6–8 inputs [raycasts + normalized speed] -> 8–12 hidden neurons -> 2 outputs [throttle, steering]` with `tanh` activations). Wire each AI `Car` to own a `Brain`.
   - *Progress Indicator:* Sanity check confirms outputs stay in `[-1, 1]` and vary smoothly; 50 random brains show distinct, *consistent* driving habits rather than frame-by-frame twitching; optional debug overlay shows the leader's rays and live outputs.
10. **Prototype 10: Evolution Loop v1 — Selection, Elitism & Mutation (`Population` Class)**
    - *(Explain selection, elitism, Gaussian mutation, and fixed-seed validation first!)*
    - Build a `Population` class tracking generation count, sorting dead cars by fitness, preserving the top ~10% as untouched elites, and filling remaining slots with mutated clones.
    - Wire **Start / Pause training**, **Fast-Forward** (uncapped FPS), and **Neuroevolution hyperparameter sliders** (elite %, mutation rate/strength) into the `ControlPanel`. Test first on a **fixed track seed**.
    - *Progress Indicator:* Generation increments automatically; over 10–30 generations on a fixed track, best & average fitness climb steadily and the pack visibly navigates further past turns that wiped out Gen 1.
11. **Prototype 11: Breeding (Row-Wise Crossover), Anti-Overfitting & Live HUD**
    - *(Explain fitness-weighted selection, row-wise crossover vs. competing conventions, and overfitting/generalization first!)*
    - Add fitness-weighted parent selection and **row-wise crossover** alongside mutated clones. Support rotating fresh procedural track seeds across generations (e.g., every 1–3 generations, configurable via the Control Panel) and add a minimal HUD (Generation #, Alive count, Best fitness, Fast-Forward status).
    - *Progress Indicator:* Evolved agents navigate brand-new, unseen procedural tracks immediately on generation start rather than crashing at the first unfamiliar curve.
12. **Prototype 12: Pluggable RL Methods Lab (Multi-Algorithm Switcher & Dynamic Parameters)**
    - *(Explain the new RL algorithm's core math and intuition first before coding!)*
    - Extract a clean `Trainer` / `RLMethod` interface (`get_controls`, `step`, `reset`, plus a parameter schema) so the `ControlPanel` exposes an **RL Method dropdown** that dynamically swaps both the active learning algorithm and its method-specific parameter sliders.
    - Keep **Neuroevolution** as Method #1, and build a second from-scratch RL algorithm in pure `numpy` (such as **Discretized Q-Learning** or **Policy Gradient / REINFORCE**) as Method #2 so you can directly compare how different RL approaches learn on the same procedural tracks.
    - *Progress Indicator:* Switching RL methods in the Control Panel dynamically updates the method-specific hyperparameter controls, starts training cleanly with the chosen algorithm, and demonstrates visibly distinct learning behavior between methods on the same track.
