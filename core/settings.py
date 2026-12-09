# Player Settings
FPS = 240
INVERT_MOUSE = False
PLAYER_REACH = 5
CLEAR_SCREEN = False
OUTLINED_BLOCK = True
CROSSHAIR_SIZE = 16
CROSSHAIR_WIDTH = 3
START_POSITION = [0, 70, 0]
START_YAW = 0.0
START_PITCH = 0.0
FOG = True
DAY_LENGTH_SECONDS = 360.0
VSYNC = True
CAN_FLY = True
BLINK = False
GUI_SCALE = 3
RANDOM_TICK_SPEED = 3
TPS = 20
FULL_SCREEN = False
STARTUP_DISPLAY = (900, 600)
PLAYER_MOVE_SPEED = 5
START_FOOD_ITEMS = 3
MOUSE_SENS = 0.15 * 4
GRAVITY = 26.0 
ICON_DIR = "assets/icon.png"

# Render Settings
RENDER_DISTANCE = 4
CHUNKS_PER_FRAME = 4
CHUNK_SIZE = 16
CHUNK_HEIGHT = CHUNK_SIZE
WORLD_HEIGHT = 64 * 2
SUMULATION_DISTANCE = 2
REBUILD_DEBOUNCE = 0.06  # seconds a chunk must stay dirty before remeshing

# Particle Settings
PARTICLES_PER_BREAK = 8   # was 32 - each particle costs ~20 GL calls/frame
MAX_PARTICLES = 400       # hard cap so mass-breaking blocks can't tank FPS


# Sounds Settings
SOUNDS_DIR = "assets/sounds/"
BACKGROUND_MUSIC = "assets/sounds/music.mp3"
VOLUMN = 1
SOUND_EFFECTS_VOLUME = 0.25

# Textures Settings
TEXTURE_SRC = "assets/terrain.png"
TILE_SIZE = 16
ATLAS_SIZE = 256
GUI_SRC = "assets/gui.png"
GUI_ATLAS_W = 256
GUI_ATLAS_H = 16

# Blocks Settings
BLOCK_DIR = "assets/blocks"
ASSETS_DIR = "assets/"

# Save Settings
SAVE_DIR = "saves"
LEVEL_SAVE_SPLIT = b'\123\123\123'

# World Settings
LEVEL_SIZE = 128
LEVEL_HEIGHT = 64
