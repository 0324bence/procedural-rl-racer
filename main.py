import ctypes
import os
import pygame
from camera import Camera
from car import Car
from config import SimConfig
from control_panel import ControlPanel
from decorations import Tree, get_random_decoration_position
from track import Track

# Enable sharp High-DPI rendering on Windows before creating Pygame / tkinter windows
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

HEIGHT = 600
WIDTH = 800
MID_X = WIDTH / 2
MID_Y = HEIGHT / 2
FPS = 60
BG_COLOR = (50, 100, 50)
DECORATION_SPACING = 20
DECORATION_BAND_WIDTH = 300
PANEL_GAP = 12

# Position the game window slightly left of center so the control panel fits cleanly on its right
try:
    screen_w = ctypes.windll.user32.GetSystemMetrics(0)
    screen_h = ctypes.windll.user32.GetSystemMetrics(1)
    est_panel_w = 420
    win_x = max(40, (screen_w - (WIDTH + PANEL_GAP + est_panel_w)) // 2)
    win_y = max(40, (screen_h - HEIGHT) // 2)
except Exception:
    win_x, win_y = 100, 100

os.environ["SDL_VIDEO_WINDOW_POS"] = f"{win_x},{win_y}"

# pygame setup
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Racer Game")
clock = pygame.time.Clock()


def get_panel_spawn_position():
    """Returns screen (x, y) immediately to the right of the Pygame window."""
    try:
        hwnd = pygame.display.get_wm_info().get("window")
        if hwnd:
            class RECT(ctypes.Structure):
                _fields_ = [
                    ("left", ctypes.c_long),
                    ("top", ctypes.c_long),
                    ("right", ctypes.c_long),
                    ("bottom", ctypes.c_long),
                ]
            rect = RECT()
            if ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return (rect.right + PANEL_GAP, rect.top)
    except Exception:
        pass
    return (win_x + WIDTH + PANEL_GAP, win_y)

config = SimConfig()
camera = Camera()
road_start = (MID_X, HEIGHT)
track = Track(road_start[0], road_start[1], config.track)
car = Car(MID_X, HEIGHT - 50)


def create_initial_trees():
    start_tree_y = HEIGHT * 0.9
    road_hw = track.get_half_width_at(start_tree_y)
    return [
        Tree(*get_random_decoration_position(
            Tree, road_hw, track.get_center_x(start_tree_y), start_tree_y, road_hw + DECORATION_BAND_WIDTH
        ))
    ]


reset_requested = False


def request_reset():
    global reset_requested
    reset_requested = True


panel = ControlPanel(
    config,
    on_reset=request_reset,
    active_seed=track.seed,
    position=get_panel_spawn_position(),
)


def reset_simulation():
    """Resets track (applying current TrackConfig), car, camera, and roadside trees."""
    camera.reset()
    track.reset(config.track)
    car.reset(MID_X, HEIGHT - 50)
    car.update_sensors(track)
    panel.notify_reset(track.seed)
    panel.set_track_inputs_enabled(True)
    return create_initial_trees()


trees = create_initial_trees()
car.update_sensors(track)
race_state = "ready"  # "ready" -> "running" (on first Up press) -> "crashed"

running = True
while running:

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                reset_requested = True
            elif event.key == pygame.K_d:
                config.debug.show_road_frames = not config.debug.show_road_frames
                panel.sync_debug_checkboxes()
            elif event.key == pygame.K_h:
                config.debug.show_hitbox = not config.debug.show_hitbox
                panel.sync_debug_checkboxes()
            elif event.key == pygame.K_s:
                config.debug.show_sensors = not config.debug.show_sensors
                panel.sync_debug_checkboxes()
            elif event.key == pygame.K_ESCAPE:
                running = False

    if reset_requested:
        trees = reset_simulation()
        race_state = "ready"
        reset_requested = False

    keys = pygame.key.get_pressed()

    throttle = 0
    steering = 0

    if keys[pygame.K_UP]:
        throttle = 1
        if race_state == "ready":
            race_state = "running"
            panel.set_track_inputs_enabled(False)
    if keys[pygame.K_DOWN]:
        throttle = -1
    if keys[pygame.K_LEFT]:
        steering = -1
    if keys[pygame.K_RIGHT]:
        steering = 1

    if race_state == "running":
        car.update(throttle, steering)
        if car.check_collision(track):
            race_state = "crashed"
            panel.set_track_inputs_enabled(True)
        car.update_sensors(track)

    camera.follow(car.x, car.y, MID_X, HEIGHT * 0.75)

    track.update(camera, HEIGHT)

    while camera.get_screen_y(trees[-1].bottom_y) > 0 - (Tree.TRUE_HEIGHT + DECORATION_SPACING) * 5:
        next_tree_y = trees[-1].bottom_y - Tree.TRUE_HEIGHT - DECORATION_SPACING
        road_hw = track.get_half_width_at(next_tree_y)
        trees.append(Tree(*get_random_decoration_position(
            Tree, road_hw, track.get_center_x(next_tree_y), next_tree_y, road_hw + DECORATION_BAND_WIDTH
        )))

    while trees and camera.get_screen_y(trees[0].bottom_y - Tree.TRUE_HEIGHT) > HEIGHT + (Tree.TRUE_HEIGHT + DECORATION_SPACING) * 5:
        trees.pop(0)

    screen.fill(BG_COLOR)

    track.draw(screen, camera, config.debug)

    for tree in trees:
        tree.draw(screen, camera)

    car.draw(screen, camera, config.debug)

    pygame.display.flip()

    panel.update_telemetry(car, race_state)
    panel.update()
    if panel.closed:
        running = False

    clock.tick(FPS)

panel.close()
pygame.quit()
