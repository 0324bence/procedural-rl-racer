import pygame

class RoadSegment:
    ROAD_COLOR = (100, 100, 100)
    EDGE_COLOR = (255, 255, 255)
    MID_LINE_COLOR = (255, 255, 255)

    DEBUG_FRAME = False

    def __init__(self, bottom_half_width, top_half_width, bottom_mid_x, top_mid_x, bottom_y, height, has_mid_line=True):
        self.bottom_half_width = bottom_half_width
        self.top_half_width = top_half_width
        self.bottom_mid_x = bottom_mid_x
        self.top_mid_x = top_mid_x
        self.bottom_y = bottom_y
        self.top_y = bottom_y - height
        self.height = height
        self.has_mid_line = has_mid_line

        # 4 trapezoid corners in world coordinates (width compensated for curve slope)
        self.bottom_left = (self.bottom_mid_x - self.bottom_half_width, self.bottom_y)
        self.bottom_right = (self.bottom_mid_x + self.bottom_half_width, self.bottom_y)
        self.top_left = (self.top_mid_x - self.top_half_width, self.top_y)
        self.top_right = (self.top_mid_x + self.top_half_width, self.top_y)

    def draw(self, screen, camera):
        bl = camera.to_screen_coordinates(self.bottom_left)
        tl = camera.to_screen_coordinates(self.top_left)
        tr = camera.to_screen_coordinates(self.top_right)
        br = camera.to_screen_coordinates(self.bottom_right)

        # Asphalt trapezoid fill
        pygame.draw.polygon(screen, self.ROAD_COLOR, [bl, tl, tr, br])
        # Road edges
        pygame.draw.line(screen, self.EDGE_COLOR, bl, tl, 5)
        pygame.draw.line(screen, self.EDGE_COLOR, br, tr, 5)

        if self.has_mid_line:
            bottom_mid = camera.to_screen_coordinates((self.bottom_mid_x, self.bottom_y))
            top_mid = camera.to_screen_coordinates((self.top_mid_x, self.top_y))
            pygame.draw.line(screen, self.MID_LINE_COLOR, bottom_mid, top_mid, 2)

        if self.DEBUG_FRAME:
            pygame.draw.line(screen, (255, 0, 0), tl, tr, 1)
