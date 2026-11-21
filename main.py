# Example file showing a circle moving on screen
import pygame

HEIGHT = 600
WIDTH = 800
FPS = 60
BG_COLOR = (50, 100, 50)



# pygame setup
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Racer Game")
clock = pygame.time.Clock()
dt = 0

player_pos = pygame.Vector2(screen.get_width() / 2, screen.get_height() / 2)

running = True
while running:

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    screen.fill(BG_COLOR)

    pygame.display.flip()

    dt = clock.tick(60) / 1000

pygame.quit()