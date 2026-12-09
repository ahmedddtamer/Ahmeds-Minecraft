from OpenGL.GL import *
from core.settings import *
from core.blocks import *
import pygame
import os
import math
import core.globals
from core.gltf_model import GLTFModel

class GUI:
    def __init__(self, display):
        self.display = display
        self.blocks = core.globals.blocks
        self.gui_texture = self.load_texture(GUI_SRC)
        self.terrain_texture = self.load_texture(TEXTURE_SRC)
        self.font = pygame.font.Font("assets/font.ttf", 18)
        self.ui_title_font = pygame.font.Font("assets/font.ttf", 21)
        self.ui_font = pygame.font.Font("assets/font.ttf", 15)
        self.ui_small_font = pygame.font.Font("assets/font.ttf", 12)
        self.ui_bold_font = pygame.font.Font("assets/font.ttf", 14)
        self.countdown_font = pygame.font.Font("assets/font.ttf", 42)
        self.countdown_warning_font = pygame.font.Font("assets/font.ttf", 26)
        self.hud_scale = GUI_SCALE
        self.high_contrast = False
        logo_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "loading_logo.png")
        try:
            self.loading_logo = pygame.image.load(logo_path).convert()
        except (pygame.error, OSError) as error:
            print(f"Could not load loading logo: {error}")
            self.loading_logo = None
        self._loading_background_cache = {}
        self.knife_sprite = self.make_knife_sprite()
        model_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "minecraft_wooden_sword", "scene.gltf")
        try:
            self.held_weapon_model = GLTFModel(model_path)
        except Exception as error:
            print(f"Could not load held weapon model: {error}")
            self.held_weapon_model = None
        food_model_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "assets", "minecraft_pixel_burger", "scene.gltf",
        )
        try:
            self.food_drop_model = GLTFModel(food_model_path)
        except Exception as error:
            print(f"Could not load burger food model: {error}")
            self.food_drop_model = None
        asset_root = os.path.dirname(os.path.dirname(__file__))
        self.enemy_models = {}
        for kind, folder in (("scout", "batim_tom"), ("brute", "endersent__please_follow")):
            enemy_path = os.path.join(asset_root, "assets", folder, "scene.gltf")
            try:
                self.enemy_models[kind] = GLTFModel(enemy_path)
            except Exception as error:
                print(f"Could not load {kind} enemy model: {error}")
                self.enemy_models[kind] = None
        self.bind(self.gui_texture)

    def make_knife_sprite(self):
        sprite = pygame.Surface((48, 72), pygame.SRCALPHA)
        pygame.draw.polygon(sprite, (28, 30, 32), ((17, 2), (27, 5), (38, 39), (28, 45), (13, 15)))
        pygame.draw.polygon(sprite, (176, 190, 197), ((18, 6), (25, 8), (34, 38), (29, 41), (15, 15)))
        pygame.draw.polygon(sprite, (228, 236, 236), ((19, 7), (22, 8), (29, 35), (26, 36)))
        pygame.draw.polygon(sprite, (72, 80, 84), ((12, 38), (34, 34), (40, 39), (15, 45)))
        pygame.draw.polygon(sprite, (39, 30, 24), ((18, 43), (29, 40), (42, 63), (34, 69), (22, 61)))
        pygame.draw.polygon(sprite, (132, 77, 39), ((21, 45), (28, 43), (37, 60), (32, 64), (25, 59)))
        pygame.draw.line(sprite, (65, 42, 29), (24, 49), (33, 47), 2)
        pygame.draw.line(sprite, (65, 42, 29), (27, 55), (36, 53), 2)
        pygame.draw.line(sprite, (65, 42, 29), (30, 61), (39, 59), 2)
        pygame.draw.polygon(sprite, (34, 39, 48), ((27, 56), (39, 55), (47, 72), (24, 72), (21, 65)))
        pygame.draw.polygon(sprite, (177, 120, 83), ((30, 57), (38, 56), (43, 69), (29, 69), (26, 64)))
        return sprite
        
    def load_texture(self, filename):
        surface = pygame.image.load(filename)
        image = pygame.image.tostring(surface, "RGBA", True)
        width, height = surface.get_size()

        texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, texture)

        glTexImage2D(
            GL_TEXTURE_2D,
            0,
            GL_RGBA,
            width,
            height,
            0,
            GL_RGBA,
            GL_UNSIGNED_BYTE,
            image
        )

        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)

        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)

        return texture

    def bind(self, texture): glBindTexture(GL_TEXTURE_2D, texture)

    @staticmethod
    def make_pixel_panel(size, fill=(32, 32, 32, 224)):
        panel = pygame.Surface(size, pygame.SRCALPHA)
        panel.fill(fill)
        pygame.draw.rect(panel, (8, 8, 8, 255), panel.get_rect(), 2)
        pygame.draw.line(panel, (145, 145, 145, 255), (2, 2), (panel.get_width() - 3, 2), 2)
        pygame.draw.line(panel, (145, 145, 145, 255), (2, 2), (2, panel.get_height() - 3), 2)
        pygame.draw.line(panel, (67, 67, 67, 255), (3, panel.get_height() - 3), (panel.get_width() - 3, panel.get_height() - 3), 2)
        pygame.draw.line(panel, (67, 67, 67, 255), (panel.get_width() - 3, 3), (panel.get_width() - 3, panel.get_height() - 3), 2)
        return panel

    @staticmethod
    def draw_pixel_meter_icons(panel, x, y, value, color, empty_color, count=10):
        shape = ("0110110", "1111111", "1111111", "0111110", "0011100", "0001000")
        half_units = max(0, min(count * 2, int(value)))
        pixel = 2
        for icon in range(count):
            units = max(0, min(2, half_units - icon * 2))
            origin_x = x + icon * 18
            for row, pattern in enumerate(shape):
                for column, cell in enumerate(pattern):
                    if cell != "1":
                        continue
                    pygame.draw.rect(panel, (10, 10, 10), (origin_x + column * pixel, y + row * pixel, pixel, pixel))
                    fill_color = empty_color
                    if units == 2 or (units == 1 and column < 3):
                        fill_color = color
                    pygame.draw.rect(panel, fill_color, (origin_x + column * pixel + 1, y + row * pixel + 1, 1, 1))

    def draw_ui_surface(self, surface, x, y, screen_height):
        pixels = pygame.image.tostring(surface, "RGBA", True)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_CULL_FACE)
        glColor4f(1, 1, 1, 1)
        glWindowPos2i(int(x), int(screen_height - y - surface.get_height()))
        glDrawPixels(
            surface.get_width(),
            surface.get_height(),
            GL_RGBA,
            GL_UNSIGNED_BYTE,
            pixels,
        )
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_CULL_FACE)
        glDisable(GL_BLEND)
        glColor4f(1, 1, 1, 1)

    def _menu_button_style(self, button, screen_button, base, border, selected=False):
        """Return a gently animated lift and brighter colors while hovered."""
        hovered = screen_button.collidepoint(pygame.mouse.get_pos())
        if not hovered:
            if self.high_contrast:
                border = (255, 255, 255, 255)
                return button, base, border, 2
            return button, base, border, 2 if selected else 1
        pulse = (math.sin(pygame.time.get_ticks() * 0.012) + 1.0) * 0.5
        lifted = button.move(0, -2)
        brighten = 18 + int(12 * pulse)
        fill = tuple(min(255, channel + brighten) for channel in base[:3]) + (base[3],)
        edge = tuple(min(255, channel + int(35 * pulse)) for channel in border[:3]) + (border[3],)
        return lifted, fill, edge, 2

    def draw_notice(self, message, width, height):
        text = self.ui_small_font.render(message, True, (255, 226, 164))
        panel = pygame.Surface((text.get_width() + 28, text.get_height() + 18), pygame.SRCALPHA)
        panel = self.make_pixel_panel(panel.get_size(), (32, 32, 32, 238))
        panel.blit(text, text.get_rect(center=panel.get_rect().center))
        self.draw_ui_surface(panel, (width - panel.get_width()) // 2, 18, height)

    def draw_loading_screen(self, progress, message, width, height):
        if self.loading_logo is not None:
            background = self._loading_background_cache.get((width, height))
            if background is None:
                image_scale = max(width / self.loading_logo.get_width(), height / self.loading_logo.get_height())
                image_size = (
                    max(width, math.ceil(self.loading_logo.get_width() * image_scale)),
                    max(height, math.ceil(self.loading_logo.get_height() * image_scale)),
                )
                background = pygame.transform.smoothscale(self.loading_logo, image_size)
                self._loading_background_cache[(width, height)] = background
            crop = pygame.Rect(
                max(0, (background.get_width() - width) // 2),
                max(0, (background.get_height() - height) // 2),
                width,
                height,
            )
            self.draw_ui_surface(background.subsurface(crop), 0, 0, height)
        else:
            glClearColor(0.10, 0.12, 0.10, 1.0)
            glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        shade = pygame.Surface((width, height), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 58))
        self.draw_ui_surface(shade, 0, 0, height)

        bar_width = int(width * 0.58)
        bar_height = 22
        bar_x = (width - bar_width) // 2
        bar_y = int(height * 0.84)
        bar = pygame.Surface((bar_width, bar_height), pygame.SRCALPHA)
        pygame.draw.rect(bar, (20, 20, 20, 235), bar.get_rect())
        pygame.draw.rect(bar, (224, 224, 224, 255), bar.get_rect(), 3)
        fill_width = int((bar_width - 8) * max(0.0, min(1.0, progress)))
        if fill_width:
            pygame.draw.rect(bar, (82, 176, 74, 255), (4, 4, fill_width, bar_height - 8))
            pygame.draw.line(bar, (157, 224, 126, 255), (4, 5), (3 + fill_width, 5), 2)
        self.draw_ui_surface(bar, bar_x, bar_y, height)
        caption = self.ui_bold_font.render(message, True, (255, 255, 255))
        self.draw_ui_surface(caption, (width - caption.get_width()) // 2, bar_y + 31, height)

    def draw_outside_countdown(self, seconds, width, height):
        warning = self.countdown_warning_font.render(
            "IF YOU DON'T GO INSIDE THE MAP YOU WILL DIE IN",
            True, (255, 35, 35),
        )
        count = self.countdown_font.render(str(seconds), True, (255, 25, 25))
        self.draw_ui_surface(warning, (width - warning.get_width()) // 2, 18, height)
        self.draw_ui_surface(count, (width - count.get_width()) // 2, 18 + warning.get_height() + 8, height)

    def draw_structure_placement_hint(self, name, width, height):
        label = f"Place {name.title()}  |  Click to build  |  Esc to cancel"
        text = self.ui_bold_font.render(label, True, (245, 245, 245))
        panel = self.make_pixel_panel((text.get_width() + 28, 42), (32, 32, 32, 224))
        panel.blit(text, text.get_rect(center=panel.get_rect().center))
        self.draw_ui_surface(panel, (width - panel.get_width()) // 2, 18, height)

    def draw_build_hint(self, width, height, under_status=False):
        panel = pygame.Surface((232, 58), pygame.SRCALPHA)
        panel.fill((32, 32, 32, 220))
        # Layered pixel borders give the hint the same blocky depth as the game UI.
        pygame.draw.rect(panel, (8, 12, 9, 255), panel.get_rect(), 3)
        pygame.draw.line(panel, (145, 145, 145, 255), (4, 4), (panel.get_width() - 5, 4), 2)
        pygame.draw.line(panel, (145, 145, 145, 255), (4, 4), (4, panel.get_height() - 5), 2)
        pygame.draw.line(panel, (67, 67, 67, 255), (5, panel.get_height() - 5), (panel.get_width() - 5, panel.get_height() - 5), 2)
        pygame.draw.line(panel, (67, 67, 67, 255), (panel.get_width() - 5, 5), (panel.get_width() - 5, panel.get_height() - 5), 2)

        pygame.draw.rect(panel, (74, 74, 74, 255), (10, 11, 38, 36))
        pygame.draw.rect(panel, (170, 170, 170, 255), (10, 11, 38, 36), 2)
        pygame.draw.rect(panel, (48, 48, 48, 255), (14, 15, 30, 28))
        key = self.ui_title_font.render("T", True, (255, 255, 255))
        panel.blit(key, key.get_rect(center=(29, 29)))
        title = self.ui_bold_font.render("BUILD STRUCTURES", True, (245, 245, 245))
        subtitle = self.ui_small_font.render("Choose a structure", True, (190, 190, 190))
        panel.blit(title, (58, 11))
        panel.blit(subtitle, (58, 32))
        if under_status:
            panel_x = 12
            panel_y = 12 + 82 + 8
        else:
            scale = min(width / 1280, height / 720) * self.hud_scale
            hotbar_width = 202 * scale
            hotbar_left = (width - hotbar_width) // 2
            panel_x = max(10, int(hotbar_left - panel.get_width() - 12))
            panel_y = max(10, height - int(22 * scale) - 10 - panel.get_height() // 2)
        self.draw_ui_surface(panel, panel_x, panel_y, height)

    def get_uv(self, x, y, w, h, for_block = False):
        if not for_block:
            u0 = x / GUI_ATLAS_W
            v0 = y / GUI_ATLAS_H

            u1 = (x + w) / GUI_ATLAS_W
            v1 = (y + h) / GUI_ATLAS_H
        else:
            u0 = x / ATLAS_SIZE
            v0 = y / ATLAS_SIZE

            u1 = (x + w) / ATLAS_SIZE
            v1 = (y + h) / ATLAS_SIZE

        return (
            u0,
            1 - v1,
            u1,
            1 - v0
        )
    def draw_crosshair(self):
        width, height = self.display

        # Scale based on the smaller screen dimension
        scale = min(width, height) / 720.0

        cross_size = max(6, int(CROSSHAIR_SIZE * scale))
        line_width = max(1, int(CROSSHAIR_WIDTH * scale))

        cx = width // 2
        cy = height // 2

        glDisable(GL_TEXTURE_2D)
        glDisable(GL_DEPTH_TEST)

        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, width, height, 0, -1, 1)

        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        glLineWidth(line_width + 2)
        glColor3f(0.0, 0.0, 0.0)
        glBegin(GL_LINES)
        glVertex2f(cx - cross_size, cy)
        glVertex2f(cx + cross_size, cy)
        glVertex2f(cx, cy - cross_size)
        glVertex2f(cx, cy + cross_size)
        glEnd()
        glLineWidth(line_width)
        glColor3f(1.0, 1.0, 1.0)
        glBegin(GL_LINES)
        glVertex2f(cx - cross_size, cy)
        glVertex2f(cx + cross_size, cy)
        glVertex2f(cx, cy - cross_size)
        glVertex2f(cx, cy + cross_size)
        glEnd()

        glPopMatrix()

        glMatrixMode(GL_PROJECTION)
        glPopMatrix()

        glMatrixMode(GL_MODELVIEW)

        glEnable(GL_DEPTH_TEST)
        glEnable(GL_TEXTURE_2D)
    def draw(self, x, y, w, h, u0, v0, u1, v1, is_block = False):
        glDisable(GL_DEPTH_TEST)

        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, self.display[0], self.display[1], 0, -1, 1)

        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        if not is_block: self.bind(self.gui_texture)
        else: self.bind(self.terrain_texture)
        glDisable(GL_CULL_FACE)

        glBegin(GL_QUADS)

        glTexCoord2f(u0, v1)
        glVertex2f(x, y)

        glTexCoord2f(u1, v1)
        glVertex2f(x + w, y)

        glTexCoord2f(u1, v0)
        glVertex2f(x + w, y + h)

        glTexCoord2f(u0, v0)
        glVertex2f(x, y + h)

        glEnd()

        glPopMatrix()

        glMatrixMode(GL_PROJECTION)
        glPopMatrix()

        glMatrixMode(GL_MODELVIEW)

        glEnable(GL_DEPTH_TEST)
        glEnable(GL_CULL_FACE)
    def draw_outline(self, x,y,z):
        e = 0.002  # Slightly larger than the block

        vertices = [
            (x-e,   y-e,   z-e),
            (x+1+e, y-e,   z-e),
            (x+1+e, y+1+e, z-e),
            (x-e,   y+1+e, z-e),

            (x-e,   y-e,   z+1+e),
            (x+1+e, y-e,   z+1+e),
            (x+1+e, y+1+e, z+1+e),
            (x-e,   y+1+e, z+1+e),
        ]

        edges = (
            (0,1), (1,2), (2,3), (3,0),
            (4,5), (5,6), (6,7), (7,4),
            (0,4), (1,5), (2,6), (3,7)
        )

        glDisable(GL_TEXTURE_2D)
        glDisable(GL_CULL_FACE)

        glLineWidth(2.0)
        glColor3f(0.0, 0.0, 0.0)

        glBegin(GL_LINES)
        for a, b in edges:
            glVertex3fv(vertices[a])
            glVertex3fv(vertices[b])
        glEnd()

        glLineWidth(1.0)
        
        glEnable(GL_CULL_FACE)
        glEnable(GL_TEXTURE_2D)
        glColor3f(1, 1, 1)

    def hotbar_slot_at(self, position):
        width, height = self.display
        scale = min(width / 1280, height / 720) * self.hud_scale
        left = (width - 202 * scale) // 2
        top = height - 22 * scale - 10
        x, y = position
        if y < top or y >= top + 22 * scale:
            return None
        slot = int((x - left) // (20 * scale))
        return slot if 0 <= slot < 10 and x < left + slot * 20 * scale + 20 * scale else None

    def draw_hotbar(self):
        HOTBAR_UV = (0, 0, 181.5, 5.5)
        HOTBAR_SIZE = (182, 22)
        width, height = self.display
        HOTBAR_SCALE = min(width / 1280, height / 720) * self.hud_scale

        atlas_x, atlas_y, atlas_w, atlas_h = HOTBAR_UV
        draw_w = HOTBAR_SIZE[0] * HOTBAR_SCALE
        draw_h = HOTBAR_SIZE[1] * HOTBAR_SCALE
        # Center horizontally, 10 px from bottom
        x = (self.display[0] - (202 * HOTBAR_SCALE)) // 2
        y = self.display[1] - draw_h - 10

        u0, v0, u1, v1 = self.get_uv(
            atlas_x,
            atlas_y,
            atlas_w,
            atlas_h
        )

        self.draw(x, y, draw_w, draw_h, u0, v0, u1, v1)

        # Reuse the end slot texture to extend the bar for the tenth item.
        slot_u0, slot_v0, slot_u1, slot_v1 = self.get_uv(161.5, 0, 20, 5.5)
        self.draw(
            x + draw_w,
            y,
            20 * HOTBAR_SCALE,
            draw_h,
            slot_u0,
            slot_v0,
            slot_u1,
            slot_v1,
        )
    def draw_selected_slot(self, slot):
        width, height = self.display
        scale = min(width / 1280, height / 720) * self.hud_scale

        # UV in atlas
        atlas_x = 0
        atlas_y = 5.5
        atlas_w = 22
        atlas_h = 6

        u0, v0, u1, v1 = self.get_uv(
            atlas_x,
            atlas_y,
            atlas_w,
            atlas_h
        )

        draw_w = 22 * scale
        draw_h = 22 * scale

        # Hotbar position (same as draw_hotbar)
        hotbar_x = (self.display[0] - (202 * scale)) // 2
        hotbar_y = self.display[1] - (22 * scale) - 10

        # Width of each slot on the hotbar
        slot_spacing = 20 * scale

        x = hotbar_x + slot * slot_spacing
        y = hotbar_y
    
        self.draw(x, y, draw_w, draw_h, u0, v0, u1, v1)

    def draw_survival_status(self, health, hunger, food, width, height, flight_enabled):
        panel = self.make_pixel_panel((252, 82), (32, 32, 32, 220))
        panel.blit(self.ui_small_font.render("HEALTH", True, (235, 235, 235)), (8, 6))
        panel.blit(self.ui_small_font.render("HUNGER", True, (235, 235, 235)), (8, 34))
        self.draw_pixel_meter_icons(panel, 64, 5, health, (205, 45, 45), (74, 30, 30))
        self.draw_pixel_meter_icons(panel, 64, 33, hunger, (218, 150, 48), (77, 57, 28))
        status = self.ui_small_font.render(f"Burger: {food}    E eat   F attack", True, (235, 235, 235))
        panel.blit(status, (8, 62))
        self.draw_ui_surface(panel, 12, 12, height)

    def get_uv_block(self, tile_x, tile_y):
        atlas_w = ATLAS_SIZE
        atlas_h = ATLAS_SIZE
        px = tile_x * TILE_SIZE
        py = tile_y * TILE_SIZE
        u0 = px / atlas_w
        u1 = (px + TILE_SIZE) / atlas_w
        v0 = 1.0 - (py / atlas_h)
        v1 = 1.0 - ((py + TILE_SIZE) / atlas_h)
        return u0, v0, u1, v1
    
    def draw_block_icon(self, slot, block_id):
        width, height = self.display
        scale = min(width / 1280, height / 720) * self.hud_scale

        try:
            block = self.blocks.blocks[block_id]
            tx, ty = block.texture_north
        except: 
            tx, ty = (1, 0)

        u0, v1, u1, v0 = self.get_uv_block(tx, ty)

        draw_w = 12 * scale
        draw_h = 12 * scale

        # Hotbar position (same as draw_hotbar)
        hotbar_x = (self.display[0] - (192 * scale)) // 2
        hotbar_y = self.display[1] - (17 * scale) - 10

        # Width of each slot on the hotbar
        slot_spacing = 20 * scale

        x = hotbar_x + slot * slot_spacing
        y = hotbar_y

        self.draw(x, y, draw_w, draw_h, u0, v0, u1, v1, True)
    
    def draw_text_box(
            self,
            text,
            x,
            y,
            padding=4,
            line_spacing=2,
            bg_color=(0, 0, 0, 100),
            text_color=(255, 255, 255, 255),
    ):
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        # Accept string or list
        if isinstance(text, str):
            lines = [text]
        else:
            lines = text

        # Render all lines
        surfaces = [
            self.font.render(line, True, text_color)
            for line in lines
        ]

        width = max(s.get_width() for s in surfaces)
        height = sum(s.get_height() for s in surfaces)
        height += line_spacing * (len(surfaces) - 1)

        # Background
        box = pygame.Surface(
            (width + padding * 2, height + padding * 2),
            pygame.SRCALPHA
        )
        box.fill(bg_color)

        # Draw text
        py = padding
        for surf in surfaces:
            box.blit(surf, (padding, py))
            py += surf.get_height() + line_spacing

        # Upload to OpenGL
        data = pygame.image.tostring(box, "RGBA", True)

        glDisable(GL_TEXTURE_2D)
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_CULL_FACE)

        glColor4f(1.0, 1.0, 1.0, 1.0)

        glRasterPos2i(0, 0)
        glWindowPos2i(x, y)

        glDrawPixels(
            box.get_width(),
            box.get_height(),
            GL_RGBA,
            GL_UNSIGNED_BYTE,
            data,
        )

        glEnable(GL_TEXTURE_2D)
        glEnable(GL_DEPTH_TEST)
        glDisable(GL_BLEND)
        glEnable(GL_CULL_FACE)

    def build_structure_layout(self, width, height):
        panel_width = min(480, width - 32)
        panel_height = min(300, height - 32)
        x = (width - panel_width) // 2
        y = (height - panel_height) // 2
        padding = 24
        gap = 8
        card_width = (panel_width - padding * 2 - gap) // 2
        card_height = 62
        cards = {}
        structures = ("house", "tree", "bridge", "tower")
        for index, name in enumerate(structures):
            column = index % 2
            row = index // 2
            card_x = x + padding + column * (card_width + gap)
            card_y = y + 86 + row * (card_height + 12)
            cards[name] = pygame.Rect(card_x, card_y, card_width, card_height)
        return {
            "panel": pygame.Rect(x, y, panel_width, panel_height),
            "cards": cards,
        }

    def draw_build_search(self, width, height, message="", selected=None):
        layout = self.build_structure_layout(width, height)
        panel_rect = layout["panel"]
        panel = self.make_pixel_panel(panel_rect.size, (32, 32, 32, 248))

        title = self.ui_title_font.render("Creative Build", True, (245, 245, 245))
        subtitle = self.ui_font.render("Build a structure in front of you", True, (190, 190, 190))
        panel.blit(title, (24, 18))
        panel.blit(subtitle, (24, 52))

        structures = (
            ("house", "Starter cabin"),
            ("tree", "Oak tree"),
            ("bridge", "Wooden crossing"),
            ("tower", "Stone lookout"),
        )
        for name, description in structures:
            button = layout["cards"][name].move(-panel_rect.x, -panel_rect.y)
            is_selected = name == selected
            base = (79, 91, 63, 255) if is_selected else (64, 64, 64, 255)
            border = (194, 205, 133, 255) if is_selected else (135, 135, 135, 220)
            button, base, border, thickness = self._menu_button_style(
                button, layout["cards"][name], base, border, is_selected
            )
            pygame.draw.rect(panel, base, button)
            pygame.draw.rect(panel, border, button, thickness)
            name_surface = self.ui_bold_font.render(name.title(), True, (245, 245, 245))
            desc_surface = self.ui_small_font.render(description, True, (190, 190, 190))
            panel.blit(name_surface, (button.x + 10, button.y + 10))
            panel.blit(desc_surface, (button.x + 10, button.y + 34))

        footer = "ESC Close"
        footer_surface = self.ui_small_font.render(footer, True, (190, 190, 190))
        panel.blit(footer_surface, (24, panel_rect.height - 32))
        if message:
            message_color = (205, 174, 121) if message.startswith("Could") else (167, 190, 135)
            message_surface = self.ui_small_font.render(message, True, message_color)
            panel.blit(message_surface, (panel_rect.width - 24 - message_surface.get_width(), 22))

        self.draw_ui_surface(panel, panel_rect.x, panel_rect.y, height)
        return layout

    def world_menu_layout(self, width, height, creating=False, scroll=0, world_count=0, deleting=False):
        panel_width = min(560, width - 32)
        panel_height = min(360 if creating else 440, height - 32)
        panel_x = (width - panel_width) // 2
        panel_y = (height - panel_height) // 2
        panel = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
        layout = {"panel": panel}

        if creating:
            layout["name_input"] = pygame.Rect(panel_x + 32, panel_y + 96, panel_width - 64, 48)
            mode_width = (panel_width - 76) // 2
            layout["survival_mode_button"] = pygame.Rect(panel_x + 32, panel_y + 184, mode_width, 48)
            layout["creative_mode_button"] = pygame.Rect(panel_x + 44 + mode_width, panel_y + 184, mode_width, 48)
            layout["create_button"] = pygame.Rect(panel_x + 32, panel_y + 278, (panel_width - 76) // 2, 44)
            layout["cancel_button"] = pygame.Rect(
                layout["create_button"].right + 12,
                panel_y + 278,
                (panel_width - 76) // 2,
                44,
            )
        else:
            rows_top = panel_y + 96
            new_y = panel.bottom - 64
            row_height = 48
            row_step = 56
            visible_count = max(0, (new_y - rows_top - 8) // row_step)
            layout["world_rows"] = [
                (index, pygame.Rect(panel_x + 32, rows_top + row * row_step, panel_width - 64, row_height))
                for row, index in enumerate(range(scroll, min(world_count, scroll + visible_count)))
            ]
            layout["visible_count"] = visible_count
            button_width = (panel_width - 76) // 2
            layout["new_button"] = pygame.Rect(panel_x + 32, new_y, button_width, 44)
            button_width = (panel_width - 100) // 3
            layout["new_button"] = pygame.Rect(panel_x + 32, new_y, button_width, 44)
            layout["settings_button"] = pygame.Rect(layout["new_button"].right + 18, new_y, button_width, 44)
            layout["delete_button"] = pygame.Rect(layout["settings_button"].right + 18, new_y, button_width, 44)

        return layout

    def draw_world_menu(self, worlds, width, height, creating=False, world_name="", message="", scroll=0, deleting=False, mode="survival"):
        layout = self.world_menu_layout(width, height, creating, scroll, len(worlds), deleting)
        panel_rect = layout["panel"]
        panel = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        panel.fill((30, 30, 30, 252) if self.high_contrast else (42, 44, 34, 250))
        pygame.draw.rect(panel, (255, 255, 255, 255) if self.high_contrast else (108, 109, 86, 220), panel.get_rect(), 3 if self.high_contrast else 2)
        pygame.draw.rect(panel, (82, 91, 64, 255), (0, 0, panel.get_width(), 6))

        title_text = "Create a World" if creating else "Select World"
        subtitle_text = "Name your world and choose a mode" if creating else "Choose a world to continue"
        panel.blit(self.ui_title_font.render(title_text, True, (229, 226, 204)), (28, 22))
        panel.blit(self.ui_font.render(subtitle_text, True, (180, 178, 157)), (30, 57))

        if creating:
            rect = layout["name_input"].move(-panel_rect.x, -panel_rect.y)
            pygame.draw.rect(panel, (33, 35, 28, 255), rect)
            pygame.draw.rect(panel, (108, 109, 86, 220), rect, 1)
            visible_name = world_name or "World name..."
            name_color = (229, 226, 204) if world_name else (145, 143, 120)
            panel.blit(self.ui_font.render(visible_name, True, name_color), (rect.x + 12, rect.y + 14))

            panel.blit(self.ui_font.render("Game Mode", True, (190, 190, 190)), (32, 154))
            for key, label, selected_mode in (
                ("survival_mode_button", "Survival", "survival"),
                ("creative_mode_button", "Creative", "creative"),
            ):
                button = layout[key].move(-panel_rect.x, -panel_rect.y)
                selected = mode == selected_mode
                base = (76, 76, 76, 255) if selected else (48, 48, 48, 255)
                border = (210, 210, 210, 255) if selected else (112, 112, 112, 220)
                button, base, border, thickness = self._menu_button_style(button, layout[key], base, border, selected)
                pygame.draw.rect(panel, base, button)
                pygame.draw.rect(panel, border, button, thickness)
                text = self.ui_bold_font.render(label, True, (255, 255, 255) if selected else (190, 190, 190))
                panel.blit(text, text.get_rect(center=button.center))

            for key, label in (("create_button", "Create World"), ("cancel_button", "Cancel")):
                button = layout[key].move(-panel_rect.x, -panel_rect.y)
                base, border = (69, 72, 52, 255), (113, 116, 88, 220)
                button, base, border, thickness = self._menu_button_style(button, layout[key], base, border)
                pygame.draw.rect(panel, base, button)
                pygame.draw.rect(panel, border, button, thickness)
                text = self.ui_bold_font.render(label, True, (229, 226, 204))
                panel.blit(text, text.get_rect(center=button.center))
        else:
            for index, row_rect in layout["world_rows"]:
                row = row_rect.move(-panel_rect.x, -panel_rect.y)
                row_base, row_border = (58, 59, 46, 255), (91, 92, 72, 180)
                row, row_base, row_border, thickness = self._menu_button_style(
                    row, row_rect, row_base, row_border,
                )
                pygame.draw.rect(panel, row_base, row)
                pygame.draw.rect(panel, row_border, row, thickness)
                world = worlds[index]
                panel.blit(self.ui_bold_font.render(world["name"], True, (224, 220, 194)), (row.x + 12, row.y + 5))
                world_mode = world.get("mode", "survival").title()
                panel.blit(self.ui_small_font.render(f"{world_mode}  |  Click to play", True, (174, 170, 145)), (row.x + 12, row.y + 25))

            new_button = layout["new_button"].move(-panel_rect.x, -panel_rect.y)
            new_base, new_border = (74, 82, 57, 255), (126, 132, 95, 220)
            new_button, new_base, new_border, thickness = self._menu_button_style(new_button, layout["new_button"], new_base, new_border)
            pygame.draw.rect(panel, new_base, new_button)
            pygame.draw.rect(panel, new_border, new_button, thickness)
            new_text = self.ui_bold_font.render("+ New World", True, (232, 230, 207))
            panel.blit(new_text, new_text.get_rect(center=new_button.center))
            settings_button = layout["settings_button"].move(-panel_rect.x, -panel_rect.y)
            settings_base, settings_border = (60, 68, 60, 255), (126, 145, 126, 220)
            settings_button, settings_base, settings_border, thickness = self._menu_button_style(settings_button, layout["settings_button"], settings_base, settings_border)
            pygame.draw.rect(panel, settings_base, settings_button)
            pygame.draw.rect(panel, settings_border, settings_button, thickness)
            settings_text = self.ui_bold_font.render("Settings", True, (235, 239, 229))
            panel.blit(settings_text, settings_text.get_rect(center=settings_button.center))
            delete_button = layout["delete_button"].move(-panel_rect.x, -panel_rect.y)
            delete_base = (91, 55, 49, 255) if deleting else (69, 59, 48, 255)
            delete_border = (151, 91, 75, 220)
            delete_button, delete_base, delete_border, thickness = self._menu_button_style(delete_button, layout["delete_button"], delete_base, delete_border, deleting)
            pygame.draw.rect(panel, delete_base, delete_button)
            pygame.draw.rect(panel, delete_border, delete_button, thickness)
            delete_text = self.ui_bold_font.render("Cancel Delete" if deleting else "Delete World", True, (242, 205, 191))
            panel.blit(delete_text, delete_text.get_rect(center=delete_button.center))
            if not worlds:
                panel.blit(self.ui_font.render("No worlds yet. Create one to begin.", True, (180, 178, 157)), (32, 112))

        if message:
            message_surface = self.ui_font.render(message, True, (255, 226, 164))
            message_box = message_surface.get_rect(
                center=(panel_rect.width // 2, panel_rect.height // 2)
            ).inflate(28, 18)
            pygame.draw.rect(panel, (31, 32, 26, 245), message_box)
            pygame.draw.rect(panel, (151, 132, 85, 255), message_box, 2)
            panel.blit(message_surface, message_surface.get_rect(center=message_box.center))

        self.draw_ui_surface(panel, panel_rect.x, panel_rect.y, height)

    def settings_layout(self, width, height):
        panel_width = min(620, width - 32)
        panel_height = min(520, height - 32)
        x, y = (width - panel_width) // 2, (height - panel_height) // 2
        slider_x = x + 240
        slider_width = panel_width - 280
        rows = {
            "sound": ("Sound volume", y + 96),
            "sensitivity": ("Mouse sensitivity", y + 168),
            "render_distance": ("Render distance", y + 240),
            "hud_scale": ("HUD scale", y + 312),
        }
        sliders = {
            key: pygame.Rect(slider_x, row_y + 25, slider_width, 14)
            for key, (_, row_y) in rows.items()
        }
        return {
            "panel": pygame.Rect(x, y, panel_width, panel_height),
            "rows": rows,
            "sliders": sliders,
            "high_contrast": pygame.Rect(x + 32, y + 390, panel_width - 64, 30),
            "reduce_camera_shake": pygame.Rect(x + 32, y + 422, panel_width - 64, 30),
            "back_button": pygame.Rect(x + panel_width - 148, y + panel_height - 48, 116, 36),
        }

    def draw_settings(self, width, height, values):
        layout = self.settings_layout(width, height)
        panel_rect = layout["panel"]
        panel = self.make_pixel_panel(panel_rect.size, (32, 32, 32, 248))
        panel.blit(self.ui_title_font.render("Settings", True, (245, 245, 245)), (28, 20))
        descriptions = {
            "sound": f"{round(values['sound'] * 100)}%",
            "sensitivity": f"{values['sensitivity']:.2f}",
            "render_distance": f"{values['render_distance']} chunks",
            "hud_scale": f"{values['hud_scale']}x",
        }
        for key, (label, row_y) in layout["rows"].items():
            local_y = row_y - panel_rect.y
            panel.blit(self.ui_font.render(label, True, (235, 235, 235)), (32, local_y))
            value_text = self.ui_small_font.render(descriptions[key], True, (220, 220, 220))
            panel.blit(value_text, (panel_rect.width - 32 - value_text.get_width(), local_y + 2))
            track = layout["sliders"][key].move(-panel_rect.x, -panel_rect.y)
            pygame.draw.rect(panel, (20, 20, 20, 255), track)
            pygame.draw.rect(panel, (175, 175, 175, 255), track, 1)
            ranges = {"sound": (0.0, 1.0), "sensitivity": (0.1, 1.5), "render_distance": (2, 8), "hud_scale": (1, 4)}
            minimum, maximum = ranges[key]
            fraction = (values[key] - minimum) / (maximum - minimum)
            fill_width = int((track.width - 4) * max(0, min(1, fraction)))
            pygame.draw.rect(panel, (108, 164, 91, 255), (track.x + 2, track.y + 2, fill_width, track.height - 4))
            knob_x = track.x + 2 + fill_width
            pygame.draw.rect(panel, (238, 238, 225, 255), (knob_x - 5, track.y - 4, 10, track.height + 8))

        for key, label in (("high_contrast", "High contrast menus"), ("reduce_camera_shake", "Reduce camera shake")):
            rect = layout[key].move(-panel_rect.x, -panel_rect.y)
            checked = values[key]
            pygame.draw.rect(panel, (42, 42, 42, 255), (rect.x, rect.y + 3, 22, 22))
            pygame.draw.rect(panel, (200, 200, 200, 255), (rect.x, rect.y + 3, 22, 22), 2)
            if checked:
                pygame.draw.line(panel, (150, 225, 120, 255), (rect.x + 4, rect.y + 14), (rect.x + 9, rect.y + 19), 3)
                pygame.draw.line(panel, (150, 225, 120, 255), (rect.x + 9, rect.y + 19), (rect.x + 19, rect.y + 7), 3)
            panel.blit(self.ui_font.render(label, True, (235, 235, 235)), (rect.x + 34, rect.y + 5))

        back = layout["back_button"].move(-panel_rect.x, -panel_rect.y)
        base, border = (63, 63, 63, 255), (145, 145, 145, 220)
        back, base, border, thickness = self._menu_button_style(back, layout["back_button"], base, border)
        pygame.draw.rect(panel, base, back)
        pygame.draw.rect(panel, border, back, thickness)
        text = self.ui_bold_font.render("Back", True, (245, 245, 245))
        panel.blit(text, text.get_rect(center=back.center))
        self.draw_ui_surface(panel, panel_rect.x, panel_rect.y, height)
        return layout
        return layout

    def pause_menu_layout(self, width, height):
        panel_width = min(420, width - 32)
        panel_height = min(320, height - 32)
        panel_x = (width - panel_width) // 2
        panel_y = (height - panel_height) // 2
        return {
            "panel": pygame.Rect(panel_x, panel_y, panel_width, panel_height),
            "resume_button": pygame.Rect(panel_x + 32, panel_y + 94, panel_width - 64, 46),
            "respawn_button": pygame.Rect(panel_x + 32, panel_y + 152, panel_width - 64, 46),
            "menu_button": pygame.Rect(panel_x + 32, panel_y + 210, panel_width - 64, 46),
        }

    def draw_pause_menu(self, width, height):
        layout = self.pause_menu_layout(width, height)
        panel_rect = layout["panel"]
        panel = self.make_pixel_panel(panel_rect.size, (32, 32, 32, 248))
        title = self.ui_title_font.render("Paused", True, (245, 245, 245))
        panel.blit(title, title.get_rect(center=(panel_rect.width // 2, 55)))

        for key, label in (
            ("resume_button", "Resume Playing"),
            ("respawn_button", "Respawn"),
            ("menu_button", "Return to Main Menu"),
        ):
            button = layout[key].move(-panel_rect.x, -panel_rect.y)
            base, border = (64, 64, 64, 255), (145, 145, 145, 220)
            button, base, border, thickness = self._menu_button_style(button, layout[key], base, border)
            pygame.draw.rect(panel, base, button)
            pygame.draw.rect(panel, border, button, thickness)
            text = self.ui_bold_font.render(label, True, (245, 245, 245))
            panel.blit(text, text.get_rect(center=button.center))

        self.draw_ui_surface(panel, panel_rect.x, panel_rect.y, height)
        return layout

    def death_menu_layout(self, width, height):
        panel_width = min(420, width - 32)
        panel_height = min(270, height - 32)
        panel_x = (width - panel_width) // 2
        panel_y = (height - panel_height) // 2
        return {
            "panel": pygame.Rect(panel_x, panel_y, panel_width, panel_height),
            "respawn_button": pygame.Rect(panel_x + 32, panel_y + 112, panel_width - 64, 46),
            "menu_button": pygame.Rect(panel_x + 32, panel_y + 174, panel_width - 64, 46),
        }

    def draw_death_menu(self, width, height):
        layout = self.death_menu_layout(width, height)
        panel_rect = layout["panel"]
        panel = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        panel.fill((46, 35, 32, 250))
        pygame.draw.rect(panel, (133, 73, 63, 235), panel.get_rect(), 2)
        pygame.draw.rect(panel, (158, 61, 52, 255), (0, 0, panel.get_width(), 5))
        title = self.ui_title_font.render("You Died", True, (245, 209, 197))
        panel.blit(title, title.get_rect(center=(panel_rect.width // 2, 62)))

        for key, label in (("respawn_button", "Respawn"), ("menu_button", "Main Menu")):
            button = layout[key].move(-panel_rect.x, -panel_rect.y)
            base, border = (75, 52, 47, 255), (151, 99, 83, 235)
            button, base, border, thickness = self._menu_button_style(button, layout[key], base, border)
            pygame.draw.rect(panel, base, button)
            pygame.draw.rect(panel, border, button, thickness)
            text = self.ui_bold_font.render(label, True, (245, 229, 218))
            panel.blit(text, text.get_rect(center=button.center))

        self.draw_ui_surface(panel, panel_rect.x, panel_rect.y, height)
        return layout

    def update(self, w, h, look_pos, placement_pos=None, placement_valid=False, weapon_swing=-1.0, flight_enabled=False, survival_mode=True, show_weapon=True, weapon_bob=0.0):
        if OUTLINED_BLOCK:
            if (
                isinstance(look_pos, (tuple, list))
                and len(look_pos) >= 1
                and isinstance(look_pos[0], (tuple, list))
                and len(look_pos[0]) == 3
            ):
                self.draw_outline(*look_pos[0])
        if not CLEAR_SCREEN:
            self.draw_crosshair()
            self.draw_hotbar()
            self.draw_selected_slot(core.globals.active_slot)
            # Keep the structure picker hint in the same HUD position in
            # both modes; creative simply leaves the status panel area empty.
            self.draw_build_hint(w, h, under_status=True)
            if survival_mode:
                self.draw_survival_status(
                    core.globals.PLAYER_HEALTH,
                    core.globals.PLAYER_HUNGER,
                    core.globals.FOOD_ITEMS,
                    w,
                    h,
                    flight_enabled,
                )

            self.inv = self.blocks.inv
            for num in self.inv: 
                self.draw_block_icon(int(num), self.inv[num])
            if show_weapon:
                self.draw_held_knife(w, h, weapon_swing, weapon_bob)
        
        self.display = core.globals.display

    def draw_held_knife(self, width, height, swing=-1.0, bob=0.0):
        scale = min(width / 1280, height / 720) * self.hud_scale
        hotbar_left = (width - 202 * scale) // 2
        hotbar_top = height - 22 * scale - 10
        hotbar_rect = pygame.Rect(hotbar_left, hotbar_top, int(202 * scale), int(22 * scale))
        if self.held_weapon_model is not None:
            self.held_weapon_model.draw_first_person(swing, bob, 1.0)
            return
        size = (120, 180)
        sprite = pygame.transform.scale(self.knife_sprite, size)
        windup = slash = 0.0
        if swing >= 0.0:
            progress = max(0.0, min(1.0, swing))
            windup = math.sin(max(0.0, min(1.0, progress / 0.50)) * math.pi)
            slash = math.sin(max(0.0, min(1.0, (progress - 0.20) / 0.48)) * math.pi)
        if swing >= 0.0 or bob:
            sprite = pygame.transform.rotate(sprite, int(-38 * windup - 78 * slash + 5 * bob))
        rect = sprite.get_rect(bottomright=(width + 72 + int(22 * slash - 8 * windup - 3 * bob), height - 28 + int(14 * slash - 8 * windup + 5 * abs(bob))))
        if rect.colliderect(hotbar_rect):
            # Fade only pixels inside the intersection, leaving the knife
            # fully opaque everywhere outside the actual hotbar bounds.
            overlap = rect.clip(hotbar_rect)
            sprite.fill((255, 255, 255, 75), (overlap.x - rect.x, overlap.y - rect.y,
                                               overlap.width, overlap.height), pygame.BLEND_RGBA_MULT)
        self.draw_ui_surface(sprite, rect.x, rect.y, height)
