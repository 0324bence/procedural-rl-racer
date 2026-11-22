class Camera:
    def __init__(self, y_offset=0):
        self.y_offset = y_offset

    def move(self, dy):
        self.y_offset += dy
        if self.y_offset > 0:
            self.y_offset = 0

    def follow(self, target_y, anchor_screen_y):
        # screen_y = world_y - y_offset
        # anchor_screen_y = target_y - y_offset
        # anchor_screen_y + y_offset = target_y
        # y_offset = target_y - anchor_screen_y
        self.y_offset = (target_y - anchor_screen_y)
        if self.y_offset > 0:
            self.y_offset = 0


    def get_world_y(self, screen_y):
        return screen_y + self.y_offset

    def get_screen_y(self, world_y):
        return world_y - self.y_offset

    def to_screen_coordinates(self, coordinate):
        return (coordinate[0], coordinate[1] - self.y_offset)