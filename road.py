import pygame

class RoadSegment:
    ROAD_COLOR = (100, 100, 100)
    EDGE_COLOR = (255, 255, 255)
    MID_LINE_COLOR = (255, 255, 255)

    DEBUG_FRAME = False

    def __init__(self, half_width, mid_x, bottom_y, height, has_mid_line=True):
        self.half_width = half_width
        self.mid_x = mid_x
        self.bottom_y = bottom_y
        self.height = height
        self.left_edge = self.mid_x - self.half_width
        self.right_edge = self.mid_x + self.half_width
        self.has_mid_line = has_mid_line

    def draw(self, screen, camera):
        screen_bottom_y = camera.get_screen_y(self.bottom_y)
        screen_top_y = screen_bottom_y - self.height

        pygame.draw.rect(screen, self.ROAD_COLOR, (self.left_edge, screen_top_y, self.half_width * 2, self.height))
        pygame.draw.line(screen, self.EDGE_COLOR, (self.left_edge, screen_top_y), (self.left_edge, screen_bottom_y), 5)
        pygame.draw.line(screen, self.EDGE_COLOR, (self.right_edge, screen_top_y), (self.right_edge, screen_bottom_y), 5)
        if self.has_mid_line:
            pygame.draw.line(screen, self.MID_LINE_COLOR, (self.mid_x, screen_top_y), (self.mid_x, screen_bottom_y), 2)

        if self.DEBUG_FRAME:
            pygame.draw.line(screen, (255, 0, 0), (self.left_edge, screen_top_y), (self.right_edge, screen_top_y), 1)
