import math
import random

from OpenGL.GL import *

import core.globals
from core.AABB import AABB
from core.settings import LEVEL_HEIGHT


def _draw_box(x, y, z, width, height, depth, color):
    x0, x1 = x - width / 2, x + width / 2
    z0, z1 = z - depth / 2, z + depth / 2
    y0, y1 = y, y + height
    faces = (
        ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)),
        ((x1, y0, z1), (x0, y0, z1), (x0, y1, z1), (x1, y1, z1)),
        ((x0, y0, z1), (x0, y0, z0), (x0, y1, z0), (x0, y1, z1)),
        ((x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)),
        ((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)),
        ((x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)),
    )
    glDisable(GL_TEXTURE_2D)
    glColor3f(*color)
    glBegin(GL_QUADS)
    for face in faces:
        for vertex in face:
            glVertex3fv(vertex)
    glEnd()
    glColor3f(1, 1, 1)
    glEnable(GL_TEXTURE_2D)


class HostileMob:
    ATTACK_DURATION = 0.48
    ATTACK_HIT_TIME = 0.60

    def __init__(self, x, y, z, kind="scout", model=None):
        self.position = [float(x), float(y), float(z)]
        self.kind = kind
        self.model = model
        self.max_health = 7 if kind == "brute" else 5
        self.health = self.max_health
        self.attack_timer = 0.0
        self.yaw = 0.0
        self.hurt_timer = 0.0
        self.knockback = [0.0, 0.0]
        self.velocity_y = 0.0
        self.on_ground = False
        self.attack_animation = 0.0
        self.attack_hit_done = True

    def take_damage(self, amount, source_position=None):
        self.health = max(0, self.health - amount)
        self.hurt_timer = 0.28
        # A player strike interrupts the enemy's attack before it can land.
        self.attack_animation = 0.0
        self.attack_hit_done = True
        if source_position is not None:
            dx = self.position[0] - source_position[0]
            dz = self.position[2] - source_position[2]
            distance = math.hypot(dx, dz) or 1.0
            self.knockback = [dx / distance * 4.2, dz / distance * 4.2]
            self.velocity_y = 4.0

    def update(self, dt, player):
        self.hurt_timer = max(0.0, self.hurt_timer - dt)
        self.velocity_y -= 12.0 * dt
        old_y = self.position[1]
        self._move_axis(1, self.velocity_y * dt, player.level)
        if self.position[1] == old_y and self.velocity_y < 0:
            self.velocity_y = 0.0
            self.on_ground = True
        elif self.position[1] != old_y:
            self.on_ground = False
        dx = player.position[0] - self.position[0]
        dz = player.position[2] - self.position[2]
        distance = math.hypot(dx, dz)
        if distance > 0.001:
            self.yaw = math.degrees(math.atan2(dx, dz))
        self.attack_timer = max(0.0, self.attack_timer - dt)

        knockback_active = math.hypot(*self.knockback) > 0.05
        if knockback_active:
            self._move_axis(0, self.knockback[0] * dt, player.level)
            self._move_axis(2, self.knockback[1] * dt, player.level)
            decay = max(0.0, 1.0 - 7.0 * dt)
            self.knockback[0] *= decay
            self.knockback[1] *= decay

        if self.attack_animation > 0.0 and not knockback_active:
            self.attack_animation = max(0.0, self.attack_animation - dt)
            progress = 1.0 - self.attack_animation / self.ATTACK_DURATION
            if not self.attack_hit_done and progress >= self.ATTACK_HIT_TIME:
                self.attack_hit_done = True
                self._try_hit_player(player)
            return

        if distance <= 1.35 and not knockback_active:
            mob_box = self.collision_box()
            player_box = player.AABB()
            vertical_gap = max(
                0.0,
                player_box.min_y - mob_box.max_y,
                mob_box.min_y - player_box.max_y,
            )
            can_reach = vertical_gap <= 0.25 and self._can_see_player(player)
            if can_reach and self.attack_timer == 0.0:
                self.attack_timer = 1.15
                self.attack_animation = self.ATTACK_DURATION
                self.attack_hit_done = False
            return
        if distance < 0.001 or knockback_active:
            return

        if math.hypot(*self.knockback) > 0.05:
            step_x = self.knockback[0] * dt
            step_z = self.knockback[1] * dt
            decay = max(0.0, 1.0 - 7.0 * dt)
            self.knockback[0] *= decay
            self.knockback[1] *= decay
        else:
            step_x = dx / distance * min(distance - 1.1, 1.35 * dt)
            step_z = dz / distance * min(distance - 1.1, 1.35 * dt)
        moved_x = self._move_axis(0, step_x, player.level)
        moved_z = self._move_axis(2, step_z, player.level)
        # A grounded enemy that runs into a one block obstacle hops up and
        # continues forward. The raised collision check prevents jumping into
        # ceilings or through two block high walls.
        if self.on_ground and (not moved_x or not moved_z):
            self._try_obstacle_hop(step_x, step_z, player.level)

    def _try_hit_player(self, player):
        dx = player.position[0] - self.position[0]
        dz = player.position[2] - self.position[2]
        if math.hypot(dx, dz) > 1.35 or not self._can_see_player(player):
            return
        mob_box = self.collision_box()
        player_box = player.AABB()
        vertical_gap = max(
            0.0,
            player_box.min_y - mob_box.max_y,
            mob_box.min_y - player_box.max_y,
        )
        if vertical_gap <= 0.25:
            # Player health uses 2 points per heart.
            damage = 4 if self.kind == "brute" else 2
            player.take_damage(damage, shake=True)

    def _can_see_player(self, player):
        start = (self.position[0], self.position[1] + 0.9, self.position[2])
        end = (player.position[0], player.position[1] + player.eye_height, player.position[2])
        dx, dy, dz = (end[axis] - start[axis] for axis in range(3))
        distance = math.sqrt(dx * dx + dy * dy + dz * dz)
        steps = max(1, int(distance * 8))
        for index in range(1, steps):
            amount = index / steps
            x = math.floor(start[0] + dx * amount)
            y = math.floor(start[1] + dy * amount)
            z = math.floor(start[2] + dz * amount)
            block_id = player.level.get_block(x, y, z)
            if block_id is None:
                continue
            block = core.globals.blocks.blocks.get(block_id)
            if block is None or not block.transparent:
                return False
        return True

    def _move_axis(self, axis, amount, level):
        if amount == 0:
            return False
        candidate = self.position[:]
        candidate[axis] += amount
        box = self.collision_box(candidate)
        min_x, max_x = math.floor(box.min_x), math.floor(box.max_x)
        min_y, max_y = math.floor(box.min_y), math.floor(box.max_y)
        min_z, max_z = math.floor(box.min_z), math.floor(box.max_z)
        for x in range(min_x, max_x + 1):
            for y in range(min_y, max_y + 1):
                for z in range(min_z, max_z + 1):
                    if level.get_block(x, y, z) is not None:
                        block_box = AABB(x, y, z, 1, 1, 1)
                        if box.intersects(block_box):
                            return False
        self.position = candidate
        return True

    def _try_obstacle_hop(self, step_x, step_z, level):
        if math.hypot(step_x, step_z) < 0.0001:
            return
        hop_height = 1.05
        raised = self.position[:]
        raised[1] += hop_height
        if self._position_blocked(raised, level):
            return

        # Move up, then retry the blocked horizontal step while elevated.
        self.position = raised
        moved_x = self._move_axis(0, step_x, level)
        moved_z = self._move_axis(2, step_z, level)
        if not moved_x and not moved_z:
            self.position[1] -= hop_height
            return
        self.velocity_y = max(self.velocity_y, 3.2)
        self.on_ground = False

    def _position_blocked(self, position, level):
        box = self.collision_box(position)
        min_x, max_x = math.floor(box.min_x), math.floor(box.max_x)
        min_y, max_y = math.floor(box.min_y), math.floor(box.max_y)
        min_z, max_z = math.floor(box.min_z), math.floor(box.max_z)
        for x in range(min_x, max_x + 1):
            for y in range(min_y, max_y + 1):
                for z in range(min_z, max_z + 1):
                    if level.get_block(x, y, z) is not None and box.intersects(AABB(x, y, z, 1, 1, 1)):
                        return True
        return False

    def collision_box(self, position=None):
        x, y, z = self.position if position is None else position
        width = 0.9 if self.kind == "brute" else 0.65
        height = 2.2 if self.kind == "brute" else 1.8
        return AABB(x - width / 2, y, z - width / 2, width, height, width)

    def draw(self):
        hurt = min(1.0, self.hurt_timer / 0.28)
        def shade(color):
            return tuple(min(1.0, c + (1.0 - c) * hurt * 0.88) for c in color)

        glPushMatrix()
        glTranslatef(*self.position)
        glRotatef(self.yaw, 0, 1, 0)

        if self.model is not None:
            hurt = min(1.0, self.hurt_timer / 0.28)
            tint = (1.0, 1.0 - hurt * 0.7, 1.0 - hurt * 0.7)
            size = 2.65 if self.kind == "brute" else 1.8
            self.model.draw_world(target_size=size, tint=tint, ground=True)
            # The imported models are single static meshes with no exposed
            # skeleton, so animate the actual model pose as it kicks instead
            # of drawing a separate block leg over it.
            if self.attack_animation > 0:
                progress = 1.0 - self.attack_animation / self.ATTACK_DURATION
                kick = self._kick_angle(progress)
                glTranslatef(0.0, 0.12 * math.sin(math.pi * min(1.0, progress)), 0.0)
                glRotatef(kick * 0.30, 1, 0, 0)
                glTranslatef(0.0, -0.12 * math.sin(math.pi * min(1.0, progress)), 0.0)
            glPopMatrix()
            return

        if self.kind == "brute":
            _draw_box(-0.19, 0.0, 0.0, 0.30, 0.72, 0.38, shade((0.30, 0.16, 0.20)))
            self._draw_kick_leg(0.19, 0.72, 0.30, 0.72, 0.38, shade((0.23, 0.11, 0.16)))
            _draw_box(0.0, 0.68, 0.0, 0.78, 0.78, 0.46, shade((0.53, 0.20, 0.16)))
            _draw_box(-0.50, 0.66, 0.0, 0.28, 0.80, 0.38, shade((0.40, 0.16, 0.15)))
            self._draw_attack_arm(0.50, 1.30, 0.28, 0.80, 0.38, shade((0.40, 0.16, 0.15)))
            _draw_box(0.0, 1.42, 0.0, 0.68, 0.62, 0.62, shade((0.49, 0.27, 0.19)))
        else:
            # Blue trousers, a teal tunic, and square green arms and head.
            _draw_box(-0.16, 0.0, 0.0, 0.26, 0.72, 0.34, shade((0.16, 0.24, 0.55)))
            self._draw_kick_leg(0.16, 0.72, 0.26, 0.72, 0.34, shade((0.13, 0.19, 0.43)))
            _draw_box(0.0, 0.70, 0.0, 0.62, 0.70, 0.36, shade((0.12, 0.48, 0.38)))
            _draw_box(-0.43, 0.68, 0.0, 0.22, 0.72, 0.30, shade((0.29, 0.57, 0.34)))
            self._draw_attack_arm(0.43, 1.28, 0.22, 0.72, 0.30, shade((0.24, 0.49, 0.29)))
            _draw_box(0.0, 1.38, 0.0, 0.60, 0.58, 0.58, shade((0.31, 0.62, 0.36)))
        _draw_box(-0.15, 1.66, 0.31, 0.12, 0.11, 0.06, (0.94, 0.93, 0.78))
        _draw_box(0.15, 1.66, 0.31, 0.12, 0.11, 0.06, (0.94, 0.93, 0.78))
        _draw_box(-0.15, 1.68, 0.35, 0.05, 0.07, 0.03, (0.12, 0.12, 0.10))
        _draw_box(0.15, 1.68, 0.35, 0.05, 0.07, 0.03, (0.12, 0.12, 0.10))
        _draw_box(0.0, 1.51, 0.31, 0.19, 0.07, 0.06, (0.12, 0.22, 0.13))

        glPopMatrix()

    def _draw_attack_arm(self, x, shoulder_y, width, height, depth, color):
        swing = 0.0
        if self.attack_animation > 0:
            progress = 1.0 - self.attack_animation / self.ATTACK_DURATION
            swing_phase = max(0.0, min(1.0, (progress - 0.08) / 0.84))
            swing = math.sin(swing_phase * math.pi) * -112.0
        glPushMatrix()
        glTranslatef(x, shoulder_y, 0)
        glRotatef(swing, 1, 0, 0)
        _draw_box(0, -height / 2, 0, width, height, depth, color)
        glPopMatrix()

    def _draw_kick_leg(self, x, hip_y, width, height, depth, color):
        kick_angle = self._kick_angle(1.0 - self.attack_animation / self.ATTACK_DURATION) if self.attack_animation > 0 else 0.0

        glPushMatrix()
        glTranslatef(x, hip_y, 0.02)
        glRotatef(kick_angle, 1, 0, 0)
        _draw_box(0, -height / 2, 0, width, height, depth, color)
        glPopMatrix()

    def _kick_angle(self, progress):
        if progress < 0.24:
            return -32.0 * (progress / 0.24)
        if progress < self.ATTACK_HIT_TIME:
            phase = (progress - 0.24) / (self.ATTACK_HIT_TIME - 0.24)
            eased = phase * phase * (3.0 - 2.0 * phase)
            return -32.0 - 78.0 * eased
        phase = min(1.0, (progress - self.ATTACK_HIT_TIME) / (1.0 - self.ATTACK_HIT_TIME))
        eased = phase * phase * (3.0 - 2.0 * phase)
        return -110.0 * (1.0 - eased)

