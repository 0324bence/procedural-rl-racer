import pygame
from camera import Camera
from road import RoadSegment
from car import Car
from decorations import Tree, get_random_decoration_position

HEIGHT = 600
WIDTH = 800
MID_X = WIDTH / 2
MID_Y = HEIGHT / 2
FPS = 60
ROAD_INTERVAL = 10
BG_COLOR = (50, 100, 50)
ROAD_HALF_WIDTH = 125
DECORATION_SPACING = 20

# pygame setup
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Racer Game")
clock = pygame.time.Clock()

camera = Camera()

road_start = (MID_X, HEIGHT)

roads = [RoadSegment(ROAD_HALF_WIDTH, road_start[0], road_start[1], ROAD_INTERVAL, True)]

car = Car(MID_X, HEIGHT - 50)

trees = [Tree(*get_random_decoration_position(Tree, ROAD_HALF_WIDTH, road_start[0], HEIGHT * 0.9, (WIDTH/2)-50))]

running = True
while running:

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    keys = pygame.key.get_pressed()
    # if keys[pygame.K_UP]:
    #     camera.move(-5)
    # if keys[pygame.K_DOWN]:
    #     camera.move(5)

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
    camera.follow(car.y, HEIGHT * 0.75)

    while camera.get_screen_y(roads[-1].bottom_y) > 0 - ROAD_INTERVAL*5:
        roads.append(RoadSegment(ROAD_HALF_WIDTH, road_start[0], roads[-1].bottom_y - ROAD_INTERVAL, ROAD_INTERVAL, not roads[-1].has_mid_line))

    while roads and camera.get_screen_y(roads[0].bottom_y - ROAD_INTERVAL) > HEIGHT + ROAD_INTERVAL*5:
        roads.pop(0)

    while camera.get_screen_y(trees[-1].bottom_y) > 0 - (Tree.TRUE_HEIGHT+DECORATION_SPACING)*5:
        # Will need to adopt to curving roads, currently calculates using MID_X
        next_tree_y = trees[-1].bottom_y - Tree.TRUE_HEIGHT - DECORATION_SPACING
        trees.append(Tree(*get_random_decoration_position(Tree, ROAD_HALF_WIDTH, MID_X, next_tree_y, (WIDTH/2)-50)))

    while trees and camera.get_screen_y(trees[0].bottom_y - Tree.TRUE_HEIGHT) > HEIGHT + (Tree.TRUE_HEIGHT+DECORATION_SPACING)*5:
        trees.pop(0)

    screen.fill(BG_COLOR)

    for road in roads:
        road.draw(screen, camera)

    for tree in trees:
        tree.draw(screen, camera)

    car.draw(screen, camera)

    pygame.display.flip()

    clock.tick(FPS)

pygame.quit()