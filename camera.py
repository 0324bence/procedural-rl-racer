class Camera:
    def __init__(self, y_offset=0):
        self.y_offset = y_offset

    def move(self, dy):
        self.y_offset += dy
        if self.y_offset > 0:
            self.y_offset = 0

    def get_world_y(self, screen_y):
        return screen_y + self.y_offset

    def get_screen_y(self, world_y):
        return world_y - self.y_offset