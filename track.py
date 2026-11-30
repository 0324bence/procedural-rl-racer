from road import RoadSegment
from camera import Camera


class Track:
    SEGMENT_HEIGHT = 10
    ROAD_HALF_WIDTH = 125
    def __init__(self, start_x, start_y):
        self.start_x = start_x
        self.start_y = start_y
        self.segments = [RoadSegment(self.ROAD_HALF_WIDTH, start_x, start_y, self.SEGMENT_HEIGHT, True)]

    def update(self, camera: Camera, screen_height):
        while camera.get_screen_y(self.segments[-1].bottom_y) > 0 - self.SEGMENT_HEIGHT*5:
            self.segments.append(RoadSegment(self.ROAD_HALF_WIDTH, self.start_x, self.segments[-1].bottom_y - self.SEGMENT_HEIGHT, self.SEGMENT_HEIGHT, not self.segments[-1].has_mid_line))
        
        while self.segments and camera.get_screen_y(self.segments[0].bottom_y - self.SEGMENT_HEIGHT) > screen_height + self.SEGMENT_HEIGHT*5:
            self.segments.pop(0)

    def get_center_x(self, world_y):
        return self.start_x

    def draw(self, screen, camera): 
        for road in self.segments:
            road.draw(screen, camera)