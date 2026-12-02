class Camera:
    def __init__(self, x_offset=0, y_offset=0):
        self.x_offset = x_offset
        self.y_offset = y_offset

    def reset(self):
        self.x_offset = 0
        self.y_offset = 0

    def move(self, dy, dx=0):
        self.x_offset += dx
        self.y_offset += dy
        if self.y_offset > 0:
            self.y_offset = 0

    def follow(self, target_x, target_y, anchor_screen_x, anchor_screen_y):
        # screen_coord = world_coord - offset  =>  offset = target - anchor
        self.x_offset = target_x - anchor_screen_x
        self.y_offset = target_y - anchor_screen_y
        if self.y_offset > 0:
            self.y_offset = 0

    def get_world_y(self, screen_y):
        return screen_y + self.y_offset

    def get_screen_x(self, world_x):
        return world_x - self.x_offset

    def get_screen_y(self, world_y):
        return world_y - self.y_offset

    def to_screen_coordinates(self, coordinate):
        return (coordinate[0] - self.x_offset, coordinate[1] - self.y_offset)