import math
import pygame
from OpenGL.GL import *
from core.settings import *
import core.globals
from core.AABB import *
from core.block import *
import random

class Player:
    def __init__(self, level):
        self.position = core.globals.PLAYER_POS.copy()
        self.bePos = self.position
        self.look_at = (None, None)
        self.width = 0.6
        self.height = 1.8
        self.eye_height = 1.62
        self.standing_height = 1.8
        self.standing_eye_height = 1.62
        self.crouching = False
        self._crouch_was_pressed = False
        self.velocity_y = 0.0
        self.gravity = GRAVITY
        self.skipTime = False
        self.gblocks = core.globals.blocks
        self.jump_velocity = 8.4
        self.on_ground = False
        self.eye = [self.position[0], self.position[1] + self.eye_height, self.position[2]]

        self.yaw = 0.0
        self.pitch = 0.0
        self.direction = (0.0, 0.0, -1.0)
        self.level = level

        self.move_speed = PLAYER_MOVE_SPEED          # Blocks per second
        self.mouse_sensitivity = MOUSE_SENS
        self.health = core.globals.PLAYER_HEALTH
        self.hunger = core.globals.PLAYER_HUNGER
        self.food_items = core.globals.FOOD_ITEMS
        self._eat_was_pressed = False
        self.hunger_timer = 0.0
        self.metabolism_timer = 0.0
        self.health_regen_timer = 0.0
        self.damage_flash = 0.0
        self.camera_shake_timer = 0.0
        self.survival_mode = False
        self.flight_enabled = CAN_FLY
        self.solid_entities = []
        self.walk_bob_time = 0.0
        self.weapon_bob = 0.0

    def take_damage(self, amount, shake=False):
        self.health = max(0, self.health - amount)
        self.damage_flash = 0.35
        if shake and not core.globals.REDUCE_CAMERA_SHAKE:
            self.camera_shake_timer = 0.24
        core.globals.PLAYER_HEALTH = self.health

    def toggle_flight(self):
        self.flight_enabled = not self.flight_enabled
        if self.flight_enabled:
            self.velocity_y = 0.0
            self.on_ground = False
        return self.flight_enabled

    def eat_food(self):
        if self.food_items <= 0 or self.hunger >= 20:
            return False
        self.food_items -= 1
        self.hunger = min(20, self.hunger + 6)
        core.globals.FOOD_ITEMS = self.food_items
        core.globals.PLAYER_HUNGER = self.hunger
        return True

    def update_survival(self, dt, eat_pressed):
        if not self.survival_mode:
            self._eat_was_pressed = eat_pressed
            core.globals.PLAYER_HEALTH = self.health
            core.globals.PLAYER_HUNGER = self.hunger
            core.globals.FOOD_ITEMS = self.food_items
            return
        if eat_pressed and not self._eat_was_pressed:
            self.eat_food()
        self._eat_was_pressed = eat_pressed

        self.hunger_timer += dt
        if self.hunger_timer >= 25.0:
            self.hunger_timer %= 25.0
            self.hunger = max(0, self.hunger - 1)

        self.metabolism_timer += dt
        if self.metabolism_timer >= 8.0:
            self.metabolism_timer %= 8.0
            if self.hunger <= 0:
                self.take_damage(1)

        if 0 < self.health < 20:
            self.health_regen_timer += dt
            while self.health_regen_timer >= 15.0 and self.health < 20:
                self.health = min(20, self.health + 2)
                self.health_regen_timer -= 15.0
        else:
            self.health_regen_timer = 0.0

        core.globals.PLAYER_HEALTH = self.health
        core.globals.PLAYER_HUNGER = self.hunger
        core.globals.FOOD_ITEMS = self.food_items
    
    def AABB(self):
        x, y, z = self.position

        return AABB(
            x - self.width / 2,
            y,
            z - self.width / 2,

            self.width,
            self.height,
            self.width
        )

    def collides(self):
        player_box = self.AABB()

        x0 = math.floor(player_box.min_x)
        x1 = math.floor(player_box.max_x)

        y0 = math.floor(player_box.min_y)
        y1 = math.floor(player_box.max_y)

        z0 = math.floor(player_box.min_z)
        z1 = math.floor(player_box.max_z)

        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):

                    if self.level.get_block(x, y, z) is None:
                        continue

                    block_box = Block(x, y, z).AABB()

                    if player_box.intersects(block_box):
                        return True

        for entity in self.solid_entities:
            if player_box.intersects(entity.collision_box()):
                return True

        return False
    def move(self, dx = None, dy = None, dz = None):
        if not core.globals.RUNNING: core.globals.RUNNING = True
        if dx != None:
            self.position[0] += dx
            if self.collides() and not BLINK:
                self.position[0] -= dx
        if dy != None:
            self.position[1] += dy
            if self.collides() and not BLINK:
                self.position[1] -= dy
        if dz != None:
            self.position[2] += dz
            if self.collides() and not BLINK:
                self.position[2] -= dz
        if (dx is not None or dz is not None) and (
            int(self.position[0]) != self.bePos[0]
            or int(self.position[2]) != self.bePos[2]
        ):
            block = self.level.get_block(int(self.position[0]), int(self.position[1]) - 1, int(self.position[2]))
            if block != None:
                if not self.skipTime:
                    self.gblocks.blocks[block].sound_walk.play()
                    self.skipTime = True
                else: self.skipTime = False
    def update(self, dt):
        global PLAYER_REACH
        if self.position != core.globals.PLAYER_POS:
            self.position = core.globals.PLAYER_POS.copy()
        if self.yaw != core.globals.PLAYER_YAW: self.yaw = core.globals.PLAYER_YAW
        if self.pitch != core.globals.PLAYER_PITCH: self.pitch = core.globals.PLAYER_PITCH

        keys = pygame.key.get_pressed()
        mouse = pygame.mouse.get_pressed()
        self.damage_flash = max(0.0, self.damage_flash - dt)
        self.camera_shake_timer = max(0.0, self.camera_shake_timer - dt)

        # Mouse
        mx, my = pygame.mouse.get_rel()

        if not core.globals.search_active:
            if INVERT_MOUSE: self.yaw += mx * self.mouse_sensitivity
            else: self.yaw -= mx * self.mouse_sensitivity
            self.pitch -= my * self.mouse_sensitivity

        self.pitch = max(-89.0, min(89.0, self.pitch))

        # C toggles crouch. Standing up is blocked if the full player box
        # would intersect a ceiling or other solid block.
        crouch_pressed = keys[pygame.K_c]
        if crouch_pressed and not self._crouch_was_pressed and not self.flight_enabled:
            if self.crouching:
                self.height = self.standing_height
                self.eye_height = self.standing_eye_height
                if self.collides():
                    self.height = 0.6
                    self.eye_height = 1.05
                else:
                    self.crouching = False
            else:
                self.crouching = True
                # Crouching fits through gaps of about 0.6 blocks.
                self.height = 0.6
                self.eye_height = 1.05
        self._crouch_was_pressed = crouch_pressed

        # RAY CAST BLOCK
        yaw = math.radians(self.yaw)
        pitch = math.radians(self.pitch)

        self.direction = (
            -math.sin(yaw) * math.cos(pitch),
            math.sin(pitch),
            -math.cos(yaw) * math.cos(pitch)
        )

        self.look_at = self.raycast()
        self.update_survival(dt, keys[pygame.K_e])

        # Movement input
        move_x = 0.0
        move_z = 0.0
        move_y = 0.0

        if keys[pygame.K_w]:
            move_z += 1

        if keys[pygame.K_s]:
            move_z -= 1

        if keys[pygame.K_a]:
            move_x -= 1

        if keys[pygame.K_d]:
            move_x += 1

        hotbar_keys = (
            (pygame.K_1, pygame.K_KP1),
            (pygame.K_2, pygame.K_KP2),
            (pygame.K_3, pygame.K_KP3),
            (pygame.K_4, pygame.K_KP4),
            (pygame.K_5, pygame.K_KP5),
            (pygame.K_6, pygame.K_KP6),
            (pygame.K_7, pygame.K_KP7),
            (pygame.K_8, pygame.K_KP8),
            (pygame.K_9, pygame.K_KP9),
            (pygame.K_0, pygame.K_KP0),
        )
        for slot, key_codes in enumerate(hotbar_keys):
            if any(keys[key_code] for key_code in key_codes):
                core.globals.active_slot = slot


        can_fly = self.flight_enabled
        sprinting = keys[pygame.K_LSHIFT] and not can_fly and not self.crouching
        movement_speed = self.move_speed * (1.65 if sprinting else (0.5 if self.crouching else 1.0))
        if can_fly:
            if keys[pygame.K_SPACE]:
                move_y += 1

            if keys[pygame.K_LSHIFT]:
                move_y -= 1
        else:
            if keys[pygame.K_SPACE] and self.on_ground:
                self.velocity_y = self.jump_velocity
                self.on_ground = False

        
        # Normalize (prevents faster diagonal movement)
        length = math.hypot(move_x, move_z)

        if length > 0:
            move_x /= length
            move_z /= length

        # yaw = math.radians(self.yaw)

        forward_x = -math.sin(yaw)
        forward_z = -math.cos(yaw)

        right_x = math.cos(yaw)
        right_z = -math.sin(yaw)

        # Convert local movement to world movement
        dx = (right_x * move_x + forward_x * move_z)
        dz = (right_z * move_x + forward_z * move_z)
        dy = self.velocity_y * dt
        old_position = self.position.copy()
        
        if can_fly:
            self.on_ground = False
            self.move(
                dx * movement_speed * dt,
                move_y * movement_speed * dt,
                dz * movement_speed * dt
            )
        else:
            self.move(
                dx=dx * movement_speed * dt,
                dz=dz * movement_speed * dt
            )
        
        
        if not can_fly:
            was_on_ground = self.on_ground
            self.velocity_y -= self.gravity * dt
            old_y = self.position[1]
            self.position[1] += dy
            if self.collides():
                self.position[1] = old_y
                self.velocity_y = 0.0
                if dy < 0:
                    self.on_ground = True
                else:
                    self.on_ground = False
            else:
                self.on_ground = False

        horizontal_motion = math.hypot(
            self.position[0] - old_position[0],
            self.position[2] - old_position[2],
        )
        if horizontal_motion > 0.001:
            self.walk_bob_time += dt * 11.0
            self.weapon_bob = math.sin(self.walk_bob_time) * min(
                1.0, horizontal_motion / max(self.move_speed * dt, 0.001)
            )
        else:
            self.weapon_bob = 0.0

        self.eye = [
            self.position[0],
            self.position[1] + self.eye_height,
            self.position[2]
        ]

        core.globals.PLAYER_POS = self.position
        core.globals.PLAYER_YAW = self.yaw
        core.globals.PLAYER_PITCH = self.pitch
        core.globals.PLAYER_FACE = self.look_at[1]
        self.bePos = (int(self.position[0]), int(self.position[1]), int(self.position[2]))

    def apply(self):
        glRotatef(-self.pitch, 1, 0, 0)
        glRotatef(-self.yaw, 0, 1, 0)

        if self.camera_shake_timer > 0:
            duration = 0.24
            fade = self.camera_shake_timer / duration
            elapsed = duration - self.camera_shake_timer
            glTranslatef(
                math.sin(elapsed * 115.0) * 0.065 * fade,
                math.cos(elapsed * 89.0) * 0.042 * fade,
                0,
            )

        glTranslatef(
            -self.eye[0],
            -self.eye[1],
            -self.eye[2]
        )
    
    def raycast(self):
        global PLAYER_REACH
        ox, oy, oz = self.eye
        dx, dy, dz = self.direction

        # Current voxel
        x = math.floor(ox)
        y = math.floor(oy)
        z = math.floor(oz)

        # Direction of travel
        step_x = 1 if dx > 0 else -1
        step_y = 1 if dy > 0 else -1
        step_z = 1 if dz > 0 else -1

        # Distance to cross one block
        tDeltaX = abs(1 / dx) if dx != 0 else float("inf")
        tDeltaY = abs(1 / dy) if dy != 0 else float("inf")
        tDeltaZ = abs(1 / dz) if dz != 0 else float("inf")

        # Distance to first grid boundary
        if dx > 0:
            tMaxX = (x + 1 - ox) * tDeltaX
        else:
            tMaxX = (ox - x) * tDeltaX

        if dy > 0:
            tMaxY = (y + 1 - oy) * tDeltaY
        else:
            tMaxY = (oy - y) * tDeltaY

        if dz > 0:
            tMaxZ = (z + 1 - oz) * tDeltaZ
        else:
            tMaxZ = (oz - z) * tDeltaZ

        distance = 0.0

        while distance <= PLAYER_REACH:

            if self.level.get_block(x, y, z) is not None:
                try:
                    return (x, y, z), face
                except UnboundLocalError:
                    return (x, y, z), "top"

            if tMaxX < tMaxY:
                if tMaxX < tMaxZ:
                    x += step_x
                    distance = tMaxX
                    tMaxX += tDeltaX
                    face = "west" if step_x > 0 else "east"
                else:
                    z += step_z
                    distance = tMaxZ
                    tMaxZ += tDeltaZ
                    face = "north" if step_z > 0 else "south"
            else:
                if tMaxY < tMaxZ:
                    y += step_y
                    distance = tMaxY
                    tMaxY += tDeltaY
                    face = "bottom" if step_y > 0 else "top"
                else:
                    z += step_z
                    distance = tMaxZ
                    tMaxZ += tDeltaZ
                    face = "north" if step_z > 0 else "south"

        return None, None

    def placement_target(self):
        # Recast at the moment placement is requested. ``look_at`` is updated
        # during the player tick, so it can lag behind camera movement between
        # frames (especially on a click immediately after moving/jumping).
        self.position = core.globals.PLAYER_POS.copy()
        self.eye = [
            self.position[0],
            self.position[1] + self.eye_height,
            self.position[2],
        ]
        hit, face = self.raycast()
        if not isinstance(hit, (tuple, list)) or len(hit) != 3:
            return None
        offsets = {
            "top": (0, 1, 0),
            "bottom": (0, -1, 0),
            "north": (0, 0, -1),
            "south": (0, 0, 1),
            "east": (1, 0, 0),
            "west": (-1, 0, 0),
        }
        offset = offsets.get(face)
        if offset is None:
            return None
        return tuple(hit[axis] + offset[axis] for axis in range(3))

    def can_place_at(self, position):
        if position is None or self.level.get_block(*position) is not None:
            return False
        # Block the placement only when its volume actually overlaps the
        # player's current body. Refresh position from the shared game state
        # first, since update() may not have run yet for this input frame.
        self.position = core.globals.PLAYER_POS.copy()
        return not self.AABB().intersects(Block(*position).AABB())
    
    def mouse_event(self, click_type, tile):
        block_lookat = self.look_at
        if click_type == 1:
            position = self.placement_target()
            if tile != -1 and self.can_place_at(position):
                self.level.set_block(*position, tile)
        else:
            hit = block_lookat[0]
            if isinstance(hit, (tuple, list)) and len(hit) == 3:
                self.level.destroy_block(*hit)
