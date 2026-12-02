import pygame
import random

def get_random_decoration_position(decor, road_half_width, road_mid_x, bottom_y, max_offset_x):
    """Generates a random position (x, y) for a decoration along a y"""
    side = random.choice([-1, 1])
    dist_lower = int(decor.TRUE_HALF_WIDTH + 5)
    dist_upper = int(max_offset_x - decor.TRUE_HALF_WIDTH - road_half_width)

    #Place off screen if there isn't space for it next to the road
    distance_from_road = max_offset_x*10 
    if dist_upper >= dist_lower:
        distance_from_road = random.randint(dist_lower, dist_upper)
    x = road_mid_x + side * (road_half_width + distance_from_road)
    y = bottom_y

    return x, y

class Tree:
    TRUNK_COLOR = (139, 69, 19)
    LEAF_COLOR = (34, 139, 34)

    TRUNK_WIDTH = 5
    TRUNK_HEIGHT = 15
    LEAF_RADIUS = 10

    TRUE_HALF_WIDTH = TRUNK_WIDTH / 2 + LEAF_RADIUS * 1.5
    TRUE_HEIGHT = TRUNK_HEIGHT + LEAF_RADIUS * 2

    def __init__(self, mid_x, bottom_y):
        self.mid_x = mid_x
        self.bottom_y = bottom_y

    def draw(self, screen, camera):
        #Draw a rectangle for the trunk and 3 circles for the leaves, coordinates are at the bottom center of the trunk
        screen_x, screen_y = camera.to_screen_coordinates((self.mid_x, self.bottom_y))

        pygame.draw.rect(screen, self.TRUNK_COLOR, (screen_x - self.TRUNK_WIDTH / 2, screen_y - self.TRUNK_HEIGHT, self.TRUNK_WIDTH, self.TRUNK_HEIGHT))
        pygame.draw.circle(screen, self.LEAF_COLOR, (screen_x - self.LEAF_RADIUS / 2, screen_y - self.TRUNK_HEIGHT), self.LEAF_RADIUS)
        pygame.draw.circle(screen, self.LEAF_COLOR, (screen_x + self.LEAF_RADIUS / 2, screen_y - self.TRUNK_HEIGHT), self.LEAF_RADIUS)
        pygame.draw.circle(screen, self.LEAF_COLOR, (screen_x, screen_y - self.TRUNK_HEIGHT - self.LEAF_RADIUS), self.LEAF_RADIUS)