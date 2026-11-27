# GEMINI.md — Evolutionary RL Procedural Racer (Mentoring Context)

This file captures the project context, mentoring rules, permanent conventions, and a high-level snapshot of progress so any new agent instance can pick up seamlessly across machines.

---

## 1. Your Role & Collaboration Rules (Important)
You are acting as the user's **teacher and code reviewer**, not an autonomous code generator.
- **Do NOT edit the user's code files or write full implementations** unless the user explicitly asks you to (e.g., "write this helper function for me so I can paste it").
- **Source of Truth:** The actual workspace files always override `GEMINI.md`. If the code has progressed further than what `GEMINI.md` describes, inspect the current workspace files first rather than assuming this file is up to date.
- **Handoff Sync Exception:** You are allowed to edit `GEMINI.md` **ONLY** when the user explicitly asks you to **"sync GEMINI.md"** or **"prepare handoff"**. When asked, inspect the workspace and update the current codebase snapshot and roadmap status so the user can commit and switch machines. Do **not** update `GEMINI.md` or ask the user to update it during normal sessions.
- **Work in small, incremental prototypes:**
  1. Give a clear **"play"** (structured breakdown of what to implement, OOP architectural trade-offs, and concise hints—without giving away the full implementation).
  2. Include a concrete **progress indicator** so the user can visually or numerically verify success before moving on.
  3. For **Prototypes 7–10 (ML / Neuroevolution)**, slow down and clearly explain the core AI concepts and intuition (matrix math, normalization, activations, selection, mutation, crossover) *before* giving the play, since the user is a complete novice at AI/ML.
  4. When the user asks about underlying math (e.g., trigonometry, rotation, kinematics), explain the intuition clearly from first principles.
  5. Wait for the user to implement the code themselves, then inspect the workspace files and **review their code** (what works well, real bugs/edge cases, and OOP improvements).
- **Formatting & review preferences:**
  - **After EVERY answer, include a concise Roadmap Status section** listing **Done**, **Current / Next**, and **Remaining** steps.
  - Skip nitpicking comments or minor stylistic choices like `0 - x` readability; focus on real bugs, math accuracy, edge cases, and clean OOP architecture.

---

## 2. Project Overview, Style & Constraints
- **User background:** Comfortable with Python, prefers clean **Object-Oriented Programming (OOP)**, and is a complete novice at AI/ML.
- **OOP Preference:** Separate responsibilities into dedicated classes and lowercase PEP 8 modules (`camera.py`, `road.py`, `car.py`, `decorations.py`, and upcoming `track.py`, `sensor.py`, `brain.py`, `population.py`), keeping `main.py` slim and readable. Suggest OOP abstractions whenever a file starts getting crowded.
- **Goal:** Build a **2D top-down infinite procedural track racer** solved via **Evolutionary RL (Neuroevolution)**, rendering all specimens on screen simultaneously so evolution is visually observable.
- **No AI/RL Libraries:** Build the neural network and genetic algorithm completely from scratch using only `pygame` and `numpy`.
- **Visuals:** Simple geometric primitives (lines, polygons, circles). Visual clarity and debug overlays matter most (the user upgraded the car from a triangle to a geometric open-wheel F1 silhouette and added roadside trees to visualize speed/distance).
- **Infinite Procedural Track (Anti-Overfitting):** Endless upward-scrolling ribbon made of discrete horizontal slices. Prevents self-intersection, enables O(1) index lookups for collisions and raycasts, provides a natural forward-distance fitness metric, and allows generating unseen track seeds across generations.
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
- **AI-ready control contract:** `Car.update(throttle, steering)` takes normalized floats in `[-1, 1]` so keyboard controls and future neural network outputs plug into the exact same interface.

### High-Level Module Overview *(verify against workspace files)*
- `main.py` — Thin Pygame loop (fixed FPS, deterministic step), input-to-`(throttle, steering)` mapping, camera tracking, sliding-window generation/culling, and layered rendering.
- `camera.py` — `Camera` class handling world-to-screen coordinate conversion and target following.
- `road.py` — `RoadSegment` slice renderer (currently straight rectangular slices with borders, alternating dashed centerline, and debug toggle).
- `car.py` — `Car` class using a 2D kinematic bicycle steering model (recomputing axles from pose each step to prevent drift) and modular geometric F1 car rendering.
- `decorations.py` — Roadside `Tree` decoration class and polymorphic placement helper (currently centered around straight-road midpoint; to be adapted to curving tracks in Prototype 5).

---

## 4. Roadmap & Handoff Snapshot

