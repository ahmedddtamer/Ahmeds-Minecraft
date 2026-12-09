import pygame
import time
import os
import json
import re
import random
import tempfile
import math
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
from core.player import *
from core.render import *
from core.level import *
from core.settings import *
from core.particle import *
from core.gui import *
from core.prefabs import build_prefab_at
import core.terrain
import core.globals
from core.survival import FoodDrop, HostileMob, find_spawn


class App:

    def __init__(self):
        self.running = True
        self.search_open = False
        self.search_text = ""
        self.search_message = ""
        self.pending_structure = None
        self.placing_structure = None
        self.current_world_file = None
        self.worlds = []
        self.world_menu_creating = False
        self.world_mode = "survival"
        self.world_name_text = ""
        self.world_menu_message = ""
        self.world_menu_scroll = 0
        self.world_menu_deleting = False
        self.world_menu_delete_index = None
        self.settings_open = False
        self.settings_values = {
            "sound": 0.25,
            "sensitivity": MOUSE_SENS,
            "render_distance": RENDER_DISTANCE,
            "hud_scale": GUI_SCALE,
            "high_contrast": False,
            "reduce_camera_shake": False,
        }
        self.settings_dragging = None
        self.hostile_mobs = []
        self.food_drops = []
        self.mob_spawn_timer = 6.0
        self.attack_cooldown = 0.0
        self.attack_key_was_down = False
        self.weapon_swing = -1.0
        self.pause_open = False
        self.death_open = False
        self.outside_countdown = None
        self.return_to_menu = False
        self.autosave_interval = 60.0
        self.last_autosave = time.perf_counter()

        self.tick_time = 1.0 / TPS
        self.previous = time.perf_counter()
        self.accumulator = 0.0

        self.init()

    # ---------------------------------------------------------
    # Initialization
    # ---------------------------------------------------------

    def init(self):
        pygame.init()
        pygame.display.set_caption("AHMED'S MINECRAFT")
        pygame.mixer.init()

       # pygame.mixer.music.load(BACKGROUND_MUSIC)
       # pygame.mixer.music.play(-1)
       # pygame.mixer.music.set_volume(VOLUMN)

        self.display = (900, 600)

        pygame.display.set_mode(
            self.display,
            DOUBLEBUF | OPENGL | pygame.RESIZABLE,
            vsync=VSYNC
        )

        icon = pygame.image.load(ICON_DIR)
        pygame.display.set_icon(icon)

        glEnable(GL_DEPTH_TEST)
        glEnable(GL_TEXTURE_2D)

        self.clock = pygame.time.Clock()
        self.seed = random.randint(-999999999999, 999999999999)

        self.blocks = Blocks()
        core.globals.blocks = self.blocks

        self.level = Level(self.blocks.blocks)
        self.render = Render(TEXTURE_SRC, self.level, self.display)
        self.gui = GUI(self.display)
        self.load_settings()
        self.apply_settings()

        self.inv = self.blocks.inv

        core.globals.display = self.display

        pygame.event.set_grab(False)
        pygame.mouse.set_visible(True)
        self.show_loading_screen(0.12, "Loading game...")
        self.worlds = self.load_world_index()
        self.show_loading_screen(1.0, "Ready!")
        pygame.time.delay(450)

    # ---------------------------------------------------------
    # World
    # ---------------------------------------------------------

    def load_world_index(self):
        os.makedirs(SAVE_DIR, exist_ok=True)
        index_path = os.path.join(SAVE_DIR, "worlds.json")
        worlds = []
        if os.path.isfile(index_path):
            try:
                with open(index_path, "r", encoding="utf-8") as index_file:
                    data = json.load(index_file)
                if not isinstance(data, dict) or not isinstance(data.get("worlds"), list):
                    raise ValueError("World list has an invalid format")
                worlds = []
                known_names = set()
                known_files = set()
                for world in data["worlds"]:
                    if not isinstance(world, dict):
                        continue
                    name, filename = world.get("name"), world.get("file")
                    if not isinstance(name, str) or not name.strip() or not isinstance(filename, str):
                        continue
                    if os.path.basename(filename) != filename or filename in (".", ".."):
                        continue
                    if name.casefold() in known_names or filename.casefold() in known_files:
                        continue
                    mode = world.get("mode", "survival")
                    if mode not in ("survival", "creative"):
                        mode = "survival"
                    worlds.append({"name": name, "file": filename, "mode": mode})
                    known_names.add(name.casefold())
                    known_files.add(filename.casefold())
                return worlds
            except (OSError, ValueError, TypeError) as error:
                self.world_menu_message = f"Could not read world list: {error}"
                return []

        if os.path.isfile(os.path.join(SAVE_DIR, "level.ls")):
            worlds = [{"name": "test", "file": "level.ls", "mode": "survival"}]
            try:
                self.save_world_index(worlds)
            except OSError as error:
                self.world_menu_message = f"Could not save world list: {error}"
            return worlds
        return worlds

    def save_world_index(self, worlds=None):
        os.makedirs(SAVE_DIR, exist_ok=True)
        index_path = os.path.join(SAVE_DIR, "worlds.json")
        fd, temporary_path = tempfile.mkstemp(prefix=".worlds-", suffix=".tmp", dir=SAVE_DIR)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as index_file:
                json.dump({"worlds": worlds if worlds is not None else self.worlds}, index_file, indent=2)
                index_file.flush()
                os.fsync(index_file.fileno())
            os.replace(temporary_path, index_path)
        except Exception:
            if os.path.exists(temporary_path):
                os.remove(temporary_path)
            raise

    def build_world_boundary_wall(self, level):
        """Build a continuous 18-block-high glass wall at the map edge."""
        half = LEVEL_SIZE // 2
        low, high = -half, half - 1
        edge = set()
        for coordinate in range(low, high + 1):
            edge.add((low, coordinate))
            edge.add((high, coordinate))
            edge.add((coordinate, low))
            edge.add((coordinate, high))

        surface_y = 0
        for x, z in edge:
            for y in range(LEVEL_HEIGHT - 1, -1, -1):
                if level.get_block(x, y, z) is not None:
                    surface_y = max(surface_y, y)
                    break
        wall_top = min(LEVEL_HEIGHT - 1, surface_y + 18)

        for x, z in edge:
            for y in range(wall_top + 1):
                if level.get_block(x, y, z) != 20:
                    level.set_block(
                        x, y, z, 20,
                        LOAD_WORLD=True,
                        play_sound=False,
                        record_undo=False,
                    )
        for chunk in level.level.values():
            chunk.dirty = True

    def show_loading_screen(self, progress, message):
        width, height = self.get_display_size()
        glClearColor(0.08, 0.10, 0.08, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        self.gui.draw_loading_screen(progress, message, width, height)
        pygame.display.flip()
        pygame.event.pump()

    def load_settings(self):
        path = os.path.join(SAVE_DIR, "settings.json")
        try:
            with open(path, "r", encoding="utf-8") as settings_file:
                loaded = json.load(settings_file)
            if isinstance(loaded, dict):
                self.settings_values.update({key: value for key, value in loaded.items() if key in self.settings_values})
        except (OSError, ValueError, TypeError):
            pass
        values = self.settings_values
        values["sound"] = max(0.0, min(1.0, float(values["sound"])))
        values["sensitivity"] = max(0.1, min(1.5, float(values["sensitivity"])))
        values["render_distance"] = max(2, min(8, int(values["render_distance"])))
        values["hud_scale"] = max(1, min(4, int(values["hud_scale"])))
        values["high_contrast"] = bool(values["high_contrast"])
        values["reduce_camera_shake"] = bool(values["reduce_camera_shake"])

    def save_settings(self):
        os.makedirs(SAVE_DIR, exist_ok=True)
        path = os.path.join(SAVE_DIR, "settings.json")
        with open(path, "w", encoding="utf-8") as settings_file:
            json.dump(self.settings_values, settings_file, indent=2)

    def apply_settings(self):
        values = self.settings_values
        self.gui.hud_scale = values["hud_scale"]
        self.gui.high_contrast = values["high_contrast"]
        core.globals.REDUCE_CAMERA_SHAKE = values["reduce_camera_shake"]
        if hasattr(self, "render"):
            self.render.set_render_distance(values["render_distance"])
        if hasattr(self, "player"):
            self.player.mouse_sensitivity = values["sensitivity"]
        seen = set()
        for block in self.blocks.blocks.values():
            for sound in (block.sound_break, block.sound_place, block.sound_walk):
                if id(sound) not in seen:
                    sound.set_volume(values["sound"])
                    seen.add(id(sound))

    def update_setting_from_mouse(self, key, x, slider_rect):
        fraction = max(0.0, min(1.0, (x - slider_rect.left) / max(1, slider_rect.width)))
        ranges = {
            "sound": (0.0, 1.0),
            "sensitivity": (0.1, 1.5),
            "render_distance": (2, 8),
            "hud_scale": (1, 4),
        }
        minimum, maximum = ranges[key]
        value = minimum + fraction * (maximum - minimum)
        if key in ("render_distance", "hud_scale"):
            value = int(round(value))
        self.settings_values[key] = value
        self.apply_settings()

    def start_world(self, world, allow_missing=False, mode=None):
        filename = world["file"]
        if os.path.basename(filename) != filename:
            raise ValueError("Invalid world save path")
        core.globals.PLAYER_POS = START_POSITION.copy()
        core.globals.PLAYER_YAW = START_YAW
        core.globals.PLAYER_PITCH = START_PITCH
        core.globals.PLAYER_HEALTH = 20
        core.globals.PLAYER_HUNGER = 20
        core.globals.FOOD_ITEMS = START_FOOD_ITEMS
        core.globals.RUNNING = False
        core.globals.particles.clear()
        self.pause_open = False
        self.death_open = False
        self.outside_countdown = None
        self.return_to_menu = False

        level = Level(self.blocks.blocks)
        save_path = os.path.join(SAVE_DIR, filename)
        self.show_loading_screen(0.02, "Loading world...")
        if os.path.isfile(save_path):
            if not level.loadWorld(filename, progress_callback=self.show_loading_screen):
                raise ValueError(f"Save is damaged or unreadable: {level.last_load_error or 'unknown format'}")
        elif allow_missing:
            core.terrain.generate(
                level,
                level_height=LEVEL_HEIGHT,
                level_size=LEVEL_SIZE,
                seed=random.randint(-999999999999, 999999999999),
                progress_callback=self.show_loading_screen,
            )
        else:
            raise FileNotFoundError(f"Save file '{filename}' is missing")

        self.show_loading_screen(0.96, "Building the glass boundary...")
        self.build_world_boundary_wall(level)
        self.show_loading_screen(0.99, "Entering world...")

        mode = mode or world.get("mode", "survival")
        if mode not in ("survival", "creative"):
            mode = "survival"
        player = Player(level)
        player.survival_mode = mode == "survival"
        player.flight_enabled = False if player.survival_mode else CAN_FLY
        player.mouse_sensitivity = self.settings_values["sensitivity"]
        self.current_world_mode = mode
        self.current_world_file = filename
        self.level = level
        self.player = player
        self.hostile_mobs = []
        self.food_drops = []
        self.player.solid_entities = self.hostile_mobs
        self.mob_spawn_timer = 6.0
        self.attack_cooldown = 0.0
        self.attack_key_was_down = False
        self.weapon_swing = -1.0
        self.render.level = level
        self.render._cached_player_chunk = None
        self.render._cached_chunk_list = []

    def create_world(self):
        name = self.world_name_text.strip()
        if not name:
            self.world_menu_message = "Enter a world name first."
            return False
        if any(world["name"].casefold() == name.casefold() for world in self.worlds):
            self.world_menu_message = "A world with that name already exists."
            return False

        base_file = re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_").lower() or "world"
        filename = f"{base_file}.ls"
        suffix = 2
        known_files = {world["file"].casefold() for world in self.worlds}
        while filename.casefold() in known_files or os.path.exists(os.path.join(SAVE_DIR, filename)):
            filename = f"{base_file}_{suffix}.ls"
            suffix += 1

        world = {"name": name, "file": filename, "mode": self.world_mode}
        try:
            self.start_world(world, allow_missing=True, mode=self.world_mode)
            self.show_loading_screen(0.995, "Saving world...")
            if not self.level.saveWorld(filename):
                raise OSError(f"Could not create save file '{filename}'")
            updated_worlds = self.worlds + [world]
            self.save_world_index(updated_worlds)
        except Exception as error:
            save_path = os.path.join(SAVE_DIR, filename)
            if os.path.isfile(save_path):
                try:
                    os.remove(save_path)
                except OSError:
                    pass
            self.current_world_file = None
            self.world_menu_message = f"Could not create world: {error}"
            return False
        self.worlds.append(world)
        return True

    def delete_world(self, index):
        if index is None or not 0 <= index < len(self.worlds):
            return
        world = self.worlds[index]
        filename = world.get("file", "")
        save_path = os.path.abspath(os.path.join(SAVE_DIR, filename))
        save_dir = os.path.abspath(SAVE_DIR)
        if os.path.dirname(save_path) != save_dir:
            self.world_menu_message = "Invalid world save path."
            return
        updated_worlds = self.worlds[:index] + self.worlds[index + 1:]
        try:
            self.save_world_index(updated_worlds)
        except OSError as error:
            self.world_menu_message = f"Could not update world list: {error}"
            return
        try:
            if os.path.isfile(save_path):
                os.remove(save_path)
        except OSError as error:
            try:
                self.save_world_index(self.worlds)
            except OSError as rollback_error:
                self.world_menu_message = f"Save could not be deleted; world list restore failed: {rollback_error}"
                return
            self.world_menu_message = f"Could not delete the world save: {error}"
            return
        self.worlds = updated_worlds
        self.world_menu_scroll = min(self.world_menu_scroll, max(0, len(self.worlds) - 1))
        self.world_menu_deleting = False
        self.world_menu_delete_index = None
        self.world_menu_message = "World deleted."

    def run_world_menu(self):
        pygame.event.set_grab(False)
        pygame.mouse.set_visible(True)

        while self.running:
            width, height = pygame.display.get_window_size()
            layout = self.gui.settings_layout(width, height) if self.settings_open else self.gui.world_menu_layout(
                width, height, self.world_menu_creating, self.world_menu_scroll,
                len(self.worlds), self.world_menu_deleting,
            )

            for event in pygame.event.get():
                layout = self.gui.settings_layout(width, height) if self.settings_open else self.gui.world_menu_layout(
                    width, height, self.world_menu_creating, self.world_menu_scroll,
                    len(self.worlds), self.world_menu_deleting,
                )
                if event.type == QUIT:
                    self.running = False
                    break

                if event.type == pygame.WINDOWRESIZED and not FULL_SCREEN:
                    self.display = (event.x, event.y)
                    self.update_projection(event.x, event.y)
                    continue

                if self.settings_open:
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        self.settings_open = False
                        self.settings_dragging = None
                    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        slider_key = next((key for key, rect in layout["sliders"].items() if rect.inflate(0, 18).collidepoint(event.pos)), None)
                        if slider_key is not None:
                            self.settings_dragging = slider_key
                            self.update_setting_from_mouse(slider_key, event.pos[0], layout["sliders"][slider_key])
                        elif layout["high_contrast"].collidepoint(event.pos):
                            self.settings_values["high_contrast"] = not self.settings_values["high_contrast"]
                            self.apply_settings()
                            self.save_settings()
                        elif layout["reduce_camera_shake"].collidepoint(event.pos):
                            self.settings_values["reduce_camera_shake"] = not self.settings_values["reduce_camera_shake"]
                            self.apply_settings()
                            self.save_settings()
                        elif layout["back_button"].collidepoint(event.pos):
                            self.settings_open = False
                            self.settings_dragging = None
                            self.save_settings()
                    elif event.type == pygame.MOUSEMOTION and self.settings_dragging:
                        slider = layout["sliders"][self.settings_dragging]
                        self.update_setting_from_mouse(self.settings_dragging, event.pos[0], slider)
                    elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.settings_dragging:
                        self.settings_dragging = None
                        self.save_settings()
                    continue

                if self.world_menu_creating:
                    if event.type == pygame.TEXTINPUT:
                        self.world_name_text = (self.world_name_text + event.text)[:32]
                        self.world_menu_message = ""
                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_ESCAPE:
                            self.world_menu_creating = False
                            self.world_name_text = ""
                            self.world_menu_message = ""
                            pygame.key.stop_text_input()
                        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                            if self.create_world():
                                pygame.key.stop_text_input()
                                pygame.event.set_grab(True)
                                pygame.mouse.set_visible(False)
                                return True
                        elif event.key == pygame.K_BACKSPACE:
                            self.world_name_text = self.world_name_text[:-1]
                    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        if layout["create_button"].collidepoint(event.pos):
                            if self.create_world():
                                pygame.key.stop_text_input()
                                pygame.event.set_grab(True)
                                pygame.mouse.set_visible(False)
                                return True
                        elif layout["cancel_button"].collidepoint(event.pos):
                            self.world_menu_creating = False
                            self.world_name_text = ""
                            self.world_menu_message = ""
                            pygame.key.stop_text_input()
                        elif layout["survival_mode_button"].collidepoint(event.pos):
                            self.world_mode = "survival"
                            self.world_menu_message = ""
                        elif layout["creative_mode_button"].collidepoint(event.pos):
                            self.world_mode = "creative"
                            self.world_menu_message = ""
                    continue

                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    if self.world_menu_deleting:
                        self.world_menu_deleting = False
                        self.world_menu_delete_index = None
                        self.world_menu_message = ""
                    else:
                        self.running = False
                        break
                if event.type == pygame.MOUSEWHEEL:
                    visible = max(1, layout.get("visible_count", 1))
                    self.world_menu_scroll = max(
                        0,
                        min(max(0, len(self.worlds) - visible), self.world_menu_scroll - event.y),
                    )
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for index, row in layout.get("world_rows", []):
                        if row.collidepoint(event.pos):
                            if self.world_menu_deleting:
                                if self.world_menu_delete_index == index:
                                    self.delete_world(index)
                                else:
                                    self.world_menu_delete_index = index
                                    self.world_menu_message = f"Click {self.worlds[index]['name']} again to delete."
                            else:
                                try:
                                    self.start_world(self.worlds[index])
                                except Exception as error:
                                    self.world_menu_message = f"Could not load world: {error}"
                                else:
                                    pygame.event.set_grab(True)
                                    pygame.mouse.set_visible(False)
                                    return True
                    if layout["delete_button"].collidepoint(event.pos):
                        self.world_menu_deleting = not self.world_menu_deleting
                        self.world_menu_delete_index = None
                        self.world_menu_message = "Choose a world to delete." if self.world_menu_deleting else ""
                    elif layout["new_button"].collidepoint(event.pos):
                        self.world_menu_creating = True
                        self.world_name_text = ""
                        self.world_mode = "survival"
                        self.world_menu_message = ""
                        pygame.key.start_text_input()
                    elif layout["settings_button"].collidepoint(event.pos):
                        self.settings_open = True
                        self.settings_dragging = None

            if not self.running:
                break

            glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
            if self.settings_open:
                self.gui.draw_settings(width, height, self.settings_values)
            else:
                self.gui.draw_world_menu(
                    self.worlds, width, height, self.world_menu_creating,
                    self.world_name_text, self.world_menu_message,
                    self.world_menu_scroll, self.world_menu_deleting, self.world_mode,
                )
            pygame.display.flip()
            self.clock.tick(60)

        return False

    # ---------------------------------------------------------
    # Window
    # ---------------------------------------------------------

    def update_projection(self, width, height):
        if width <= 0 or height <= 0:
            width, height = self.display

        glViewport(0, 0, width, height)

        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(70, width / height, 0.1, 1000.0)

        glMatrixMode(GL_MODELVIEW)

        core.globals.display = (width, height)

    def sync_display_size(self):
        width, height = pygame.display.get_window_size()
        if width > 0 and height > 0 and (width, height) != self.display:
            self.display = (width, height)
            self.update_projection(width, height)
            if hasattr(self, "gui"):
                self.gui.display = self.display
            return True
        return False

    def get_display_size(self):
        width, height = pygame.display.get_window_size()
        if width > 0 and height > 0:
            return width, height
        return self.display

    def mouse_pos_on_surface(self, window_pos):
        window_width, window_height = pygame.display.get_window_size()
        surface_width, surface_height = self.get_display_size()
        return (
            round(window_pos[0] * surface_width / max(1, window_width)),
            round(window_pos[1] * surface_height / max(1, window_height)),
        )

    def toggle_fullscreen(self):

        global FULL_SCREEN, STARTUP_DISPLAY

        entering_fullscreen = not FULL_SCREEN
        if entering_fullscreen:
            display_info = pygame.display.Info()
            target_size = (display_info.current_w, display_info.current_h)
            if target_size[0] <= 0 or target_size[1] <= 0:
                target_size = pygame.display.get_window_size()
            flags = pygame.OPENGL | pygame.DOUBLEBUF | pygame.FULLSCREEN
        else:
            target_size = STARTUP_DISPLAY
            flags = pygame.OPENGL | pygame.DOUBLEBUF | pygame.RESIZABLE

        pygame.display.set_mode(target_size, flags, vsync=VSYNC)
        FULL_SCREEN = entering_fullscreen

        width, height = self.get_display_size()
        self.display = (width, height)
        self.update_projection(width, height)
        pygame.event.set_grab(not self.pause_open)
        pygame.mouse.set_visible(self.pause_open)
        pygame.mouse.get_rel()

    # ---------------------------------------------------------
    # Events
    # ---------------------------------------------------------

    def open_build_search(self):
        self.search_open = True
        self.pending_structure = None
        self.search_message = ""
        core.globals.search_active = True
        pygame.event.set_grab(False)
        pygame.mouse.set_visible(True)

    def close_build_search(self):
        self.search_open = False
        core.globals.search_active = False
        pygame.event.set_grab(True)
        pygame.mouse.set_visible(False)
        pygame.mouse.get_rel()

    def build_structure(self, name):
        self.placing_structure = name
        self.pending_structure = None
        self.close_build_search()

    def place_selected_structure(self):
        if self.placing_structure is None:
            return False
        hit, face = self.player.look_at
        if not isinstance(hit, (tuple, list)) or len(hit) != 3:
            return False
        offsets = {
            "top": (0, 1, 0), "bottom": (0, -1, 0),
            "north": (0, 0, -1), "south": (0, 0, 1),
            "east": (1, 0, 0), "west": (-1, 0, 0),
        }
        offset = offsets.get(face)
        if offset is None:
            return False
        x, _, z = (hit[index] + offset[index] for index in range(3))
        self.level.begin_undo_group()
        try:
            placed = build_prefab_at(
                self.level,
                self.placing_structure,
                x,
                z,
                self.player.yaw,
            )
        finally:
            self.level.end_undo_group()
        if placed:
            self.placing_structure = None
        return placed

    def undo_last_action(self):
        if self.level.undo():
            print("Undid the last block edit.")
            return True
        print("There is nothing to undo.")
        return False

    def events(self):

        self.sync_display_size()

        for event in pygame.event.get():

            if event.type == QUIT:
                self.quit()
                continue

            if self.death_open:
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_m, pygame.K_ESCAPE):
                        self.leave_after_death()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    width, height = self.get_display_size()
                    layout = self.gui.death_menu_layout(width, height)
                    mouse_pos = self.mouse_pos_on_surface(event.pos)
                    if layout["respawn_button"].collidepoint(mouse_pos):
                        self.respawn_player()
                    elif layout["menu_button"].collidepoint(mouse_pos):
                        self.leave_after_death()
                continue

            if self.pause_open:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.close_pause_menu()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    width, height = self.get_display_size()
                    layout = self.gui.pause_menu_layout(width, height)
                    mouse_pos = self.mouse_pos_on_surface(event.pos)
                    if layout["resume_button"].collidepoint(mouse_pos):
                        self.close_pause_menu()
                    elif layout["respawn_button"].collidepoint(mouse_pos):
                        self.respawn_player()
                        self.pause_open = False
                    elif layout["menu_button"].collidepoint(mouse_pos):
                        self.return_to_world_menu()
                        break
                continue

            if self.search_open:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.close_build_search()
                    elif event.key == pygame.K_z and event.mod & pygame.KMOD_CTRL:
                        self.undo_last_action()
                        self.search_message = ""
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    width, height = self.get_display_size()
                    layout = self.gui.build_structure_layout(width, height)
                    mouse_pos = self.mouse_pos_on_surface(event.pos)
                    for name, rect in layout["cards"].items():
                        if rect.collidepoint(mouse_pos):
                            if self.pending_structure == name:
                                self.build_structure(name)
                            else:
                                self.pending_structure = name
                                self.search_message = f"Click {name.title()} again to build."
                            break
                    else:
                        # Clicking the world while the picker is open still
                        # performs the normal block action.
                        slot = self.inv.get(str(core.globals.active_slot), -1)
                        if event.button == 1:
                            self.player.mouse_event(1, slot)
                        elif event.button == 3:
                            self.player.mouse_event(0, slot)
                continue

            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and self.placing_structure:
                self.placing_structure = None
                continue

            if self.placing_structure and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mouse_pos = self.mouse_pos_on_surface(event.pos)
                if self.gui.hotbar_slot_at(mouse_pos) is not None:
                    continue
                self.place_selected_structure()
                continue

            if event.type == pygame.KEYDOWN and event.key == pygame.K_t:
                self.open_build_search()
                continue

            if event.type == pygame.KEYDOWN and event.key == pygame.K_o:
                self.player.toggle_flight()
                continue

            if (
                event.type == pygame.KEYDOWN and
                event.key == pygame.K_z and
                event.mod & pygame.KMOD_CTRL
            ):
                self.undo_last_action()
                continue

            if (
                event.type == pygame.KEYDOWN and
                event.key == pygame.K_ESCAPE
            ):
                self.open_pause_menu()

            elif (
                event.type == pygame.KEYDOWN and
                event.key == pygame.K_F11
            ):
                self.toggle_fullscreen()

            elif event.type in {
                pygame.WINDOWRESIZED,
                getattr(pygame, "WINDOWSIZECHANGED", -1),
                getattr(pygame, "WINDOWMAXIMIZED", -2),
                getattr(pygame, "WINDOWRESTORED", -3),
            } and not FULL_SCREEN:
                self.sync_display_size()

            elif event.type == pygame.MOUSEWHEEL:
                core.globals.active_slot = (core.globals.active_slot - event.y) % 10

            elif event.type == pygame.MOUSEBUTTONDOWN:

                if event.button == 1:
                    if self.search_open:
                        continue
                    mouse_pos = self.mouse_pos_on_surface(event.pos)
                    selected_slot = self.gui.hotbar_slot_at(mouse_pos)
                    if selected_slot is not None:
                        continue

                slot = self.inv.get(
                    str(core.globals.active_slot),
                    -1
                )

                if event.button == 1:
                    self.player.mouse_event(1, slot)

                elif event.button == 3:
                    self.player.mouse_event(0, slot)
    # ---------------------------------------------------------
    # Tick
    # ---------------------------------------------------------

    def tick(self):

        current = time.perf_counter()

        delta = current - self.previous

        self.previous = current

        self.accumulator += delta

        while self.accumulator >= self.tick_time:

            self.level.random_tick()

            self.accumulator -= self.tick_time

    # ---------------------------------------------------------
    # Helper Functions
    # ---------------------------------------------------------

    # ---------------------------------------------------------
    # Update
    # ---------------------------------------------------------

    def update(self, dt):
        self.player.solid_entities = self.hostile_mobs
        self.player.update(dt)

        # Treat leaving the generated world's horizontal footprint or falling
        # below its lower boundary as death. The regular death menu then
        # offers the same respawn and main-menu choices as combat death.
        half_world = LEVEL_SIZE / 2
        px, py, pz = self.player.position
        outside_world = (
            px < -half_world or px >= half_world or
            pz < -half_world or pz >= half_world or
            py < -16
        )
        if outside_world:
            if self.outside_countdown is None:
                self.outside_countdown = 5.0
            else:
                self.outside_countdown = max(0.0, self.outside_countdown - dt)
            if self.outside_countdown <= 0.0:
                self.player.health = 0
                core.globals.PLAYER_HEALTH = 0
        else:
            self.outside_countdown = None

        if self.player.health <= 0:
            self.death_open = True
            pygame.event.set_grab(False)
            pygame.mouse.set_visible(True)
            pygame.mouse.get_rel()
            return

        if self.player.survival_mode:
            self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
            if self.weapon_swing >= 0.0:
                self.weapon_swing += dt / 0.42
                if self.weapon_swing >= 1.0:
                    self.weapon_swing = -1.0
            attack_down = pygame.key.get_pressed()[pygame.K_f]
            if attack_down and not self.attack_key_was_down and self.attack_cooldown == 0.0:
                self.weapon_swing = 0.0
                self.attack_cooldown = 0.45
                self.attack_nearby_mob()
            self.attack_key_was_down = attack_down

            for mob in self.hostile_mobs[:]:
                if mob.health <= 0:
                    self.food_drops.append(FoodDrop(*mob.position, model=self.gui.food_drop_model))
                    self.hostile_mobs.remove(mob)
                    continue
                mob.update(dt, self.player)

            for drop in self.food_drops[:]:
                if drop.update(dt, self.player):
                    self.food_drops.remove(drop)

            self.mob_spawn_timer -= dt
            if self.mob_spawn_timer <= 0:
                if len(self.hostile_mobs) < 7:
                    spawn = find_spawn(self.level, self.player)
                    if spawn is not None:
                        kind = "brute" if random.random() < 0.35 else "scout"
                        model = self.gui.enemy_models.get(kind)
                        self.hostile_mobs.append(HostileMob(*spawn, kind=kind, model=model))
                self.mob_spawn_timer = 10.0
        else:
            self.attack_key_was_down = False
            self.food_drops.clear()

        for particle in core.globals.particles[:]:

            particle.update(dt)

            if particle.life <= 0:
                core.globals.particles.remove(particle)

    def attack_nearby_mob(self):
        direction = getattr(self.player, "direction", None)
        if direction is None:
            return
        px, py, pz = self.player.position
        eye_y = py + self.player.eye_height
        candidates = []
        for mob in self.hostile_mobs:
            dx = mob.position[0] - px
            dy = mob.position[1] + 0.8 - eye_y
            dz = mob.position[2] - pz
            distance = math.sqrt(dx * dx + dy * dy + dz * dz)
            if distance > 3.5 or distance == 0:
                continue
            facing = (dx * direction[0] + dy * direction[1] + dz * direction[2]) / distance
            if facing > 0.72:
                candidates.append((distance, mob))
        if candidates:
            candidates.sort(key=lambda candidate: candidate[0])
            candidates[0][1].take_damage(1, self.player.position)

    # ---------------------------------------------------------
    # Render
    # ---------------------------------------------------------

    def render_frame(self, dt=0.0):

        fps = int(self.clock.get_fps())
        core.globals.fps = fps

        glLoadIdentity()

        self.player.apply()

        w, h = self.get_display_size()

        self.render.update(self.player.position, dt)

        for mob in self.hostile_mobs:
            mob.draw()
        for drop in self.food_drops:
            drop.draw()

        render_particles(core.globals.particles)
        self.render.apply_night_tint()

        selected_block = self.inv.get(str(core.globals.active_slot), -1)
        placement_pos = self.player.placement_target()

        self.gui.update(
            w,
            h,
            self.player.look_at,
            placement_pos,
            selected_block in self.blocks.blocks and self.player.can_place_at(placement_pos),
            self.weapon_swing,
            flight_enabled=self.player.flight_enabled,
            survival_mode=self.player.survival_mode,
            show_weapon=self.player.survival_mode,
            weapon_bob=self.player.weapon_bob,
        )
        if self.player.damage_flash > 0:
            alpha = min(0.34, 0.34 * self.player.damage_flash / 0.35)
            glPushAttrib(GL_ALL_ATTRIB_BITS)
            glMatrixMode(GL_PROJECTION)
            glPushMatrix()
            glLoadIdentity()
            glOrtho(0, w, h, 0, -1, 1)
            glMatrixMode(GL_MODELVIEW)
            glPushMatrix()
            glLoadIdentity()
            glDisable(GL_TEXTURE_2D)
            glDisable(GL_DEPTH_TEST)
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glColor4f(0.85, 0.04, 0.025, alpha)
            glBegin(GL_QUADS)
            glVertex2f(0, 0); glVertex2f(w, 0); glVertex2f(w, h); glVertex2f(0, h)
            glEnd()
            glPopMatrix()
            glMatrixMode(GL_PROJECTION)
            glPopMatrix()
            glMatrixMode(GL_MODELVIEW)
            glPopAttrib()

        if self.world_menu_message and self.current_world_file:
            self.gui.draw_notice(self.world_menu_message, w, h)

        if self.outside_countdown is not None and not self.death_open:
            seconds_left = max(1, math.ceil(self.outside_countdown))
            self.gui.draw_outside_countdown(seconds_left, w, h)

        if self.search_open:
            self.gui.draw_build_search(w, h, self.search_message, self.pending_structure)
        elif self.placing_structure:
            self.gui.draw_structure_placement_hint(self.placing_structure, w, h)

        if self.pause_open:
            self.gui.draw_pause_menu(w, h)
        elif self.death_open:
            self.gui.draw_death_menu(w, h)

        pygame.display.flip()

    # ---------------------------------------------------------
    # Quit
    # ---------------------------------------------------------

    def quit(self):

        self.save_current_world()

        self.running = False

    def save_current_world(self):
        if self.current_world_file and hasattr(self, "player"):
            saved = self.level.saveWorld(self.current_world_file)
            self.last_autosave = time.perf_counter()
            if not saved:
                error = getattr(self.level, "last_save_error", None) or "unknown save error"
                self.world_menu_message = f"Could not save world: {error}"
                print(self.world_menu_message)
            else:
                self.world_menu_message = ""

    def open_pause_menu(self):
        self.pause_open = True
        pygame.event.set_grab(False)
        pygame.mouse.set_visible(True)
        pygame.mouse.get_rel()

    def close_pause_menu(self):
        self.pause_open = False
        pygame.event.set_grab(True)
        pygame.mouse.set_visible(False)
        pygame.mouse.get_rel()

    def return_to_world_menu(self):
        self.save_current_world()
        self.pause_open = False
        self.return_to_menu = True
        pygame.event.set_grab(False)
        pygame.mouse.set_visible(True)

    def respawn_player(self):
        self.player.position[:] = START_POSITION
        self.player.eye = [self.player.position[0], self.player.position[1] + self.player.eye_height, self.player.position[2]]
        self.player.velocity_y = 0.0
        self.player.health = 20
        self.player.hunger = 4
        self.player.food_items = START_FOOD_ITEMS
        self.player.damage_flash = 0.0
        core.globals.PLAYER_POS = self.player.position
        core.globals.PLAYER_HEALTH = self.player.health
        core.globals.PLAYER_HUNGER = self.player.hunger
        core.globals.FOOD_ITEMS = self.player.food_items
        self.hostile_mobs.clear()
        self.food_drops.clear()
        self.mob_spawn_timer = 6.0
        self.death_open = False
        pygame.event.set_grab(True)
        pygame.mouse.set_visible(False)
        pygame.mouse.get_rel()

    def leave_after_death(self):
        # Persist the world in a playable state so reopening it does not
        # immediately trigger the death screen again.
        self.player.health = 20
        self.player.hunger = 4
        self.player.food_items = START_FOOD_ITEMS
        core.globals.PLAYER_HEALTH = self.player.health
        core.globals.PLAYER_HUNGER = self.player.hunger
        core.globals.FOOD_ITEMS = self.player.food_items
        self.return_to_world_menu()

    # ---------------------------------------------------------
    # Main Loop
    # ---------------------------------------------------------

    def run(self):
        while self.running:
            if not self.run_world_menu():
                break

            self.return_to_menu = False
            self.last_autosave = time.perf_counter()
            while self.running and not self.return_to_menu:
                dt = self.clock.tick(FPS) / 1000.0
                self.events()
                if self.return_to_menu:
                    continue
                if time.perf_counter() - self.last_autosave >= self.autosave_interval:
                    self.save_current_world()
                if not self.pause_open and not self.death_open:
                    self.tick()
                    if dt < 1:
                        self.update(dt)
                self.render_frame(0.0 if self.pause_open or self.death_open else dt)

        pygame.quit()


if __name__ == "__main__":
    App().run()
