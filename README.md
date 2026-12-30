# Procedural 2D Racer & RL Lab

[![lang](https://img.shields.io/badge/lang-hu-green.svg)](https://github.com/0324bence/procedural-rl-racer/blob/main/README.hu.md)

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/) [![Pygame](https://img.shields.io/badge/Pygame-2.6-2C8EBB)](https://www.pygame.org/) [![NumPy](https://img.shields.io/badge/NumPy-2.x-013243?logo=numpy&logoColor=white)](https://numpy.org/) ![Status](https://img.shields.io/badge/Status-In_Progress-yellow.svg)

## Overview

Can an AI learn to race on an endless, unseen procedural track completely from scratch — without any machine learning libraries?

This project is an interactive **2D top-down procedural track racer and reinforcement learning playground** built in Python using only `pygame`, `numpy`, and the standard library (`tkinter`). An entire swarm of cars races simultaneously on screen so driving behavior, sensor feedback, and learning progress can be observed in real time — alongside an optional **Human-vs-AI** mode.

## Key Features

- **Infinite Procedural Tracks:** Endless upward-scrolling trapezoid ribbon made of zero-overshoot cosine-wave curves, slope-compensated fluctuating road widths, reproducible/random seeds, and O(1) off-track collision checks.
- **Deterministic F1 Physics & Raycast Vision:** Fixed-step 2D kinematic bicycle steering (identical behavior at 60 FPS and fast-forward speeds), 4-corner collision hitboxes, stall-kill detection, and vectorized 7-ray sensor vision returning normalized `[0, 1]` wall distances.
- **Swarm & Human-vs-AI Racing:** Simulate up to 100 cars at once using auto-discovered pluggable controllers (`Dummy`, `Heuristic Test`, and upcoming neural/RL agents) — or enable **Player Also Plays** to race alongside the swarm with the arrow keys.
- **Live Control Panel & Persistence:** Separate non-blocking High-DPI `tkinter` panel with track/swarm sliders, seed locking, dynamic per-controller settings, debug overlays (road frames, hitboxes, sensor rays), live leader/player telemetry, and optional `settings.json` persistence.
- **From-Scratch Neural Networks (In Progress):** Pure-Python feedforward network (`Neuron` → `Layer` → `NeuralNetwork`) built with explicit loops and zero ML frameworks, serving as the foundation for Neuroevolution and pluggable RL algorithms.

## Running the Project

```bash
pip install -r requirements.txt
python main.py
```

**Shortcuts:** `Space` Start AI swarm · `Up` / Arrow keys Drive (in Player mode) · `R` Reset · `D` Road frames · `H` Hitbox · `S` Sensor rays · `Esc` Quit

## Roadmap

- [x] **Core Simulator:** Infinite procedural track, F1 kinematic physics, 4-corner collision, vectorized 7-ray sensors, and live `tkinter` Control Panel.
- [x] **Swarm & Controller Lab:** Multi-agent swarm, auto-discovered controller plugin system, dynamic parameter UI, JSON settings persistence, and Human-vs-AI mode.
- [ ] **Pure-Python Neural Network Controller:** Wire the from-scratch `NeuralNetwork` into a selectable `NeuralController` *(in progress)*.
- [ ] **Neuroevolution:** Selection, elitism, Gaussian mutation, neuron-wise crossover, fast-forward training, and rotating seeds for generalization.
- [ ] **Multi-Method RL Playground:** Dynamic algorithm switcher comparing Neuroevolution against a second from-scratch RL method (Q-Learning or Policy Gradients / REINFORCE).

## AI Usage

- **Tkinter Control Panel (`control_panel.py`):** Written by AI so development effort could stay focused on the simulation, physics, and machine learning fundamentals.
- **Rest of the project:** Written by hand with AI acting as a **teacher and code reviewer** — explaining math and AI/ML concepts, breaking work into incremental prototypes, and reviewing code for bugs and OOP architecture rather than generating full implementations.
