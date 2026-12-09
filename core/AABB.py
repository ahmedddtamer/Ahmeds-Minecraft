class AABB:
    def __init__(self, x, y, z, width, height, depth):
        self.x = x
        self.y = y
        self.z = z

        self.width = width
        self.height = height
        self.depth = depth

    @property
    def min_x(self):
        return self.x

    @property
    def max_x(self):
        return self.x + self.width

    @property
    def min_y(self):
        return self.y

    @property
    def max_y(self):
        return self.y + self.height

    @property
    def min_z(self):
        return self.z

    @property
    def max_z(self):
        return self.z + self.depth
    
    def intersects(self, other):
        return (
            self.max_x > other.min_x and
            self.min_x < other.max_x and

            self.max_y > other.min_y and
            self.min_y < other.max_y and

            self.max_z > other.min_z and
            self.min_z < other.max_z
        )