class FoodDrop:
    def __init__(self, x, y, z, model=None):
        self.position = [float(x), float(y) + 0.35, float(z)]
        self.velocity_y = 1.5
        self.age = 0.0
        self.model = model

    def update(self, dt, player):
        self.age += dt
        self.velocity_y -= 9.8 * dt
        next_y = self.position[1] + self.velocity_y * dt
        if self.velocity_y < 0 and player.level.get_block(
            math.floor(self.position[0]), math.floor(next_y - 0.15), math.floor(self.position[2])
        ) is not None:
            self.velocity_y = 0
        else:
            self.position[1] = next_y

        dx = player.position[0] - self.position[0]
        dy = player.position[1] + 0.8 - self.position[1]
        dz = player.position[2] - self.position[2]
        if dx * dx + dy * dy + dz * dz <= 1.8:
            player.food_items += 1
            core.globals.FOOD_ITEMS = player.food_items
            return True
        return self.age > 180

    def draw(self):
        bob = math.sin(self.age * 4.0) * 0.08
        if self.model is None:
            _draw_box(self.position[0], self.position[1] + bob, self.position[2], 0.28, 0.28, 0.28, (0.9, 0.28, 0.08))
            return
        glPushMatrix()
        glTranslatef(self.position[0], self.position[1] + bob, self.position[2])
        glRotatef(self.age * 70.0, 0, 1, 0)
        self.model.draw_world()
        glPopMatrix()


def find_spawn(level, player):
    px, _, pz = player.position
    for _ in range(24):
        x = math.floor(px + random.choice((-1, 1)) * random.randint(12, 25))
        z = math.floor(pz + random.choice((-1, 1)) * random.randint(12, 25))
        for y in range(LEVEL_HEIGHT - 2, 1, -1):
            if level.get_block(x, y, z) is None:
                continue
            if level.get_block(x, y + 1, z) is None and level.get_block(x, y + 2, z) is None:
                return x + 0.5, y + 1, z + 0.5
            break
    return None
