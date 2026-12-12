import tkinter as tk
from tkinter import ttk

from config import SimConfig
from controller import BoolParam, CarController, NumberParam, SliderParam
from sensor import Sensor


class ControlPanel:
    TELEMETRY_REFRESH_FRAMES = 3  # ~20 Hz telemetry updates at 60 FPS

    def __init__(
        self,
        config: SimConfig,
        controllers: dict[str, type[CarController]],
        on_reset,
        on_start=None,
        on_save=None,
        on_restore_defaults=None,
        active_seed=None,
        player_active: bool = False,
        loaded_from_file: bool = False,
        position=None,
    ):
        self.config = config
        self.controllers = controllers
        self.on_reset = on_reset
        self.on_start = on_start
        self.on_save = on_save
        self.on_restore_defaults = on_restore_defaults
        self.closed = False

        self._inputs_enabled = True
        self._start_enabled = True
        self._player_active = bool(player_active)
        self._last_telemetry_title = None
        self._frame_counter = 0
        self._last_race_state = None
        self._syncing = False

        # Ordered mapping between display names and stable controller keys
        ordered = sorted(controllers.values(), key=lambda cls: (cls.NAME or cls.KEY).lower())
        self._name_by_key = {cls.KEY: (cls.NAME or cls.KEY) for cls in ordered}
        self._key_by_name = {name: key for key, name in self._name_by_key.items()}
        self._display_names = [self._name_by_key[cls.KEY] for cls in ordered]

        self._applied_snapshot = self._snapshot_config()

        self.root = tk.Tk()
        self.root.title("Racer Control Panel")
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._locked_widgets = []
        self._dynamic_locked_widgets = []
        self._dynamic_vars = []
        self._number_entries = []

        self._build_ui(active_seed, loaded_from_file)
        if self._player_active:
            self.set_start_enabled(False)

        if position is not None:
            self.root.update_idletasks()
            self.root.geometry(f"+{int(position[0])}+{int(position[1])}")

    def _active_controller_cls(self) -> type[CarController]:
        key = self.config.controller.selected_key
        if key in self.controllers:
            return self.controllers[key]
        first_key = next(iter(self.controllers))
        self.config.controller.selected_key = first_key
        return self.controllers[first_key]

    def _snapshot_config(self):
        t = self.config.track
        s = self.config.swarm
        cls = self._active_controller_cls()
        settings = self.config.controller.get_settings(cls)
        active_params = tuple(
            (param.key, param.coerce(settings.get(param.key, param.default)))
            for param in cls.PARAMS
        )
        return (
            round(t.half_width, 2),
            round(t.curve_amplitude, 2),
            round(t.width_variation, 2),
            t.use_fixed_seed,
            t.fixed_seed,
            s.population_size,
            s.player_plays,
            cls.KEY,
            active_params,
        )

    def _build_ui(self, active_seed, loaded_from_file: bool):
        container = ttk.Frame(self.root, padding=12)
        container.grid(row=0, column=0, sticky="nsew")

        left_col = ttk.Frame(container)
        left_col.grid(row=0, column=0, sticky="n")

        right_col = ttk.Frame(container)
        right_col.grid(row=0, column=1, sticky="ns", padx=(12, 0))
        right_col.columnconfigure(0, weight=1, minsize=310)

        # Column 1 (left): Track, Swarm, Run Controls, Debug, Telemetry
        self._build_track_section(left_col, active_seed)
        self._build_swarm_section(left_col)
        self._build_controls_section(left_col)
        self._build_debug_section(left_col)
        self._build_telemetry_section(left_col)

        hint = ttk.Label(
            left_col,
            text="Start: Space   |   Reset: R   |   Quit: Esc",
            foreground="#666666",
        )
        hint.grid(row=5, column=0, pady=(8, 0))

        # Column 2 (right): Controller Selector, Dynamic Settings, Persistence
        self._build_controller_selector_section(right_col)
        self._build_controller_params_section(right_col)
        self._build_persistence_section(right_col, loaded_from_file)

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

        # Player-vs-AI toggle
        self.player_plays_var = tk.BooleanVar(value=self.config.swarm.player_plays)
        self.player_plays_cb = ttk.Checkbutton(
            frame,
            text="Player Also Plays (Apply on Reset)",
            variable=self.player_plays_var,
            command=self._on_player_plays_toggle,
        )
        self.player_plays_cb.grid(row=1, column=0, columnspan=3, sticky="w", pady=(6, 1))
        self._locked_widgets.append(self.player_plays_cb)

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
        self.telemetry_frame = ttk.LabelFrame(parent, text="Live Telemetry (Leader)", padding=10)
        frame = self.telemetry_frame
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

    def _build_controller_selector_section(self, parent):
        frame = ttk.LabelFrame(parent, text="Controller (Apply on Reset)", padding=10)
        frame.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        frame.columnconfigure(1, weight=1)

        active_cls = self._active_controller_cls()
        self.controller_name_var = tk.StringVar(value=self._name_by_key[active_cls.KEY])

        ttk.Label(frame, text="Model:").grid(row=0, column=0, sticky="w", pady=2)
        self.controller_combo = ttk.Combobox(
            frame,
            textvariable=self.controller_name_var,
            values=self._display_names,
            state="readonly",
            width=22,
        )
        self.controller_combo.grid(row=0, column=1, padx=(8, 0), sticky="ew")
        self.controller_combo.bind("<<ComboboxSelected>>", self._on_controller_selected)

        self.controller_desc_lbl = ttk.Label(
            frame,
            text=active_cls.DESCRIPTION or "No description provided.",
            wraplength=290,
            justify="left",
            foreground="#444444",
        )
        self.controller_desc_lbl.grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))

        self._locked_widgets.append(self.controller_combo)

    def _build_controller_params_section(self, parent):
        self.params_frame = ttk.LabelFrame(parent, text="Controller Settings (Apply on Reset)", padding=10)
        self.params_frame.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self.params_frame.columnconfigure(1, weight=1, minsize=120)
        self._rebuild_controller_params()

    def _rebuild_controller_params(self):
        for child in self.params_frame.winfo_children():
            child.destroy()

        self._dynamic_locked_widgets.clear()
        self._dynamic_vars.clear()
        self._number_entries.clear()

        cls = self._active_controller_cls()
        settings = self.config.controller.get_settings(cls)

        if not cls.PARAMS:
            ttk.Label(
                self.params_frame,
                text="No configurable settings for this controller.",
                foreground="#666666",
            ).grid(row=0, column=0, columnspan=3, sticky="w", pady=2)
            return

        state = "normal" if self._inputs_enabled else "disabled"

        for row, param in enumerate(cls.PARAMS):
            current_val = param.coerce(settings.get(param.key, param.default))
            settings[param.key] = current_val

            if isinstance(param, SliderParam):
                var = tk.DoubleVar(value=float(current_val))
                val_lbl = ttk.Label(self.params_frame, text=param.format_value(current_val), width=7, anchor="e")
                ttk.Label(self.params_frame, text=f"{param.label}:").grid(row=row, column=0, sticky="w", pady=2)

                def on_slide(raw_value, p=param, lbl=val_lbl, target=settings):
                    if self._syncing:
                        return
                    coerced = p.coerce(raw_value)
                    target[p.key] = coerced
                    lbl.config(text=p.format_value(coerced))
                    self._refresh_pending_indicator()

                scale = ttk.Scale(
                    self.params_frame,
                    from_=param.min_val,
                    to=param.max_val,
                    orient="horizontal",
                    length=130,
                    variable=var,
                    command=on_slide,
                )
                scale.grid(row=row, column=1, padx=8, sticky="ew")
                scale.configure(state=state)
                self._bind_direct_slider_click(scale, var, on_slide)
                val_lbl.grid(row=row, column=2, sticky="e")

                self._dynamic_vars.append(var)
                self._dynamic_locked_widgets.append(scale)

            elif isinstance(param, NumberParam):
                str_var = tk.StringVar(value=str(current_val))
                ttk.Label(self.params_frame, text=f"{param.label}:").grid(row=row, column=0, sticky="w", pady=2)

                def on_entry_write(*_, p=param, var=str_var, target=settings):
                    if self._syncing:
                        return
                    raw = var.get().strip()
                    if not raw:
                        return
                    try:
                        coerced = p.coerce(raw)
                    except (TypeError, ValueError):
                        return
                    target[p.key] = coerced
                    self._refresh_pending_indicator()

                def on_entry_focus_out(_event, p=param, var=str_var, target=settings):
                    var.set(str(target[p.key]))

                str_var.trace_add("write", on_entry_write)
                entry = ttk.Entry(self.params_frame, textvariable=str_var, width=10)
                entry.grid(row=row, column=1, columnspan=2, padx=(8, 0), sticky="ew", pady=2)
                entry.configure(state=state)
                entry.bind("<FocusOut>", on_entry_focus_out)

                self._dynamic_vars.append(str_var)
                self._dynamic_locked_widgets.append(entry)
                self._number_entries.append((param, str_var, settings))

            elif isinstance(param, BoolParam):
                bool_var = tk.BooleanVar(value=bool(current_val))

                def on_toggle(p=param, var=bool_var, target=settings):
                    if self._syncing:
                        return
                    target[p.key] = p.coerce(var.get())
                    self._refresh_pending_indicator()

                cb = ttk.Checkbutton(
                    self.params_frame,
                    text=param.label,
                    variable=bool_var,
                    command=on_toggle,
                )
                cb.grid(row=row, column=0, columnspan=3, sticky="w", pady=2)
                cb.configure(state=state)

                self._dynamic_vars.append(bool_var)
                self._dynamic_locked_widgets.append(cb)

    def _build_persistence_section(self, parent, loaded_from_file: bool):
        frame = ttk.LabelFrame(parent, text="Saved Settings", padding=10)
        frame.grid(row=2, column=0, sticky="ew")
        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)

        self.save_btn = ttk.Button(frame, text="Save Settings", command=self._handle_save_click)
        self.save_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.restore_defaults_btn = ttk.Button(
            frame, text="Restore Defaults", command=self._handle_restore_defaults_click
        )
        self.restore_defaults_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        initial_msg = "Loaded saved settings" if loaded_from_file else "Using default settings"
        self.save_status_lbl = ttk.Label(frame, text=initial_msg, foreground="#555555")
        self.save_status_lbl.grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))

        self._locked_widgets.append(self.restore_defaults_btn)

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

    def _normalize_entry_displays(self):
        """Ensures seed and controller numeric entry boxes show valid stored numbers."""
        self._syncing = True
        try:
            self.seed_str_var.set(str(self.config.track.fixed_seed))
            for param, str_var, target in self._number_entries:
                str_var.set(str(target[param.key]))
        finally:
            self._syncing = False

    def _on_controller_selected(self, _event=None):
        if self._syncing:
            return
        selected_name = self.controller_name_var.get()
        selected_key = self._key_by_name.get(selected_name)
        if not selected_key or selected_key == self.config.controller.selected_key:
            return
        self.config.controller.selected_key = selected_key
        cls = self._active_controller_cls()
        self.controller_desc_lbl.config(text=cls.DESCRIPTION or "No description provided.")
        self._rebuild_controller_params()
        self._refresh_pending_indicator()

    def _on_width_change(self, value):
        if self._syncing:
            return
        val = round(float(value))
        self.config.track.half_width = float(val)
        self.width_value_lbl.config(text=f"{val} px")
        self._refresh_pending_indicator()

    def _on_curve_change(self, value):
        if self._syncing:
            return
        val = round(float(value), 2)
        self.config.track.curve_amplitude = val
        self.curve_value_lbl.config(text=f"{val:.2f}x")
        self._refresh_pending_indicator()

    def _on_width_variation_change(self, value):
        if self._syncing:
            return
        val = round(float(value), 2)
        self.config.track.width_variation = val
        self.var_width_lbl.config(text=f"{val * 100:.0f}%")
        self._refresh_pending_indicator()

    def _on_population_change(self, value):
        if self._syncing:
            return
        val = max(1, round(float(value)))
        self.config.swarm.population_size = val
        self.pop_value_lbl.config(text=f"{val}")
        self._refresh_pending_indicator()

    def _on_player_plays_toggle(self):
        if self._syncing:
            return
        self.config.swarm.player_plays = self.player_plays_var.get()
        self._refresh_pending_indicator()

    def _on_fixed_seed_toggle(self):
        if self._syncing:
            return
        self.config.track.use_fixed_seed = self.fixed_seed_var.get()
        self._update_seed_entry_state()
        self._refresh_pending_indicator()

    def _on_seed_entry_change(self, *_):
        if self._syncing:
            return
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
        if self._syncing:
            return
        self.config.debug.show_road_frames = self.road_frames_var.get()
        self.config.debug.show_hitbox = self.hitbox_var.get()
        self.config.debug.show_sensors = self.sensors_var.get()

    def _handle_start_click(self):
        if self.on_start is not None:
            self.on_start()

    def _handle_reset_click(self):
        self._normalize_entry_displays()
        if self.on_reset is not None:
            self.on_reset()

    def _handle_save_click(self):
        self._normalize_entry_displays()
        if self.on_save is not None:
            self.on_save()
            self.save_status_lbl.config(text="Saved to settings.json", foreground="#26a269")

    def _handle_restore_defaults_click(self):
        if self.on_restore_defaults is not None:
            self.on_restore_defaults()
            self.sync_from_config()
            self.save_status_lbl.config(text="Defaults restored (press Save to persist)", foreground="#c46a00")

    def _update_seed_entry_state(self):
        entry_enabled = self._inputs_enabled and self.config.track.use_fixed_seed
        self.seed_entry.configure(state="normal" if entry_enabled else "disabled")

    def _refresh_pending_indicator(self):
        if self._snapshot_config() != self._applied_snapshot:
            self.pending_lbl.config(text="Pending changes — press Reset (R)")
        else:
            self.pending_lbl.config(text="")

    def sync_from_config(self):
        """Refreshes all UI controls to reflect the current SimConfig values."""
        if self.closed:
            return
        self._syncing = True
        try:
            t = self.config.track
            self.width_var.set(t.half_width)
            self.width_value_lbl.config(text=f"{t.half_width:.0f} px")
            self.curve_var.set(t.curve_amplitude)
            self.curve_value_lbl.config(text=f"{t.curve_amplitude:.2f}x")
            self.var_width_var.set(t.width_variation)
            self.var_width_lbl.config(text=f"{t.width_variation * 100:.0f}%")
            self.fixed_seed_var.set(t.use_fixed_seed)
            self.seed_str_var.set(str(t.fixed_seed))

            self.pop_var.set(self.config.swarm.population_size)
            self.pop_value_lbl.config(text=f"{self.config.swarm.population_size}")
            self.player_plays_var.set(self.config.swarm.player_plays)

            self.road_frames_var.set(self.config.debug.show_road_frames)
            self.hitbox_var.set(self.config.debug.show_hitbox)
            self.sensors_var.set(self.config.debug.show_sensors)

            cls = self._active_controller_cls()
            self.controller_name_var.set(self._name_by_key[cls.KEY])
            self.controller_desc_lbl.config(text=cls.DESCRIPTION or "No description provided.")
            self._rebuild_controller_params()
        finally:
            self._syncing = False

        self._update_seed_entry_state()
        self._refresh_pending_indicator()

    def set_inputs_enabled(self, enabled):
        """Enables or disables all outcome-affecting inputs (locked while a race is running)."""
        if self.closed or enabled == self._inputs_enabled:
            return
        self._inputs_enabled = enabled
        for widget in (*self._locked_widgets, *self._dynamic_locked_widgets):
            if isinstance(widget, ttk.Combobox):
                widget.configure(state="readonly" if enabled else "disabled")
            else:
                widget.configure(state="normal" if enabled else "disabled")
        self._update_seed_entry_state()

    def set_start_enabled(self, enabled):
        """Enables or disables the Start (Space) button (only enabled while Ready)."""
        if self.closed or enabled == self._start_enabled:
            return
        self._start_enabled = enabled
        self.start_btn.configure(state="normal" if enabled else "disabled")

    def notify_reset(self, active_seed, player_active: bool = False):
        """Updates active seed display, clears pending-changes notice, and updates Start state."""
        if self.closed:
            return
        self._active_seed = active_seed
        self._player_active = bool(player_active)
        self._last_race_state = None
        self.active_seed_lbl.config(text=f"Active Seed: {active_seed}")
        self._applied_snapshot = self._snapshot_config()
        self._refresh_pending_indicator()
        self.set_start_enabled(not self._player_active)

    def sync_debug_checkboxes(self):
        """Syncs UI checkboxes when debug flags are toggled via keyboard shortcuts."""
        if self.closed:
            return
        self.road_frames_var.set(self.config.debug.show_road_frames)
        self.hitbox_var.set(self.config.debug.show_hitbox)
        self.sensors_var.set(self.config.debug.show_sensors)

    def update_telemetry(self, car, race_state, alive_count=None, total_count=None, target_label="Leader"):
        """Refreshes live status, swarm counts, fitness, speed, and sensor bars (~20 Hz)."""
        if self.closed:
            return

        self._frame_counter += 1
        state_changed = race_state != self._last_race_state
        title = f"Live Telemetry ({target_label})"
        title_changed = title != self._last_telemetry_title
        if not state_changed and not title_changed and self._frame_counter % self.TELEMETRY_REFRESH_FRAMES != 0:
            return

        if title_changed:
            self._last_telemetry_title = title
            self.telemetry_frame.config(text=title)

        if state_changed:
            self._last_race_state = race_state
            ready_text = "Ready (Press Up to drive)" if self._player_active else "Ready (Press Space or Start)"
            status_styles = {
                "ready": (ready_text, "#1a5fb4"),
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
