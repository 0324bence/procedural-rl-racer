import pygame
from camera import Camera
from car import Car
from decorations import Tree, get_random_decoration_position
from track import Track

HEIGHT = 600
WIDTH = 800
MID_X = WIDTH / 2
MID_Y = HEIGHT / 2
FPS = 60
BG_COLOR = (50, 100, 50)
DECORATION_SPACING = 20

# pygame setup
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Racer Game")
clock = pygame.time.Clock()

camera = Camera()

road_start = (MID_X, HEIGHT)

track = Track(road_start[0], road_start[1])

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

    track.update(camera, HEIGHT)

    while camera.get_screen_y(trees[-1].bottom_y) > 0 - (Tree.TRUE_HEIGHT+DECORATION_SPACING)*5:
        # Will need to adopt to curving roads, currently calculates using MID_X
        next_tree_y = trees[-1].bottom_y - Tree.TRUE_HEIGHT - DECORATION_SPACING
        trees.append(Tree(*get_random_decoration_position(Tree, ROAD_HALF_WIDTH, track.get_center_x(next_tree_y), next_tree_y, (WIDTH/2)-50)))

    while trees and camera.get_screen_y(trees[0].bottom_y - Tree.TRUE_HEIGHT) > HEIGHT + (Tree.TRUE_HEIGHT+DECORATION_SPACING)*5:
        trees.pop(0)

    screen.fill(BG_COLOR)

    track.draw(screen, camera)

    for tree in trees:
        tree.draw(screen, camera)

    car.draw(screen, camera)

    pygame.display.flip()

    clock.tick(FPS)

pygame.quit()