"""Voxel builders for the finished creative structures."""

import math

from core.settings import WORLD_HEIGHT


PREFAB_NAMES = ("house", "tree", "bridge", "tower")


def _world_xz(front, right, forward, local_x, local_z, center_x):
    return (
        round(front[0] + right[0] * (local_x - center_x) + forward[0] * local_z),
        round(front[1] + right[1] * (local_x - center_x) + forward[1] * local_z),
    )


def _surface_y(level, x, z):
    for y in range(WORLD_HEIGHT - 1, -1, -1):
        if level.get_block(x, y, z) is not None:
            return y
    return 0


def _place(level, x, y, z, block_id, record_undo=True):
    level.set_block(x, y, z, block_id, play_sound=False, record_undo=record_undo)


def _clear(level, x, y, z, record_undo=True):
    level.clear_block(x, y, z, record_undo=record_undo)


def _footprint_floor(level, front, right, forward, center_x, width, depth, forced_y=None):
    if forced_y is not None:
        return forced_y
    return max(
        _surface_y(level, *_world_xz(front, right, forward, x, z, center_x))
        for x in range(width)
        for z in range(depth)
    ) + 1


def _build_house(level, front, right, forward, record_undo, forced_y=None):
    width = depth = 9
    floor_y = _footprint_floor(level, front, right, forward, 4, width, depth, forced_y)
    for x in range(width):
        for z in range(depth):
            wx, wz = _world_xz(front, right, forward, x, z, 4)
            for y in range(floor_y, floor_y + 7):
                _clear(level, wx, y, wz, record_undo)
            _place(level, wx, floor_y, wz, 5, record_undo)
            boundary = x in (0, 8) or z in (0, 8)
            if not boundary:
                continue
            corner = x in (0, 8) and z in (0, 8)
            for dy in range(1, 5):
                # Leave a two block doorway in the front wall.
                if z == 0 and x in (3, 4) and dy <= 2:
                    continue
                window = dy in (2, 3) and (
                    (z in (0, 8) and x in (2, 6)) or
                    (x in (0, 8) and z in (2, 6))
                )
                block_id = 17 if corner else (20 if window else 5)
                _place(level, wx, floor_y + dy, wz, block_id, record_undo)

    # A pitched plank roof with a log ridge follows the imported cabin shape.
    for z in range(9):
        roof_y = floor_y + 5 + 4 - abs(z - 4)
        for x in range(-1, 10):
            wx, wz = _world_xz(front, right, forward, x, z, 4)
            _place(level, wx, roof_y, wz, 5, record_undo)
    for x in range(9):
        wx, wz = _world_xz(front, right, forward, x, 4, 4)
        _place(level, wx, floor_y + 9, wz, 17, record_undo)


def _build_tree(level, front, right, forward, record_undo, forced_y=None):
    x, z = front
    base_y = forced_y if forced_y is not None else _surface_y(level, x, z) + 1
    for y in range(base_y, base_y + 7):
        _place(level, x, y, z, 17, record_undo)
    # Layered, blocky crown with a wider lower canopy and rounded top.
    for dy, radius in ((3, 3), (4, 3), (5, 2), (6, 2), (7, 1), (8, 1)):
        for dx in range(-radius, radius + 1):
            for dz in range(-radius, radius + 1):
                if abs(dx) + abs(dz) <= radius * 2:
                    wx = round(x + right[0] * dx + forward[0] * dz)
                    wz = round(z + right[1] * dx + forward[1] * dz)
                    _place(level, wx, base_y + dy, wz, 18, record_undo)


def _build_bridge(level, front, right, forward, record_undo, forced_y=None):
    width, depth = 5, 13
    floor_y = _footprint_floor(level, front, right, forward, 2, width, depth, forced_y)
    for z in (0, depth - 1):
        for x in range(width):
            wx, wz = _world_xz(front, right, forward, x, z, 2)
            ground_y = _surface_y(level, wx, wz)
            for y in range(ground_y + 1, floor_y):
                _place(level, wx, y, wz, 17, record_undo)
    for x in range(width):
        for z in range(depth):
            wx, wz = _world_xz(front, right, forward, x, z, 2)
            _place(level, wx, floor_y, wz, 5, record_undo)
            if x in (0, 4) and z % 3 == 0:
                _place(level, wx, floor_y + 1, wz, 17, record_undo)
                _place(level, wx, floor_y + 2, wz, 17, record_undo)


def _build_tower(level, front, right, forward, record_undo, forced_y=None):
    width = depth = 7
    floor_y = _footprint_floor(level, front, right, forward, 3, width, depth, forced_y)
    for x in range(width):
        for z in range(depth):
            wx, wz = _world_xz(front, right, forward, x, z, 3)
            boundary = x in (0, 6) or z in (0, 6)
            _place(level, wx, floor_y, wz, 4 if boundary else 5, record_undo)
            if not boundary:
                continue
            for dy in range(1, 10):
                # Doorway and narrow arrow slits in the stone walls.
                if z == 0 and x in (3,) and dy <= 2:
                    continue
                if dy in (5, 6) and ((x in (0, 6) and z in (3,)) or (z in (0, 6) and x in (3,))):
                    continue
                block_id = 17 if x in (0, 6) and z in (0, 6) else 4
                _place(level, wx, floor_y + dy, wz, block_id, record_undo)
    for x in range(-1, 8):
        for z in range(-1, 8):
            if x in (0, 6) or z in (0, 6):
                wx, wz = _world_xz(front, right, forward, x, z, 3)
                _place(level, wx, floor_y + 10, wz, 4, record_undo)
    for x, z in ((0, 0), (0, 6), (6, 0), (6, 6)):
        wx, wz = _world_xz(front, right, forward, x, z, 3)
        _place(level, wx, floor_y + 11, wz, 17, record_undo)


_BUILDERS = {
    "house": _build_house,
    "tree": _build_tree,
    "bridge": _build_bridge,
    "tower": _build_tower,
}


def build_prefab_at(level, name, x, z, yaw=0.0, record_undo=True, forced_y=None):
    builder = _BUILDERS.get(name)
    if builder is None:
        return False
    angle = math.radians(round(float(yaw) / 90.0) * 90.0)
    forward = (-math.sin(angle), -math.cos(angle))
    right = (math.cos(angle), -math.sin(angle))
    builder(level, (int(x), int(z)), right, forward, record_undo, forced_y)
    return True


def place_prefab(level, player, name):
    """Build a block structure about seven blocks in front of the player."""
    normalized = " ".join(name.lower().replace("_", " ").split())
    if normalized == "oak tree":
        normalized = "tree"
    if normalized not in PREFAB_NAMES:
        return False
    yaw = round(player.yaw / 90.0) * 90.0
    angle = math.radians(yaw)
    x = round(player.position[0] - math.sin(angle) * 7)
    z = round(player.position[2] - math.cos(angle) * 7)
    return build_prefab_at(level, normalized, x, z, yaw)
