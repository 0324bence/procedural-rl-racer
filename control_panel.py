import tkinter as tk
from tkinter import ttk

from config import SimConfig
from sensor import Sensor


class ControlPanel:
    TELEMETRY_REFRESH_FRAMES = 3  # ~20 Hz telemetry updates at 60 FPS

    def __init__(self, config: SimConfig, on_reset, on_start=None, active_seed=None, position=None):
        self.config = config
        self.on_reset = on_reset
        self.on_start = on_start
        self.closed = False

        self._inputs_enabled = True
        self._start_enabled = True
        self._frame_counter = 0
        self._last_race_state = None
        self._applied_snapshot = self._snapshot_config()

        self.root = tk.Tk()
        self.root.title("Racer Control Panel")
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._locked_widgets = []
        self._build_ui(active_seed)

        if position is not None:
            self.root.update_idletasks()
            self.root.geometry(f"+{int(position[0])}+{int(position[1])}")

    def _snapshot_config(self):
        t = self.config.track
        s = self.config.swarm
        return (
            round(t.half_width, 2),
            round(t.curve_amplitude, 2),
            round(t.width_variation, 2),
            t.use_fixed_seed,
            t.fixed_seed,
            s.population_size,
        )

    def _build_ui(self, active_seed):
        container = ttk.Frame(self.root, padding=12)
        container.grid(row=0, column=0, sticky="nsew")

        self._build_track_section(container, active_seed)
        self._build_swarm_section(container)
        self._build_controls_section(container)
        self._build_debug_section(container)
        self._build_telemetry_section(container)

        hint = ttk.Label(
            container,
            text="Start: Space   |   Reset: R   |   Quit: Esc",
            foreground="#666666",
        )
        hint.grid(row=5, column=0, pady=(8, 0))

    def _build_track_section(self, parent, active_seed):
        frame = ttk.LabelFrame(parent, text="Track Settings (Apply on Reset)", padding=10)
        frame.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        frame.columnconfigure(1, weight=1)

        # Road half-width slider
        self.width_var = tk.DoubleVar(value=self.config.track.half_width)
        self.width_value_lbl = ttk.Label(frame, text=f"{self.config.track.half_width:.0f} px", width=7, anchor="e")
        ttk.Label(frame, text="Road Half-Width:").grid(row=0, column=0, sticky="w", pady=2)
        width_scale = ttk.Scale(
            frame, from_=55, to=150, orient="horizontal", length=160,
            variable=self.width_var, command=self._on_width_change,
        )
        width_scale.grid(row=0, column=1, padx=8, sticky="ew")
        self._bind_direct_slider_click(width_scale, self.width_var, self._on_width_change)
        self.width_value_lbl.grid(row=0, column=2, sticky="e")

        # Curve intensity slider
        self.curve_var = tk.DoubleVar(value=self.config.track.curve_amplitude)
        self.curve_value_lbl = ttk.Label(frame, text=f"{self.config.track.curve_amplitude:.2f}x", width=7, anchor="e")
        ttk.Label(frame, text="Curve Intensity:").grid(row=1, column=0, sticky="w", pady=2)
        curve_scale = ttk.Scale(
            frame, from_=0.0, to=1.5, orient="horizontal", length=160,
            variable=self.curve_var, command=self._on_curve_change,
        )
        curve_scale.grid(row=1, column=1, padx=8, sticky="ew")
        self._bind_direct_slider_click(curve_scale, self.curve_var, self._on_curve_change)
        self.curve_value_lbl.grid(row=1, column=2, sticky="e")

        # Width variation slider
        self.var_width_var = tk.DoubleVar(value=self.config.track.width_variation)
        self.var_width_lbl = ttk.Label(frame, text=f"{self.config.track.width_variation * 100:.0f}%", width=7, anchor="e")
        ttk.Label(frame, text="Width Variation:").grid(row=2, column=0, sticky="w", pady=2)
        var_scale = ttk.Scale(
            frame, from_=0.0, to=0.40, orient="horizontal", length=160,
            variable=self.var_width_var, command=self._on_width_variation_change,
        )
        var_scale.grid(row=2, column=1, padx=8, sticky="ew")
        self._bind_direct_slider_click(var_scale, self.var_width_var, self._on_width_variation_change)
        self.var_width_lbl.grid(row=2, column=2, sticky="e")

        # Seed row
        seed_row = ttk.Frame(frame)
        seed_row.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(8, 2))

        self.fixed_seed_var = tk.BooleanVar(value=self.config.track.use_fixed_seed)
        self.fixed_seed_cb = ttk.Checkbutton(
            seed_row, text="Fixed Seed:", variable=self.fixed_seed_var, command=self._on_fixed_seed_toggle
        )
        self.fixed_seed_cb.pack(side="left")

        self.seed_str_var = tk.StringVar(value=str(self.config.track.fixed_seed))
        self.seed_str_var.trace_add("write", self._on_seed_entry_change)
        self.seed_entry = ttk.Entry(seed_row, textvariable=self.seed_str_var, width=10)
        self.seed_entry.pack(side="left", padx=(6, 6))

        self.lock_seed_btn = ttk.Button(seed_row, text="Lock Current", command=self._on_lock_current_seed)
        self.lock_seed_btn.pack(side="right")

        self._active_seed = active_seed
        self.active_seed_lbl = ttk.Label(frame, text=f"Active Seed: {active_seed}", foreground="#444444")
        self.active_seed_lbl.grid(row=4, column=0, columnspan=3, sticky="w", pady=(4, 0))

        self._locked_widgets.extend([width_scale, curve_scale, var_scale, self.fixed_seed_cb, self.lock_seed_btn])
        self._update_seed_entry_state()

    def _build_swarm_section(self, parent):
        frame = ttk.LabelFrame(parent, text="Swarm Settings (Apply on Reset)", padding=10)
        frame.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        frame.columnconfigure(1, weight=1)

        # Population size slider
        self.pop_var = tk.DoubleVar(value=self.config.swarm.population_size)
        self.pop_value_lbl = ttk.Label(frame, text=f"{self.config.swarm.population_size}", width=7, anchor="e")
        ttk.Label(frame, text="Population Size:").grid(row=0, column=0, sticky="w", pady=2)
        pop_scale = ttk.Scale(
            frame, from_=1, to=100, orient="horizontal", length=160,
            variable=self.pop_var, command=self._on_population_change,
        )
        pop_scale.grid(row=0, column=1, padx=8, sticky="ew")
        self._bind_direct_slider_click(pop_scale, self.pop_var, self._on_population_change)
        self.pop_value_lbl.grid(row=0, column=2, sticky="e")

        self._locked_widgets.append(pop_scale)

    def _build_controls_section(self, parent):
        frame = ttk.Frame(parent)
        frame.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)

        self.start_btn = ttk.Button(frame, text="Start (Space)", command=self._handle_start_click)
        self.start_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.reset_btn = ttk.Button(frame, text="Reset (R)", command=self._handle_reset_click)
        self.reset_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        self.pending_lbl = ttk.Label(frame, text="", foreground="#c46a00")
        self.pending_lbl.grid(row=1, column=0, columnspan=2, sticky="w", pady=(3, 0))

    def _build_debug_section(self, parent):
        frame = ttk.LabelFrame(parent, text="Debug Overlays", padding=10)
        frame.grid(row=3, column=0, sticky="ew", pady=(0, 8))

        self.road_frames_var = tk.BooleanVar(value=self.config.debug.show_road_frames)
        self.hitbox_var = tk.BooleanVar(value=self.config.debug.show_hitbox)
        self.sensors_var = tk.BooleanVar(value=self.config.debug.show_sensors)

        ttk.Checkbutton(
            frame, text="Road Slice Frames (D)", variable=self.road_frames_var, command=self._on_debug_toggle
        ).grid(row=0, column=0, sticky="w", pady=1)

        ttk.Checkbutton(
            frame, text="Car Hitbox (H)", variable=self.hitbox_var, command=self._on_debug_toggle
        ).grid(row=1, column=0, sticky="w", pady=1)

        ttk.Checkbutton(
            frame, text="Sensor Rays (S)", variable=self.sensors_var, command=self._on_debug_toggle
        ).grid(row=2, column=0, sticky="w", pady=1)

    def _build_telemetry_section(self, parent):
        frame = ttk.LabelFrame(parent, text="Live Telemetry (Leader)", padding=10)
        frame.grid(row=4, column=0, sticky="ew")
        frame.columnconfigure(1, weight=1)

        # Race status
        ttk.Label(frame, text="Status:").grid(row=0, column=0, sticky="w", pady=(0, 2))
        self.status_lbl = ttk.Label(frame, text="Ready", font=("TkDefaultFont", 9, "bold"), foreground="#1a5fb4")
        self.status_lbl.grid(row=0, column=1, columnspan=2, sticky="w", padx=(8, 0), pady=(0, 2))

        # Alive & fitness summary
        stats_row = ttk.Frame(frame)
        stats_row.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(0, 4))
        self.alive_lbl = ttk.Label(stats_row, text="Alive: 0 / 0")
        self.alive_lbl.pack(side="left")
        self.fitness_lbl = ttk.Label(stats_row, text="Fitness: 0.0")
        self.fitness_lbl.pack(side="right")

        # Speed bar
        ttk.Label(frame, text="Speed:").grid(row=2, column=0, sticky="w", pady=2)
        self.speed_bar = ttk.Progressbar(frame, orient="horizontal", length=160, mode="determinate", maximum=100)
        self.speed_bar.grid(row=2, column=1, padx=8, sticky="ew")
        self.speed_lbl = ttk.Label(frame, text="0.0", width=7, anchor="e")
        self.speed_lbl.grid(row=2, column=2, sticky="e")

        # Sensor bars
        ttk.Separator(frame, orient="horizontal").grid(row=3, column=0, columnspan=3, sticky="ew", pady=(6, 6))

        self.sensor_bars = []
        self.sensor_labels = []
        for idx, angle in enumerate(Sensor.DEFAULT_ANGLES):
            row = 4 + idx
            sign = "+" if angle > 0 else ""
            ttk.Label(frame, text=f"Ray {sign}{angle}°:").grid(row=row, column=0, sticky="w", pady=1)
            bar = ttk.Progressbar(frame, orient="horizontal", length=160, mode="determinate", maximum=100)
            bar.grid(row=row, column=1, padx=8, sticky="ew")
            val_lbl = ttk.Label(frame, text="1.00", width=7, anchor="e")
            val_lbl.grid(row=row, column=2, sticky="e")
            self.sensor_bars.append(bar)
            self.sensor_labels.append(val_lbl)

    def _bind_direct_slider_click(self, scale, var, callback):
        """Makes clicking or dragging anywhere on a ttk.Scale jump directly to the cursor value."""
        def on_pointer(event):
            if str(scale.cget("state")) == "disabled":
                return "break"
            width = scale.winfo_width()
            if width <= 1:
                return "break"
            pad = 7
            usable = max(1, width - 2 * pad)
            frac = max(0.0, min(1.0, (event.x - pad) / usable))
            low = float(scale.cget("from"))
            high = float(scale.cget("to"))
            value = low + frac * (high - low)
            var.set(value)
            callback(value)
            return "break"

        scale.bind("<Button-1>", on_pointer)
        scale.bind("<B1-Motion>", on_pointer)

    def _on_width_change(self, value):
        val = round(float(value))
        self.config.track.half_width = float(val)
        self.width_value_lbl.config(text=f"{val} px")
        self._refresh_pending_indicator()

    def _on_curve_change(self, value):
        val = round(float(value), 2)
        self.config.track.curve_amplitude = val
        self.curve_value_lbl.config(text=f"{val:.2f}x")
        self._refresh_pending_indicator()

    def _on_width_variation_change(self, value):
        val = round(float(value), 2)
        self.config.track.width_variation = val
        self.var_width_lbl.config(text=f"{val * 100:.0f}%")
        self._refresh_pending_indicator()

    def _on_population_change(self, value):
        val = max(1, round(float(value)))
        self.config.swarm.population_size = val
        self.pop_value_lbl.config(text=f"{val}")
        self._refresh_pending_indicator()

    def _on_fixed_seed_toggle(self):
        self.config.track.use_fixed_seed = self.fixed_seed_var.get()
        self._update_seed_entry_state()
        self._refresh_pending_indicator()

    def _on_seed_entry_change(self, *_):
        raw = self.seed_str_var.get().strip()
        try:
            self.config.track.fixed_seed = int(raw)
        except ValueError:
            return
        self._refresh_pending_indicator()

    def _on_lock_current_seed(self):
        if self._active_seed is None:
            return
        self.config.track.fixed_seed = int(self._active_seed)
        self.config.track.use_fixed_seed = True
        self.fixed_seed_var.set(True)
        self.seed_str_var.set(str(self._active_seed))
        self._update_seed_entry_state()
        self._refresh_pending_indicator()

    def _on_debug_toggle(self):
        self.config.debug.show_road_frames = self.road_frames_var.get()
        self.config.debug.show_hitbox = self.hitbox_var.get()
        self.config.debug.show_sensors = self.sensors_var.get()

    def _handle_start_click(self):
        if self.on_start is not None:
            self.on_start()

    def _handle_reset_click(self):
        # Ensure seed entry displays a valid integer before resetting
        self.seed_str_var.set(str(self.config.track.fixed_seed))
        if self.on_reset is not None:
            self.on_reset()

    def _update_seed_entry_state(self):
        entry_enabled = self._inputs_enabled and self.config.track.use_fixed_seed
        self.seed_entry.configure(state="normal" if entry_enabled else "disabled")

    def _refresh_pending_indicator(self):
        if self._snapshot_config() != self._applied_snapshot:
            self.pending_lbl.config(text="Pending changes — press Reset (R)")
        else:
            self.pending_lbl.config(text="")

    def set_inputs_enabled(self, enabled):
        """Enables or disables all outcome-affecting inputs (locked while a race is running)."""
        if self.closed or enabled == self._inputs_enabled:
            return
        self._inputs_enabled = enabled
        state = "normal" if enabled else "disabled"
        for widget in self._locked_widgets:
            widget.configure(state=state)
        self._update_seed_entry_state()

    def set_start_enabled(self, enabled):
        """Enables or disables the Start (Space) button (only enabled while Ready)."""
        if self.closed or enabled == self._start_enabled:
            return
        self._start_enabled = enabled
        self.start_btn.configure(state="normal" if enabled else "disabled")

    def notify_reset(self, active_seed):
        """Updates active seed display, clears pending-changes notice, and re-enables Start."""
        if self.closed:
            return
        self._active_seed = active_seed
        self.active_seed_lbl.config(text=f"Active Seed: {active_seed}")
        self._applied_snapshot = self._snapshot_config()
        self._refresh_pending_indicator()
        self.set_start_enabled(True)

    def sync_debug_checkboxes(self):
        """Syncs UI checkboxes when debug flags are toggled via keyboard shortcuts."""
        if self.closed:
            return
        self.road_frames_var.set(self.config.debug.show_road_frames)
        self.hitbox_var.set(self.config.debug.show_hitbox)
        self.sensors_var.set(self.config.debug.show_sensors)

    def update_telemetry(self, car, race_state, alive_count=None, total_count=None):
        """Refreshes live status, swarm counts, fitness, speed, and sensor bars (~20 Hz)."""
        if self.closed:
            return

        self._frame_counter += 1
        state_changed = race_state != self._last_race_state
        if not state_changed and self._frame_counter % self.TELEMETRY_REFRESH_FRAMES != 0:
            return

        if state_changed:
            self._last_race_state = race_state
            status_styles = {
                "ready": ("Ready (Press Space or Start)", "#1a5fb4"),
                "running": ("Running", "#26a269"),
                "crashed": ("Finished (Press R to reset)", "#c01c28"),
            }
            text, color = status_styles.get(race_state, (race_state, "#444444"))
            self.status_lbl.config(text=text, foreground=color)

        if alive_count is not None and total_count is not None:
            self.alive_lbl.config(text=f"Alive: {alive_count} / {total_count}")
        self.fitness_lbl.config(text=f"Fitness: {car.fitness:.1f}")

        speed_pct = (car.speed / car.MAX_SPEED) * 100 if car.MAX_SPEED > 0 else 0
        self.speed_bar["value"] = speed_pct
        self.speed_lbl.config(text=f"{car.speed:.1f}")

        for bar, lbl, reading in zip(self.sensor_bars, self.sensor_labels, car.sensors.readings):
            bar["value"] = reading * 100
            lbl.config(text=f"{reading:.2f}")

    def update(self):
        """Processes pending tkinter UI events without blocking the Pygame loop."""
        if self.closed:
            return
        try:
            self.root.update_idletasks()
            self.root.update()
        except tk.TclError:
            self.closed = True

    def _on_close(self):
        self.closed = True

    def close(self):
        """Safely destroys the tkinter window when shutting down."""
        self.closed = True
        try:
            self.root.destroy()
        except tk.TclError:
            pass
