from OpenGL.GL import *
import random
import math
import core.globals

ATLAS_SIZE = 256
TILE_SIZE = 16

class Particle:
    def __init__(self, x, y, z, tile_x, tile_y, texture, transparent):
        self.x = x
        self.y = y
        self.z = z

        self.texture = texture
        self.transparent = transparent

        self.life = 1.0
        self.size = 0.10

        self.vx = random.uniform(-2.0, 2.0)
        self.vy = random.uniform(1.5, 3.0)
        self.vz = random.uniform(-2.0, 2.0)

        # Random 4x4 piece of the 16x16 texture
        sx = random.randint(0, 3)
        sy = random.randint(0, 3)

        px = tile_x * TILE_SIZE + sx * 4
        py = tile_y * TILE_SIZE + sy * 4

        self.u0 = px / ATLAS_SIZE
        self.u1 = (px + 4) / ATLAS_SIZE

        self.v0 = 1.0 - (py / ATLAS_SIZE)
        self.v1 = 1.0 - ((py + 4) / ATLAS_SIZE)

    def update(self, dt):
        self.life -= dt

        self.vy -= 16.8 * dt

        self.x += self.vx * dt
        self.y += self.vy * dt
        self.z += self.vz * dt

    def render(self):
        # Kept for backward compatibility / debugging a single particle;
        # normal rendering goes through render_particles() below which
        # batches every particle into one glBegin/glEnd block instead of
        # one push/rotate/begin/end per particle.
        render_particles([self])


def render_particles(particles):
    """Render every particle in one batched immediate-mode pass.

    Previously each Particle.render() call did its own glPushMatrix,
    two glRotatef calls, its own glBegin/glEnd, and several glEnable/
    glDisable toggles - roughly 20 individual GL calls per particle,
    every frame, for the ~1s each particle is alive. Breaking a lot of
    blocks quickly could have hundreds of particles alive at once,
    which meant thousands of extra GL calls per frame.

    This does the camera-facing billboard math once (not per vertex),
    binds texture/blend state once for the whole list, and issues a
    single glBegin(GL_QUADS)/glEnd for all particles.
    """
    if not particles:
        return

    yaw = math.radians(core.globals.PLAYER_YAW)
    pitch = math.radians(core.globals.PLAYER_PITCH)

    # Camera "right" and "up" vectors for a Y-axis+pitch billboard,
    # equivalent to what glRotatef(-yaw, 0,1,0); glRotatef(pitch, 1,0,0)
    # produced per-particle before, but computed once for the batch.
    cos_y, sin_y = math.cos(yaw), math.sin(yaw)
    cos_p, sin_p = math.cos(pitch), math.sin(pitch)

    right_x, right_y, right_z = cos_y, 0.0, -sin_y
    up_x = sin_y * sin_p
    up_y = cos_p
    up_z = cos_y * sin_p

    glEnable(GL_TEXTURE_2D)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glEnable(GL_ALPHA_TEST)
    glAlphaFunc(GL_GREATER, 0.1)
    glDisable(GL_CULL_FACE)

    glBindTexture(GL_TEXTURE_2D, particles[0].texture)

    glBegin(GL_QUADS)
    for p in particles:
        s = p.size
        rx, ry, rz = right_x * s, right_y * s, right_z * s
        ux, uy, uz = up_x * s, up_y * s, up_z * s

        glTexCoord2f(p.u0, p.v1)
        glVertex3f(p.x - rx - ux, p.y - ry - uy, p.z - rz - uz)

        glTexCoord2f(p.u1, p.v1)
        glVertex3f(p.x + rx - ux, p.y + ry - uy, p.z + rz - uz)

        glTexCoord2f(p.u1, p.v0)
        glVertex3f(p.x + rx + ux, p.y + ry + uy, p.z + rz + uz)

        glTexCoord2f(p.u0, p.v0)
        glVertex3f(p.x - rx + ux, p.y - ry + uy, p.z - rz + uz)
    glEnd()

    glEnable(GL_CULL_FACE)