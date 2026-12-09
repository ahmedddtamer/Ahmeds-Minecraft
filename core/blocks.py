from core.settings import *
import os
import json
import pygame
from types import SimpleNamespace

class Blocks:
    @staticmethod
    def set_sound_volume(sound):
        sound.set_volume(SOUND_EFFECTS_VOLUME)
        return sound

    def __init__(self):
        self.dir = BLOCK_DIR
        self.assets_dir = ASSETS_DIR
        self.blocks = {}
        self.inv = self.readInventory()
        self.default_sound_break = self.set_sound_volume(pygame.mixer.Sound(os.path.join(SOUNDS_DIR,"stone", "stone_break.ogg")))
        self.default_sound_place = self.set_sound_volume(pygame.mixer.Sound(os.path.join(SOUNDS_DIR,"stone", "stone_place.ogg")))
        self.default_sound_walk = self.set_sound_volume(pygame.mixer.Sound(os.path.join(SOUNDS_DIR,"stone", "stone_walk.ogg")))

        # Error Handler
        if not os.path.isdir(self.dir): raise FileNotFoundError(f"Folder `{self.dir}` Not Found")
        
        files = []
        for file in os.listdir(self.dir):
            filePath = os.path.join(self.dir, file)
            if os.path.isfile(filePath) and file.endswith(".json"):
                files.append(filePath)
        
        for file in files:
            try:
                content = open(file, 'r').read()
                content = json.loads(content)
                block = self.readBlock(content)
                
                self.blocks[block.id] = block
            except Exception as e: print(f"error in `{filePath}`: {e}")
    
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

    def readBlock(self, content):
        bid = 0
        bname = 'unknown'
        btexture_top = (0, 0)
        btexture_bottom = (0, 0)
        btexture_east = (0, 0)
        btexture_west = (0, 0)
        btexture_north = (0, 0)
        btexture_south = (0, 0)
        brotatable = False
        btransparent = False
        bunbreakable = False
        bsound_break = self.default_sound_break
        bsound_place = self.default_sound_place
        bsound_walk = self.default_sound_walk

        if content.get('id'): bid = content['id']
        if content.get('name'): bname = content['name']
        if content.get('rotatable'): brotatable = content['rotatable']
        if content.get('transparent'): btransparent = content['transparent']
        if content.get('unbreakable'): bunbreakable = content['unbreakable']

        if content.get('texture'):
            textures = content['texture']
            if textures.get('all'):
                btexture_top = (textures['all']['x'], textures['all']['y'])
                btexture_bottom = (textures['all']['x'], textures['all']['y'])
                btexture_east = (textures['all']['x'], textures['all']['y'])
                btexture_west = (textures['all']['x'], textures['all']['y'])
                btexture_north = (textures['all']['x'], textures['all']['y'])
                btexture_south = (textures['all']['x'], textures['all']['y'])
            if textures.get('sides'):
                btexture_east = (textures['sides']['x'], textures['sides']['y'])
                btexture_west = (textures['sides']['x'], textures['sides']['y'])
                btexture_north = (textures['sides']['x'], textures['sides']['y'])
                btexture_south = (textures['sides']['x'], textures['sides']['y'])
            
            if textures.get('top'): btexture_top = (textures['top']['x'], textures['top']['y'])
            if textures.get('bottom'): btexture_bottom = (textures['bottom']['x'], textures['bottom']['y'])
            if textures.get('east'): btexture_east = (textures['east']['x'], textures['east']['y'])
            if textures.get('west'): btexture_west = (textures['west']['x'], textures['west']['y'])
            if textures.get('north'): btexture_north = (textures['north']['x'], textures['north']['y'])
            if textures.get('south'): btexture_south = (textures['south']['x'], textures['south']['y'])
        
        if content.get('sounds'):
            sounds = content['sounds']
            if sounds.get('break'): bsound_break = self.set_sound_volume(pygame.mixer.Sound(os.path.join(SOUNDS_DIR, sounds['break'])))
            if sounds.get('place'): bsound_place = self.set_sound_volume(pygame.mixer.Sound(os.path.join(SOUNDS_DIR, sounds['place'])))
            if sounds.get('walk'):  bsound_walk  = self.set_sound_volume(pygame.mixer.Sound(os.path.join(SOUNDS_DIR, sounds['walk'])))
        
        return SimpleNamespace(
            name=bname,
            id=bid,
            texture_top=btexture_top,
            texture_bottom=btexture_bottom,
            texture_east=btexture_east,
            texture_west=btexture_west,
            texture_north=btexture_north,
            texture_south=btexture_south,
            rotatable=brotatable,
            transparent=btransparent,
            unbreakable=bunbreakable,
            sound_break=bsound_break,
            sound_place=bsound_place,
            sound_walk=bsound_walk
        )

    def readInventory(self):
        file = os.path.join(self.assets_dir, "inv.json")
        try:
            f = json.loads(open(file, 'r').read())
            return f
        except Exception as e: print("Error: Can't read or find `inv.json` file")
        return {
            "1": 1,
            "2": 1,
            "3": 1,
            "4": 1,
            "5": 1,
            "6": 1,
            "7": 1,
            "8": 1,
            "9": 1
        }
