import pygame
from camera import Camera
from car import Car
from decorations import Tree, get_random_decoration_position
from sensor import Sensor
from track import Track

HEIGHT = 600
WIDTH = 800
MID_X = WIDTH / 2
MID_Y = HEIGHT / 2
FPS = 60
BG_COLOR = (50, 100, 50)
DECORATION_SPACING = 20
DECORATION_BAND_WIDTH = 300

# pygame setup
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Racer Game")
clock = pygame.time.Clock()

camera = Camera()
road_start = (MID_X, HEIGHT)
track = Track(road_start[0], road_start[1])
car = Car(MID_X, HEIGHT - 50)


def create_initial_trees():
    start_tree_y = HEIGHT * 0.9
    road_hw = track.get_half_width_at(start_tree_y)
    return [
        Tree(*get_random_decoration_position(
            Tree, road_hw, track.get_center_x(start_tree_y), start_tree_y, road_hw + DECORATION_BAND_WIDTH
        ))
    ]


def reset_simulation():
    """Resets track (new random seed), car, camera, and roadside trees."""
    camera.reset()
    track.reset()
    car.reset(MID_X, HEIGHT - 50)
    return create_initial_trees()


trees = create_initial_trees()

running = True
while running:

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                trees = reset_simulation()
            elif event.key == pygame.K_h:
                Car.DEBUG_HITBOX = not Car.DEBUG_HITBOX
            elif event.key == pygame.K_s:
                Sensor.DEBUG_DRAW = not Sensor.DEBUG_DRAW
                if not Sensor.DEBUG_DRAW:
                    pygame.display.set_caption("Racer Game")
            elif event.key == pygame.K_ESCAPE:
                running = False

    keys = pygame.key.get_pressed()

    throttle = 0
    steering = 0

    if keys[pygame.K_UP]:
        throttle = 1
    if keys[pygame.K_DOWN]:
        throttle = -1
    if keys[pygame.K_LEFT]:
        steering = -1
    if keys[pygame.K_RIGHT]:
        steering = 1

    car.update(throttle, steering)
    car.check_collision(track)
    readings = car.update_sensors(track)
    camera.follow(car.x, car.y, MID_X, HEIGHT * 0.75)

    if Sensor.DEBUG_DRAW:
        formatted = ", ".join(f"{r:.2f}" for r in readings)
        pygame.display.set_caption(f"Racer Game | Sensors: [{formatted}]")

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

    track.draw(screen, camera)

    for tree in trees:
        tree.draw(screen, camera)

    car.draw(screen, camera)

    pygame.display.flip()

    clock.tick(FPS)

pygame.quit()