# Note: Some codes of this file edited by AI for optimiztion

from OpenGL.GL import *
import numpy as np
import ctypes
from core.settings import *
from core.blocks import *
from core.particle import *
import core.globals

class Chunk:
    FACE_LIGHT = {
        "top":    1.00,
        "bottom": 0.50,
        "north":  0.80,
        "south":  0.80,
        "east":   0.60,
        "west":   0.60,
    }
    FACE_DATA = {
        "top": (
            (0, 1, 0),
            [
                (0,1,1), (1,1,1), (1,1,0),
                (0,1,1), (1,1,0), (0,1,0),
            ],
            "texture_top"
        ),
        "bottom": (
            (0,-1,0),
            [
                (0,0,0), (1,0,0), (1,0,1),
                (0,0,0), (1,0,1), (0,0,1),
            ],
            "texture_bottom"
        ),
        "north": (
            (0,0,-1),
            [
                (0,0,0), (0,1,0), (1,1,0),
                (0,0,0), (1,1,0), (1,0,0),
            ],
            "texture_north"
        ),
        "south": (
            (0,0,1),
            [
                (1,0,1), (1,1,1), (0,1,1),
                (1,0,1), (0,1,1), (0,0,1),
            ],
            "texture_south"
        ),
        "west": (
            (-1,0,0),
            [
                (0,0,1), (0,1,1), (0,1,0),
                (0,0,1), (0,1,0), (0,0,0),
            ],
            "texture_west"
        ),
        "east": (
            (1,0,0),
            [
                (1,0,0), (1,1,0), (1,1,1),
                (1,0,0), (1,1,1), (1,0,1),
            ],
            "texture_east"
        )
    }

    UV = (
        (0,1),
        (0,0),
        (1,0),
        (0,1),
        (1,0),
        (1,1),
    )
    def __init__(self, position, level_block, blocks):
        global CHUNK_SIZE, TILE_SIZE, ATLAS_SIZE
        self.size = CHUNK_SIZE
        self.ATLAS_SIZE = ATLAS_SIZE
        self.TILE_SIZE = TILE_SIZE
        self.blocks = {}
        self.gblocks = blocks
        self.building = False
        self.queue = False
        self.vertices = []
        self.texture = core.globals.texture
        self.AO_TABLE = (0.45, 0.65, 0.85, 1.0)
    
        self.vbo = glGenBuffers(1)
        self.transparent_vbo = glGenBuffers(1)

        self.vertex_count = 0
        self.transparent_vertex_count = 0

        self.dirty = True
        self.dirty_since = None
        self.position = position
        self.level_block = level_block
    def __getstate__(self):
        state = self.__dict__.copy()
        state.pop("vbo", None)
        state.pop("gblocks", None)
        return state

    def __setstate__(self, state):
        self.__dict__.update(state)

        self.vbo = glGenBuffers(1)
        self.vertex_count = 0
        self.dirty = True
        self.dirty_since = None
    def get_block(self, x, y, z):
        if (x, y, z) in self.blocks:
            return self.blocks[(x, y, z)]
        else:
            return None
    def set_block(self, x, y, z, tile, play_sound=True):
        local_x = x % self.size
        local_y = y % self.size
        local_z = z % self.size
        block = self.gblocks[tile]
        if core.globals.RUNNING and play_sound: block.sound_place.play()
        self.blocks[(local_x, local_y, local_z)] = tile
        self.dirty = True
    def destroy_block(self, x, y, z):
        local_x = x % self.size
        local_y = y % self.size
        local_z = z % self.size

        try:
            block_id = self.blocks[(local_x, local_y, local_z)]
            block = self.gblocks[block_id]
            if not block.unbreakable:

                block.sound_break.play()

                # World position
                world_x = self.position[0] * self.size + local_x
                world_y = self.position[1] * self.size + local_y
                world_z = self.position[2] * self.size + local_z

                # Spawn particles
                

                tx, ty = block.texture_north
                transparent = block.transparent
                block = self.blocks.pop((local_x, local_y, local_z))

                for _ in range(PARTICLES_PER_BREAK):
                    if len(core.globals.particles) >= MAX_PARTICLES:
                        # Drop the oldest particle to make room instead of
                        # growing unbounded - keeps a hard ceiling on how
                        # many immediate-mode draw calls happen per frame
                        # even if the player breaks many blocks at once.
                        core.globals.particles.pop(0)
                    core.globals.particles.append(
                        Particle(
                            world_x + 0.5,
                            world_y + 0.5,
                            world_z + 0.5,
                            tx,
                            ty,
                            self.texture,
                            transparent
                        )
                    )

                self.dirty = True

        except KeyError:
            pass
    def get_uv(self, tile_x, tile_y):
        atlas_w = self.ATLAS_SIZE
        atlas_h = self.ATLAS_SIZE
        px = tile_x * self.TILE_SIZE
        py = tile_y * self.TILE_SIZE
        u0 = px / atlas_w
        u1 = (px + self.TILE_SIZE) / atlas_w
        v0 = 1.0 - (py / atlas_h)
        v1 = 1.0 - ((py + self.TILE_SIZE) / atlas_h)
        return u0, u1, v0, v1
    def add_face(self, verts, u0, u1, v0, v1):
        uv = [
            (u0, v1),
            (u1, v1),
            (u1, v0),

            (u0, v1),
            (u1, v0),
            (u0, v0),
        ]

        for (x, y, z), (u, v) in zip(verts, uv):
            self.vertices.extend([
                x,
                y,
                z,
                u,
                v
        ])
    def chunk_to_world(self, chunk_x, chunk_y, chunk_z, local_x, local_y, local_z):
        world_x = chunk_x * self.size + local_x
        world_y = chunk_y * self.size + local_y
        world_z = chunk_z * self.size + local_z

        return world_x, world_y, world_z
    
    def get_block_world(self, lx, y, lz, wx, wy, wz):
        if (
            0 <= lx < self.size and
            0 <= y < self.size and
            0 <= lz < self.size
        ):
            return self.get_block(lx, y, lz)

        return self.level_block(wx, wy, wz)
    def is_solid(self, lx, y, lz, wx, wy, wz):
        block = self.get_block_world(lx, y, lz, wx, wy, wz)

        if block is None:
            return False

        block = self.gblocks.get(block)

        return block is not None and not getattr(block, "transparent", False)
    def vertex_ao(self, side1, side2, corner):
        if side1 and side2:
            return self.AO_TABLE[0]

        value = 3 - (side1 + side2 + corner)
        return self.AO_TABLE[value]
    def build_mesh(self):
        opaque = []
        transparent = []

        chunk_x = self.position[0] * self.size
        chunk_y = self.position[1] * self.size
        chunk_z = self.position[2] * self.size

        level_block = self.level_block

        for (lx, y, lz), block_id in self.blocks.items():

            block = self.gblocks.get(block_id)
            if block is None:
                continue

            wx = chunk_x + lx
            wy = chunk_y + y
            wz = chunk_z + lz

            isTrans = True if getattr(block, "transparent", False) else False
            mesh = transparent if isTrans else opaque

            for face_name, ((dx, dy, dz), verts, tex_name) in self.FACE_DATA.items():

                if not (lx == 0 or lx == self.size-1 or
                        y == 0 or y == self.size-1 or
                        lz == 0 or lz == self.size-1):

                    nb = self.get_block(lx+dx, y+dy, lz+dz)

                else:

                    nb = level_block(wx+dx, wy+dy, wz+dz)

                # Hide face only if neighbour is opaque
                if nb is not None:
                    nblock = self.gblocks.get(nb)
                    if not isTrans:
                        if nblock and not getattr(nblock, "transparent", False):
                            continue
                    else:
                        if nblock and getattr(nblock, "transparent", True):
                            continue
                
                if face_name == "top":
                    ao0 = self.vertex_ao(
                        self.is_solid(lx-1, y+1, lz, wx-1, wy+1, wz),
                        self.is_solid(lx, y+1, lz-1, wx, wy+1, wz-1),
                        self.is_solid(lx-1, y+1, lz-1, wx-1, wy+1, wz-1),
                    )
                    ao1 = self.vertex_ao(
                        self.is_solid(lx+1, y+1, lz, wx+1, wy+1, wz),
                        self.is_solid(lx, y+1, lz-1, wx, wy+1, wz-1),
                        self.is_solid(lx+1, y+1, lz-1, wx+1, wy+1, wz-1),
                    )
                    ao2 = self.vertex_ao(
                        self.is_solid(lx+1, y+1, lz, wx+1, wy+1, wz),
                        self.is_solid(lx, y+1, lz+1, wx, wy+1, wz+1),
                        self.is_solid(lx+1, y+1, lz+1, wx+1, wy+1, wz+1),
                    )
                    ao3 = self.vertex_ao(
                        self.is_solid(lx-1, y+1, lz, wx-1, wy+1, wz),
                        self.is_solid(lx, y+1, lz+1, wx, wy+1, wz+1),
                        self.is_solid(lx-1, y+1, lz+1, wx-1, wy+1, wz+1),
                    )

                elif face_name == "bottom":
                    ao0 = self.vertex_ao(
                        self.is_solid(lx-1, y-1, lz, wx-1, wy-1, wz),
                        self.is_solid(lx, y-1, lz+1, wx, wy-1, wz+1),
                        self.is_solid(lx-1, y-1, lz+1, wx-1, wy-1, wz+1),
                    )
                    ao1 = self.vertex_ao(
                        self.is_solid(lx+1, y-1, lz, wx+1, wy-1, wz),
                        self.is_solid(lx, y-1, lz+1, wx, wy-1, wz+1),
                        self.is_solid(lx+1, y-1, lz+1, wx+1, wy-1, wz+1),
                    )
                    ao2 = self.vertex_ao(
                        self.is_solid(lx+1, y-1, lz, wx+1, wy-1, wz),
                        self.is_solid(lx, y-1, lz-1, wx, wy-1, wz-1),
                        self.is_solid(lx+1, y-1, lz-1, wx+1, wy-1, wz-1),
                    )
                    ao3 = self.vertex_ao(
                        self.is_solid(lx-1, y-1, lz, wx-1, wy-1, wz),
                        self.is_solid(lx, y-1, lz-1, wx, wy-1, wz-1),
                        self.is_solid(lx-1, y-1, lz-1, wx-1, wy-1, wz-1),
                    )

                elif face_name == "north":
                    ao0 = self.vertex_ao(
                        self.is_solid(lx-1, y, lz-1, wx-1, wy, wz-1),
                        self.is_solid(lx, y-1, lz-1, wx, wy-1, wz-1),
                        self.is_solid(lx-1, y-1, lz-1, wx-1, wy-1, wz-1),
                    )
                    ao1 = self.vertex_ao(
                        self.is_solid(lx-1, y, lz-1, wx-1, wy, wz-1),
                        self.is_solid(lx, y+1, lz-1, wx, wy+1, wz-1),
                        self.is_solid(lx-1, y+1, lz-1, wx-1, wy+1, wz-1),
                    )
                    ao2 = self.vertex_ao(
                        self.is_solid(lx+1, y, lz-1, wx+1, wy, wz-1),
                        self.is_solid(lx, y+1, lz-1, wx, wy+1, wz-1),
                        self.is_solid(lx+1, y+1, lz-1, wx+1, wy+1, wz-1),
                    )
                    ao3 = self.vertex_ao(
                        self.is_solid(lx+1, y, lz-1, wx+1, wy, wz-1),
                        self.is_solid(lx, y-1, lz-1, wx, wy-1, wz-1),
                        self.is_solid(lx+1, y-1, lz-1, wx+1, wy-1, wz-1),
                    )

                elif face_name == "south":
                    ao0 = self.vertex_ao(
                        self.is_solid(lx+1, y, lz+1, wx+1, wy, wz+1),
                        self.is_solid(lx, y-1, lz+1, wx, wy-1, wz+1),
                        self.is_solid(lx+1, y-1, lz+1, wx+1, wy-1, wz+1),
                    )
                    ao1 = self.vertex_ao(
                        self.is_solid(lx+1, y, lz+1, wx+1, wy, wz+1),
                        self.is_solid(lx, y+1, lz+1, wx, wy+1, wz+1),
                        self.is_solid(lx+1, y+1, lz+1, wx+1, wy+1, wz+1),
                    )
                    ao2 = self.vertex_ao(
                        self.is_solid(lx-1, y, lz+1, wx-1, wy, wz+1),
                        self.is_solid(lx, y+1, lz+1, wx, wy+1, wz+1),
                        self.is_solid(lx-1, y+1, lz+1, wx-1, wy+1, wz+1),
                    )
                    ao3 = self.vertex_ao(
                        self.is_solid(lx-1, y, lz+1, wx-1, wy, wz+1),
                        self.is_solid(lx, y-1, lz+1, wx, wy-1, wz+1),
                        self.is_solid(lx-1, y-1, lz+1, wx-1, wy-1, wz+1),
                    )

                elif face_name == "east":
                    ao0 = self.vertex_ao(
                        self.is_solid(lx+1, y, lz-1, wx+1, wy, wz-1),
                        self.is_solid(lx+1, y-1, lz, wx+1, wy-1, wz),
                        self.is_solid(lx+1, y-1, lz-1, wx+1, wy-1, wz-1),
                    )
                    ao1 = self.vertex_ao(
                        self.is_solid(lx+1, y, lz-1, wx+1, wy, wz-1),
                        self.is_solid(lx+1, y+1, lz, wx+1, wy+1, wz),
                        self.is_solid(lx+1, y+1, lz-1, wx+1, wy+1, wz-1),
                    )
                    ao2 = self.vertex_ao(
                        self.is_solid(lx+1, y, lz+1, wx+1, wy, wz+1),
                        self.is_solid(lx+1, y+1, lz, wx+1, wy+1, wz),
                        self.is_solid(lx+1, y+1, lz+1, wx+1, wy+1, wz+1),
                    )
                    ao3 = self.vertex_ao(
                        self.is_solid(lx+1, y, lz+1, wx+1, wy, wz+1),
                        self.is_solid(lx+1, y-1, lz, wx+1, wy-1, wz),
                        self.is_solid(lx+1, y-1, lz+1, wx+1, wy-1, wz+1),
                    )

                elif face_name == "west":
                    ao0 = self.vertex_ao(
                        self.is_solid(lx-1, y, lz+1, wx-1, wy, wz+1),
                        self.is_solid(lx-1, y-1, lz, wx-1, wy-1, wz),
                        self.is_solid(lx-1, y-1, lz+1, wx-1, wy-1, wz+1),
                    )
                    ao1 = self.vertex_ao(
                        self.is_solid(lx-1, y, lz+1, wx-1, wy, wz+1),
                        self.is_solid(lx-1, y+1, lz, wx-1, wy+1, wz),
                        self.is_solid(lx-1, y+1, lz+1, wx-1, wy+1, wz+1),
                    )
                    ao2 = self.vertex_ao(
                        self.is_solid(lx-1, y, lz-1, wx-1, wy, wz-1),
                        self.is_solid(lx-1, y+1, lz, wx-1, wy+1, wz),
                        self.is_solid(lx-1, y+1, lz-1, wx-1, wy+1, wz-1),
                    )
                    ao3 = self.vertex_ao(
                        self.is_solid(lx-1, y, lz-1, wx-1, wy, wz-1),
                        self.is_solid(lx-1, y-1, lz, wx-1, wy-1, wz),
                        self.is_solid(lx-1, y-1, lz-1, wx-1, wy-1, wz-1),
                    )

                ao = (
                    ao0,
                    ao1,
                    ao2,
                    ao0,
                    ao2,
                    ao3,
                )

                if face_name == "top" or face_name == "bottom": ao = (ao3, ao2, ao1, ao3, ao1, ao0)

                tx, ty = getattr(block, tex_name)

                u0, u1, v0, v1 = self.get_uv(tx, ty)

                for i, ((vx, vy, vz), (uu, vv)) in enumerate(zip(verts, self.UV)):
                    brightness = self.FACE_LIGHT[face_name] * ao[i]

                    mesh.extend((
                        wx + vx,
                        wy + vy,
                        wz + vz,
                        u0 if uu == 0 else u1,
                        v1 if vv == 1 else v0,
                        brightness,
                        brightness,
                        brightness
                    ))

        return opaque, transparent
    def upload_mesh(self, meshes):

        opaque, transparent = meshes

        data = np.array(opaque, np.float32)

        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(
            GL_ARRAY_BUFFER,
            data.nbytes,
            data,
            GL_STATIC_DRAW
        )

        self.vertex_count = len(data) // 5

        data = np.array(transparent, np.float32)

        glBindBuffer(GL_ARRAY_BUFFER, self.transparent_vbo)
        glBufferData(
            GL_ARRAY_BUFFER,
            data.nbytes,
            data,
            GL_STATIC_DRAW
        )

        self.transparent_vertex_count = len(data) // 5

        self.dirty = False
    # NOTE: glEnableClientState/glDisableClientState for VERTEX/TEXCOORD/COLOR
    # arrays are now toggled once per pass by Render.update() instead of once
    # per chunk per frame - avoids N redundant GL state calls per frame.
    def render(self):
        if self.vertex_count == 0:
            return

        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        stride = 8 * 4
        glVertexPointer(3, GL_FLOAT, stride, ctypes.c_void_p(0))
        glTexCoordPointer(2, GL_FLOAT, stride, ctypes.c_void_p(12))
        glColorPointer(3, GL_FLOAT, stride, ctypes.c_void_p(20))
        glDrawArrays(
            GL_TRIANGLES,
            0,
            self.vertex_count
        )
    def render_transparent(self):
        if self.transparent_vertex_count == 0:
            return

        glBindBuffer(GL_ARRAY_BUFFER, self.transparent_vbo)

        # Fixed: this vertex layout is identical to the opaque buffer
        # (x, y, z, u, v, r, g, b = 8 floats = 32 bytes), but this was
        # previously using stride=20 with no color pointer bound, which
        # silently read the vertex/uv data at the wrong byte offsets and
        # corrupted the geometry of every transparent block (glass, etc).
        stride = 8 * 4
        glVertexPointer(3, GL_FLOAT, stride, ctypes.c_void_p(0))
        glTexCoordPointer(2, GL_FLOAT, stride, ctypes.c_void_p(12))
        glColorPointer(3, GL_FLOAT, stride, ctypes.c_void_p(20))

        glDrawArrays(GL_TRIANGLES, 0, self.transparent_vertex_count)
