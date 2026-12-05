import ctypes
import os
import pygame
from camera import Camera
from car import Car
from config import SimConfig
from control_panel import ControlPanel
from decorations import Tree, get_random_decoration_position
from track import Track
from controller import DummyController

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

#temp
SWARM_SIZE = 30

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

cars = []

def create_swarm(count):
    global cars
    cars = [Car(MID_X, HEIGHT - 50, controller=DummyController()) for i in range(count)]
    for car in cars:
        car.update_sensors(track)

config = SimConfig()
camera = Camera()
road_start = (MID_X, HEIGHT)
track = Track(road_start[0], road_start[1], config.track)
#car = Car(MID_X, HEIGHT - 50, body_color=(155, 155, 155))

create_swarm(SWARM_SIZE)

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
    create_swarm(SWARM_SIZE)
    panel.notify_reset(track.seed)
    panel.set_track_inputs_enabled(True)
    return create_initial_trees()


trees = create_initial_trees()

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
        #throttle = 1
        if race_state == "ready":
            race_state = "running"
            panel.set_track_inputs_enabled(False)
    # if keys[pygame.K_DOWN]:
    #     throttle = -1
    # if keys[pygame.K_LEFT]:
    #     steering = -1
    # if keys[pygame.K_RIGHT]:
    #     steering = 1

    # alive_cars = [car for car in cars if car.alive]
    # leader = cars[0]
    # if race_state == "running":
    #     if len(alive_cars) <= 0:
    #         panel.set_track_inputs_enabled(True)
    #         race_state = "crashed"
    #     else:
    #         for car in alive_cars:
    #             (throttle, steering) = car.controller.get_controls(car)
    #             car.update(throttle, steering)
    #             car.check_collision(track)
    #             car.update_sensors(track)

    #         leader = max(alive_cars, key=lambda c: c.fitness)
        
    # else:
    #     leader = max(cars, key=lambda c: c.fitness)

    # camera.follow(leader.x, leader.y, MID_X, HEIGHT * 0.75)

    if race_state == "running":
        for car in cars:
            if not car.alive:
                continue
            throttle, steering = car.controller.get_controls(car)
            car.update(throttle, steering)
            car.check_collision(track)
            car.update_sensors(track)

        if not any(car.alive for car in cars):
            race_state = "crashed"
            panel.set_track_inputs_enabled(True)
            # best_fitness = max(car.fitness for car in cars)
            # avg_fitness = sum(car.fitness for car in cars) / len(cars)
            # print(f"Round over | Best: {best_fitness:.1f} | Avg: {avg_fitness:.1f}")

    alive_cars = [car for car in cars if car.alive]
    leader = max(alive_cars or cars, key=lambda c: c.fitness)
    camera.follow(leader.x, leader.y, MID_X, HEIGHT * 0.75)

    
    keep_below_y = camera.get_world_y(HEIGHT)
    if alive_cars:
        tail_y = max(c.y for c in alive_cars)
        keep_below_y = max(keep_below_y, tail_y + HEIGHT * 0.25)

    track.update(camera, HEIGHT, keep_below_y=keep_below_y)

    while camera.get_screen_y(trees[-1].bottom_y) > 0 - (Tree.TRUE_HEIGHT + DECORATION_SPACING) * 5:
        next_tree_y = trees[-1].bottom_y - Tree.TRUE_HEIGHT - DECORATION_SPACING
        road_hw = track.get_half_width_at(next_tree_y)
        trees.append(Tree(*get_random_decoration_position(
            Tree, road_hw, track.get_center_x(next_tree_y), next_tree_y, road_hw + DECORATION_BAND_WIDTH
        )))

    while trees and trees[0].bottom_y - Tree.TRUE_HEIGHT > keep_below_y + (Tree.TRUE_HEIGHT + DECORATION_SPACING) * 5:
        trees.pop(0)

    screen.fill(BG_COLOR)

    track.draw(screen, camera, config.debug)

    for tree in trees:
        tree.draw(screen, camera)

    for car in [car for car in cars if not car.alive]:
        car.draw(screen, camera)

    for car in alive_cars:
        if (car != leader):
            car.draw(screen, camera)

    leader.draw(screen, camera, config.debug)

    pygame.display.flip()

    panel.update_telemetry(leader, race_state)
    panel.update()
    if panel.closed:
        running = False

    clock.tick(FPS)

panel.close()
pygame.quit()