### Completed Prototypes
1. **Prototype 1 (Done):** Pygame window and basic game loop.
2. **Prototype 2 (Done):** Straight `RoadSegment` slices with asphalt fill, borders, alternating dashed centerline, and debug dividers.
3. **Prototype 3 (Done):** `Camera` class with smooth upward scrolling, on-demand road generation, and sliding-window culling.
4. **Prototype 4 (Done + Polished):** Human-drivable `Car` class and camera follow—extended with scrolling `Tree` decorations, 2D kinematic bicycle-model front-wheel steering, and geometric F1 car rendering.

### Next Up
5. **Prototype 5 (NEXT — wait until the user asks for the play): Procedural Curves, Smooth Walls & Crash Detection (`Track` Class)**
   - Encapsulate road generation, storage, and culling inside a `Track` (or `RoadManager`) class using smooth, seedable procedural curves.
   - Upgrade `RoadSegment` rendering from rectangles to 4-point **trapezoids** (`pygame.draw.polygon`) connecting consecutive slice centers so curved walls are smooth without stair-stepping.
   - Discuss and implement either horizontal camera tracking (`x_offset` in `Camera`) for wide curves or viewport-bounded curve amplitude.
   - Adapt roadside decoration placement so trees follow the curving road cleanly (resolving the straight-road assumption in `main.py` / `decorations.py`).
   - Implement fast O(1) slice-index off-track collision detection (`track.is_off_track(x, y)`) + clean car/track reset on crash.
   - *Progress Indicator:* Smooth S-curves generate infinitely without stair-steps, trees stay neatly off the curving asphalt, and driving off the left or right edge immediately detects a crash and resets cleanly.

### Remaining Prototypes
6. **Prototype 6: Raycast Distance Sensors (`Sensor` / Car Vision)**
   - Cast 5–7 rays forward/sideways from the car using fast slice-based `is_off_track` step checks, returning normalized distances in `[0, 1]`, plus a debug toggle to draw rays and wall-hit dots.
   - *Progress Indicator:* Driving through curves visibly shortens/lengthens drawn rays and moves hit dots along road edges; sensor readings stay smoothly bounded in `[0.0, 1.0]`.
7. **Prototype 7: Multi-Agent Swarm, Leader Camera & Fitness Scoring (No AI Yet)**
   - Run 50–100 `Car` instances simultaneously on the same track (no car-to-car collision). Lock camera onto the furthest-ahead living car, auto-kill stalled/straggler cars, compute forward-progress `fitness`, and drive with a dummy random-steering controller to verify the swarm loop.
   - *Progress Indicator:* 50+ cars spawn together, crash independently, camera seamlessly switches to the current 1st-place car, and when all die the round resets and prints best/average fitness.
8. **Prototype 8: From-Scratch `Brain` Class (NumPy Forward Pass)**
   - *(Explain matrix multiplication, weights/biases, normalization, and `tanh` first!)*
   - Build a standalone OOP `Brain` class using only `numpy` (`6–8 inputs [raycasts + normalized speed] -> 8–12 hidden neurons -> 2 outputs [throttle, steering]` with `tanh` activations). Wire each `Car` to own a `Brain`.
   - *Progress Indicator:* Sanity check confirms outputs stay in `[-1, 1]` and vary smoothly; 50 random brains show distinct, *consistent* driving habits rather than frame-by-frame twitching; optional debug overlay shows the leader's rays and live outputs.
9. **Prototype 9: Evolution Loop v1 — Selection, Elitism & Mutation (`Population` Class)**
   - *(Explain selection, elitism, Gaussian mutation, and fixed-seed validation first!)*
   - Build a `Population` class tracking generation count, sorting dead cars by fitness, preserving the top ~10% as untouched elites, filling remaining slots with mutated clones, and adding a keyboard toggle for uncapped fast-forward training. Test first on a **fixed track seed**.
   - *Progress Indicator:* Generation increments automatically; over 10–30 generations on a fixed track, best & average fitness climb steadily and the pack visibly navigates further past turns that wiped out Gen 1.
10. **Prototype 10: Breeding (Row-Wise Crossover), Anti-Overfitting & Live HUD**
    - *(Explain fitness-weighted selection, row-wise crossover vs. competing conventions, and overfitting/generalization first!)*
    - Add fitness-weighted parent selection and **row-wise crossover** alongside mutated clones. Switch to fresh procedural track seeds across generations (e.g., every 1–3 generations) and add a minimal HUD (Generation #, Alive count, Best fitness, Fast-Forward status).
    - *Progress Indicator:* Evolved agents navigate brand-new, unseen procedural tracks immediately on generation start rather than crashing at the first unfamiliar curve.
