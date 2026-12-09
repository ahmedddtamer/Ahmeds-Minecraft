import json
import math
import os
import struct

import numpy as np
import pygame
from OpenGL.GL import *


class GLTFModel:
    """Small textured glTF loader for static triangle meshes."""

    _COMPONENTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    _FORMATS = {5121: ("B", 1), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}

    def __init__(self, gltf_path):
        self.directory = os.path.dirname(gltf_path)
        with open(gltf_path, "r", encoding="utf-8") as file:
            self.document = json.load(file)
        self.buffers = [
            open(os.path.join(self.directory, buffer["uri"]), "rb").read()
            for buffer in self.document.get("buffers", [])
        ]
        self.textures = self._load_textures()
        self.primitives = []
        self._load_scene()
        all_vertices = np.concatenate([primitive["positions"] for primitive in self.primitives])
        self.world_minimum = all_vertices.min(axis=0)
        self.world_maximum = all_vertices.max(axis=0)
        self.world_center = (self.world_minimum + self.world_maximum) / 2.0
        self.world_span = max(float((self.world_maximum - self.world_minimum).max()), 1e-6)
        self.world_display_list = self._compile_world_display_list()
        # This model's blade-to-hilt axis runs along +X/-Z in its exported scene.
        long_axis = np.asarray((1.0, 0.0, -1.0)) / np.sqrt(2.0)
        screen_right = np.asarray((1.0, 0.0, 1.0)) / np.sqrt(2.0)
        screen_depth = np.asarray((0.0, 1.0, 0.0))
        longitudinal = all_vertices @ long_axis
        horizontal = all_vertices @ screen_right
        depth = all_vertices @ screen_depth
        self.minimum_longitudinal = longitudinal.min()
        self.maximum_longitudinal = longitudinal.max()
        self.center_horizontal = (horizontal.min() + horizontal.max()) / 2.0
        self.center_depth = (depth.min() + depth.max()) / 2.0
        self.held_positions = []
        for primitive in self.primitives:
            vertices = primitive["positions"]
            self.held_positions.append(np.column_stack((
                vertices @ screen_right - self.center_horizontal,
                vertices @ long_axis - self.maximum_longitudinal,
                vertices @ screen_depth - self.center_depth,
            )))

    def _accessor(self, accessor_index):
        accessor = self.document["accessors"][accessor_index]
        view = self.document["bufferViews"][accessor["bufferView"]]
        component_format, component_size = self._FORMATS[accessor["componentType"]]
        component_count = self._COMPONENTS[accessor["type"]]
        item_size = component_size * component_count
        stride = view.get("byteStride", item_size)
        offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        data = self.buffers[view.get("buffer", 0)]

        if stride == item_size:
            values = np.frombuffer(
                data,
                dtype=np.dtype("<" + component_format),
                count=accessor["count"] * component_count,
                offset=offset,
            ).copy()
            return values.reshape((accessor["count"], component_count))

        rows = []
        for index in range(accessor["count"]):
            row_offset = offset + index * stride
            row = struct.unpack_from("<" + component_format * component_count, data, row_offset)
            rows.append(row)
        return np.asarray(rows)

    def _load_textures(self):
        handles = []
        for texture in self.document.get("textures", []):
            image = self.document["images"][texture["source"]]
            surface = pygame.image.load(os.path.join(self.directory, image["uri"])).convert_alpha()
            pixels = pygame.image.tostring(surface, "RGBA", True)
            handle = glGenTextures(1)
            glBindTexture(GL_TEXTURE_2D, handle)
            glTexImage2D(
                GL_TEXTURE_2D, 0, GL_RGBA, surface.get_width(), surface.get_height(),
                0, GL_RGBA, GL_UNSIGNED_BYTE, pixels,
            )
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
            handles.append(handle)
        return handles

    @staticmethod
    def _node_matrix(node):
        if "matrix" in node:
            return np.asarray(node["matrix"], dtype=np.float64).reshape((4, 4), order="F")

        translation = np.identity(4)
        translation[:3, 3] = node.get("translation", (0, 0, 0))
        scale = np.diag((*node.get("scale", (1, 1, 1)), 1.0))
        rotation = np.identity(4)
        x, y, z, w = node.get("rotation", (0, 0, 0, 1))
        rotation[:3, :3] = (
            (1 - 2 * (y*y + z*z), 2 * (x*y - z*w), 2 * (x*z + y*w)),
            (2 * (x*y + z*w), 1 - 2 * (x*x + z*z), 2 * (y*z - x*w)),
            (2 * (x*z - y*w), 2 * (y*z + x*w), 1 - 2 * (x*x + y*y)),
        )
        return translation @ rotation @ scale

    def _load_scene(self):
        scene_index = self.document.get("scene", 0)
        scene = self.document["scenes"][scene_index]

        def visit(node_index, parent_matrix):
            node = self.document["nodes"][node_index]
            transform = parent_matrix @ self._node_matrix(node)
            if "mesh" in node:
                mesh = self.document["meshes"][node["mesh"]]
                for primitive in mesh["primitives"]:
                    attributes = primitive["attributes"]
                    positions = self._accessor(attributes["POSITION"]).astype(np.float64)
                    homogeneous = np.column_stack((positions, np.ones(len(positions))))
                    positions = (transform @ homogeneous.T).T[:, :3]
                    uvs = self._accessor(attributes["TEXCOORD_0"]).astype(np.float64)
                    indices = self._accessor(primitive["indices"]).reshape(-1).astype(np.int64)
                    material = self.document.get("materials", [])[primitive.get("material", 0)]
                    texture_index = material.get("pbrMetallicRoughness", {}).get(
                        "baseColorTexture", {}
                    ).get("index")
                    if texture_index is None:
                        texture_index = material.get("extensions", {}).get(
                            "KHR_materials_pbrSpecularGlossiness", {}
                        ).get("diffuseTexture", {}).get("index")
                    texture_handle = self.textures[texture_index] if texture_index is not None else None
                    self.primitives.append({
                        "positions": positions,
                        "uvs": uvs,
                        "indices": indices,
                        "texture": texture_handle,
                    })
            for child_index in node.get("children", []):
                visit(child_index, transform)

        identity = np.identity(4)
        for root_index in scene.get("nodes", []):
            visit(root_index, identity)

    def _compile_world_display_list(self):
        display_list = glGenLists(1)
        if not display_list:
            return None
        glNewList(display_list, GL_COMPILE)
        for primitive in self.primitives:
            texture = primitive["texture"]
            if texture is None:
                glDisable(GL_TEXTURE_2D)
            else:
                glEnable(GL_TEXTURE_2D)
                glBindTexture(GL_TEXTURE_2D, texture)
            glBegin(GL_TRIANGLES)
            for index in primitive["indices"]:
                position = primitive["positions"][index] - self.world_center
                u, v = primitive["uvs"][index]
                glTexCoord2f(u, 1.0 - v)
                glVertex3f(*position)
            glEnd()
        glEndList()
        return display_list

    def draw_first_person(self, swing=-1.0, bob=0.0, alpha=1.0, clip_rect=None):
        model_height = max(self.maximum_longitudinal - self.minimum_longitudinal, 1e-6)
        width_span = max(
            max(abs(position[:, 0].min()), abs(position[:, 0].max())) * 2
            for position in self.held_positions
        )
        scale = min(0.92 / model_height, 0.58 / max(width_span, 1e-6))

        glPushAttrib(GL_ENABLE_BIT | GL_TEXTURE_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        windup = slash = 0.0
        if swing >= 0.0:
            progress = max(0.0, min(1.0, swing))
            windup_progress = max(0.0, min(1.0, progress / 0.50))
            windup = math.sin(windup_progress * math.pi)
            slash_progress = max(0.0, min(1.0, (progress - 0.20) / 0.48))
            slash = math.sin(slash_progress * math.pi)

        attack_amount = max(windup, slash)
        walk_amount = 1.0 - attack_amount
        glTranslatef(0.90 + 0.025 * bob * walk_amount,
                     -0.18 + 0.035 * abs(bob) * walk_amount,
                     -1.05)
        # The bottom of the held knife is the low end of its longitudinal axis.
        # Keep that point fixed while the tip traces the attack arc.
        pivot_y = -model_height * scale
        glTranslatef(0, pivot_y, 0)
        glRotatef(24.0 - 38.0 * windup - 78.0 * slash + 5.0 * bob * walk_amount, 0, 0, 1)
        glRotatef(48.0 * slash, 0, 1, 0)
        glRotatef(-34.0 * slash + 12.0 * windup, 1, 0, 0)
        glTranslatef(0, -pivot_y, 0)

        glDisable(GL_DEPTH_TEST)
        glDisable(GL_CULL_FACE)
        if clip_rect is not None:
            x, y, width, height = clip_rect
            glEnable(GL_SCISSOR_TEST)
            viewport = glGetIntegerv(GL_VIEWPORT)
            glScissor(int(viewport[0] + x), int(viewport[1] + viewport[3] - y - height), int(width), int(height))
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glColor4f(max(0.0, min(1.0, alpha)), max(0.0, min(1.0, alpha)),
                  max(0.0, min(1.0, alpha)), max(0.0, min(1.0, alpha)))
        for primitive, positions in zip(self.primitives, self.held_positions):
            if primitive["texture"] is None:
                glDisable(GL_TEXTURE_2D)
            else:
                glEnable(GL_TEXTURE_2D)
                glBindTexture(GL_TEXTURE_2D, primitive["texture"])
            glBegin(GL_TRIANGLES)
            for index in primitive["indices"]:
                x, y, z = positions[index]
                u, v = primitive["uvs"][index]
                glTexCoord2f(u, 1.0 - v)
                glVertex3f(x * scale, y * scale, z * scale)
            glEnd()

        glPopMatrix()
        if clip_rect is not None:
            glDisable(GL_SCISSOR_TEST)
        glMatrixMode(GL_MODELVIEW)
        glPopAttrib()

    def draw_world(self, target_size=0.42, tint=(1, 1, 1), ground=False):
        glPushAttrib(GL_ENABLE_BIT | GL_TEXTURE_BIT | GL_COLOR_BUFFER_BIT)
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glColor4f(*tint, 1)
        if ground:
            glTranslatef(0, (self.world_center[1] - self.world_minimum[1]) * target_size / self.world_span, 0)
        glScalef(target_size / self.world_span, target_size / self.world_span, target_size / self.world_span)
        if self.world_display_list is not None:
            glCallList(self.world_display_list)
        else:
            for primitive in self.primitives:
                texture = primitive["texture"]
                if texture is None:
                    glDisable(GL_TEXTURE_2D)
                else:
                    glEnable(GL_TEXTURE_2D)
                    glBindTexture(GL_TEXTURE_2D, texture)
                glBegin(GL_TRIANGLES)
                for index in primitive["indices"]:
                    position = (primitive["positions"][index] - self.world_center)
                    u, v = primitive["uvs"][index]
                    glTexCoord2f(u, 1.0 - v)
                    glVertex3f(*position)
                glEnd()
        glPopAttrib()
