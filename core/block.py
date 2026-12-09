from core.settings import *
from core.AABB import *

class Block:
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z

        self.width = 1
        self.height = 1
        self.depth = 1

    def AABB(self):
        return AABB(
            self.x,
            self.y,
            self.z,

            self.width,
            self.height,
            self.width,
        )