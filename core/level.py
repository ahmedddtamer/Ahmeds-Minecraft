import pickle
import lzma
import os
import tempfile
import core.globals
from core.chunk import *
from core.settings import *

class Level:
    level = {}
    attrs = {}

    def __init__(self, blocks):
        global CHUNK_SIZE
        self.CHUNK_SIZE = CHUNK_SIZE
        self.blocks = blocks
        self.level = {}
        self.undo_stack = []
        self._undo_group = None
        self._applying_undo = False

    def begin_undo_group(self):
        if self._undo_group is None:
            self._undo_group = []

    def end_undo_group(self):
        if self._undo_group is None:
            return
        changes = self._undo_group
        self._undo_group = None
        if changes:
            self.undo_stack.append(changes)
            del self.undo_stack[:-100]

    def _record_undo(self, x, y, z, previous_block):
        if self._applying_undo:
            return
        change = (x, y, z, previous_block)
        if self._undo_group is not None:
            self._undo_group.append(change)
        else:
            self.undo_stack.append([change])
            del self.undo_stack[:-100]

    def undo(self):
        if not self.undo_stack:
            return False
        changes = self.undo_stack.pop()
        self._applying_undo = True
        try:
            for change in reversed(changes):
                x, y, z, previous_block = change
                chunk_x, chunk_y, chunk_z, lx, ly, lz = self.world_to_chunk(x, y, z)
                if previous_block is None:
                    chunk = self.get_chunk(chunk_x, chunk_y, chunk_z)
                    if chunk is not None:
                        chunk.blocks.pop((lx, ly, lz), None)
                        chunk.dirty = True
                        self.near_chunks_update(chunk_x, chunk_y, chunk_z, lx, ly, lz)
                else:
                    self.set_block(x, y, z, previous_block, play_sound=False, record_undo=False)
        finally:
            self._applying_undo = False
        return True

    def check_chunk(self, x, y, z):
        if (x, y, z) in self.level:
            return True
        else:
            return False
    def world_to_chunk(self, x, y, z):
        chunk_x = x // self.CHUNK_SIZE
        chunk_y = y // self.CHUNK_SIZE
        chunk_z = z // self.CHUNK_SIZE

        local_x = x % self.CHUNK_SIZE
        local_y = y % self.CHUNK_SIZE
        local_z = z % self.CHUNK_SIZE

        return chunk_x, chunk_y, chunk_z, local_x, local_y, local_z


    def chunk_to_world(self, chunk_x, chunk_y, chunk_z, local_x, local_y, local_z):
        world_x = chunk_x * self.CHUNK_SIZE + local_x
        world_y = chunk_y * self.CHUNK_SIZE + local_y
        world_z = chunk_z * self.CHUNK_SIZE + local_z

        return world_x, world_y, world_z
    def get_block(self, x, y, z):
        chunk_x, chunk_y, chunk_z, local_x, local_y, local_z = self.world_to_chunk(x, y, z)
        if self.check_chunk(chunk_x, chunk_y, chunk_z):
            return self.level[(chunk_x, chunk_y, chunk_z)].get_block(local_x, local_y, local_z)
        else:
            return None
    
    def near_chunks_update(self, chunk_x, chunk_y, chunk_z, local_x, local_y, local_z):
        x = 0
        if local_x == 0: # X-
            chunk = self.get_chunk(chunk_x - 1, chunk_y, chunk_z)
            if chunk:
                chunk.dirty = True
        if local_x == CHUNK_SIZE - 1: # X+
            chunk = self.get_chunk(chunk_x + 1, chunk_y, chunk_z)
            if chunk:
                chunk.dirty = True
        if local_y == 0: # Y-
            chunk = self.get_chunk(chunk_x, chunk_y - 1, chunk_z)
            if chunk:
                chunk.dirty = True
        if local_y == CHUNK_HEIGHT - 1: # Y+
            chunk = self.get_chunk(chunk_x, chunk_y + 1, chunk_z)
            if chunk:
                chunk.dirty = True
        if local_z == 0: # Z-
            chunk = self.get_chunk(chunk_x, chunk_y, chunk_z - 1)
            if chunk:
                chunk.dirty = True
        if local_z == CHUNK_SIZE - 1: # Z+
            chunk = self.get_chunk(chunk_x, chunk_y, chunk_z + 1)
            if chunk:
                chunk.dirty = True
    def set_block(self, x, y, z, tile, LOAD_WORLD = False, play_sound=True, record_undo=True):
        previous_block = self.get_block(x, y, z)
        chunk_x, chunk_y, chunk_z, local_x, local_y, local_z = self.world_to_chunk(x, y, z)
        if self.check_chunk(chunk_x, chunk_y, chunk_z):
            self.level[(chunk_x, chunk_y, chunk_z)].set_block(x, y, z, tile, play_sound)
        else:
            self.level[(chunk_x, chunk_y, chunk_z)] = Chunk((chunk_x, chunk_y, chunk_z), self.get_block, self.blocks)
            self.level[(chunk_x, chunk_y, chunk_z)].set_block(x, y, z, tile, play_sound)
        if not LOAD_WORLD: self.near_chunks_update(chunk_x, chunk_y, chunk_z, local_x, local_y, local_z)
        if record_undo and previous_block != tile:
            self._record_undo(x, y, z, previous_block)
    def destroy_block(self, x, y, z, LOAD_WORLD = False):
        previous_block = self.get_block(x, y, z)
        if previous_block is None:
            return
        chunk_x, chunk_y, chunk_z, local_x, local_y, local_z = self.world_to_chunk(x, y, z)
        if self.check_chunk(chunk_x, chunk_y, chunk_z): 
            self.level[(chunk_x, chunk_y, chunk_z)].destroy_block(local_x, local_y, local_z)
            if not LOAD_WORLD: self.near_chunks_update(chunk_x, chunk_y, chunk_z, local_x, local_y, local_z)
        if self.get_block(x, y, z) != previous_block:
            self._record_undo(x, y, z, previous_block)

    def clear_block(self, x, y, z, record_undo=True):
        """Remove a breakable block silently for creative structure placement."""
        previous_block = self.get_block(x, y, z)
        if previous_block is None:
            return False
        block = self.blocks.get(previous_block)
        if block and block.unbreakable:
            return False

        chunk_x, chunk_y, chunk_z, local_x, local_y, local_z = self.world_to_chunk(x, y, z)
        chunk = self.get_chunk(chunk_x, chunk_y, chunk_z)
        if chunk is None:
            return False
        chunk.blocks.pop((local_x, local_y, local_z), None)
        chunk.dirty = True
        self.near_chunks_update(chunk_x, chunk_y, chunk_z, local_x, local_y, local_z)
        if record_undo:
            self._record_undo(x, y, z, previous_block)
        return True
    def get_chunk(self, x, y, z):
        if self.check_chunk(x, y, z):
            return self.level[(x, y, z)]
        else:
            return None
    def all_blocks(self):
        out = {}
        for chunk in self.level:
            for block in self.level[chunk].blocks:
                y = block[1]
                x, z = self.chunk_to_world(chunk[0], chunk[1], block[0], block[2])
                out[(x, y, z)] = self.level[chunk].blocks[block]
        return out
    
    def saveWorld(self, filename = "level.ls"):
        temporary_file = None
        self.last_save_error = None
        try:
            glevel = {}
            for chunk in self.level: glevel[chunk] = self.level[chunk].blocks
            attrs = {
                "player_pos": core.globals.PLAYER_POS,
                "player_rotate": (core.globals.PLAYER_YAW, core.globals.PLAYER_PITCH),
                "player_health": core.globals.PLAYER_HEALTH,
                "player_hunger": core.globals.PLAYER_HUNGER,
                "food_items": core.globals.FOOD_ITEMS,
            }
            level = pickle.dumps(glevel)
            attrs = pickle.dumps(attrs)
            result = lzma.compress(level + LEVEL_SAVE_SPLIT + attrs)
            save_dir = SAVE_DIR
            os.makedirs(save_dir, exist_ok=True)
            fd, temporary_file = tempfile.mkstemp(prefix=".world-", suffix=".tmp", dir=save_dir)
            with os.fdopen(fd, "wb") as save_file:
                save_file.write(result)
                save_file.flush()
                os.fsync(save_file.fileno())
            os.replace(temporary_file, os.path.join(save_dir, filename))
            return True
        except Exception as e:
            self.last_save_error = str(e)
            print(f"Error while save level: {e}")
            if temporary_file and os.path.exists(temporary_file):
                try:
                    os.remove(temporary_file)
                except OSError:
                    pass
        return False

    def loadWorld(self, filename = "level.ls", progress_callback=None):
        self.last_load_error = None
        if os.path.isdir(SAVE_DIR): file = os.path.join(SAVE_DIR, filename)
        else: file = filename
        if not os.path.isfile(file):
            return False
        try:
            if progress_callback is not None:
                progress_callback(0.08, "Reading saved world...")
            with open(file, "rb") as save_file:
                sections = lzma.decompress(save_file.read()).split(LEVEL_SAVE_SPLIT, 1)
            if len(sections) != 2:
                raise ValueError("Save file is incomplete")
            loaded_chunks = pickle.loads(sections[0])
            attrs = pickle.loads(sections[1])
            if not isinstance(loaded_chunks, dict) or not isinstance(attrs, dict):
                raise ValueError("Save file has an invalid format")

            chunks = {}
            total_chunks = max(1, len(loaded_chunks))
            for chunk_index, (position, blocks) in enumerate(loaded_chunks.items()):
                if progress_callback is not None and chunk_index % 4 == 0:
                    progress_callback(
                        0.20 + 0.68 * chunk_index / total_chunks,
                        "Loading saved chunks...",
                    )
                if not isinstance(position, tuple) or len(position) != 3 or not isinstance(blocks, dict):
                    raise ValueError("Save file contains invalid chunk data")
                chunk = Chunk(position, self.get_block, self.blocks)
                chunk.blocks = blocks
                chunks[position] = chunk
            self.level = chunks
            if progress_callback is not None:
                progress_callback(0.90, "Restoring player data...")

            player_pos = attrs.get("player_pos")
            if isinstance(player_pos, (tuple, list)) and len(player_pos) == 3:
                core.globals.PLAYER_POS = list(player_pos)
            player_rotate = attrs.get("player_rotate")
            if isinstance(player_rotate, (tuple, list)) and len(player_rotate) == 2:
                core.globals.PLAYER_YAW, core.globals.PLAYER_PITCH = player_rotate
            core.globals.PLAYER_HEALTH = max(0, min(20, int(attrs.get("player_health", 20))))
            core.globals.PLAYER_HUNGER = max(0, min(20, int(attrs.get("player_hunger", 20))))
            core.globals.FOOD_ITEMS = max(0, int(attrs.get("food_items", 0)))
            # Older saves stored finished structures as non-interactive model
            # objects. Convert those records into ordinary blocks on load.
            structures = attrs.get("structures", [])
            if isinstance(structures, list):
                from core.prefabs import PREFAB_NAMES, build_prefab_at
                for structure in structures:
                    if not isinstance(structure, dict):
                        continue
                    name = structure.get("name")
                    position = structure.get("position")
                    if name not in PREFAB_NAMES or not isinstance(position, (tuple, list)) or len(position) != 3:
                        continue
                    try:
                        build_prefab_at(
                            self, name, round(float(position[0])), round(float(position[2])),
                            structure.get("yaw", 0), record_undo=False,
                            forced_y=round(float(position[1])),
                        )
                    except (TypeError, ValueError):
                        continue
            return True
        except Exception as e:
            self.last_load_error = str(e)
            print(f"Error while load level: {e}")
            return False
    def random_tick(self):
        player_chunk = self.world_to_chunk(core.globals.PLAYER_POS[0], core.globals.PLAYER_POS[1], core.globals.PLAYER_POS[2])
        for _ in range(RANDOM_TICK_SPEED):
            for dx in range(-SUMULATION_DISTANCE, SUMULATION_DISTANCE + 1):
                for dz in range(-SUMULATION_DISTANCE, SUMULATION_DISTANCE + 1):
                    for dy in range(-SUMULATION_DISTANCE, SUMULATION_DISTANCE + 1):

                        cx = player_chunk[0] + dx
                        cy = player_chunk[1] + dy
                        cz = player_chunk[2] + dz

                        chunk = self.get_chunk(cx, cy, cz)
                        if chunk is None:
                            continue
                        bx, by, bz = (
                            random.randint(0, (CHUNK_SIZE - 1)),
                            random.randint(0, (CHUNK_HEIGHT - 1)),
                            random.randint(0, (CHUNK_SIZE - 1))
                        )
                        block = chunk.get_block(bx, by, bz)
                        if block is None:
                            continue
                        
                        gblocks = core.globals.blocks.blocks
                        block = gblocks[block]
                        
                        # block.tick(self)
