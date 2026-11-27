"""Central configuration for SPELLBOUND: Rise of the Arcane."""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSET_DIR = ROOT_DIR / "assets"
CARD_DIR = ROOT_DIR / "qr_cards"

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
TITLE = "SPELLBOUND: Rise of the Arcane"

FLOOR_Y = 586
PLAYER_START_X = 225
ENEMY_START_X = 1000

COLORS = {
    "ink": (8, 11, 25),
    "panel": (15, 20, 39),
    "panel_light": (29, 36, 62),
    "gold": (239, 197, 112),
    "gold_light": (255, 231, 171),
    "white": (245, 243, 255),
    "muted": (177, 185, 211),
    "red": (237, 83, 103),
    "blue": (77, 179, 255),
    "purple": (177, 115, 255),
    "green": (98, 224, 163),
}

SPELLS = {
    "FIREBALL": {
        "name": "Fireball",
        "element": "Ember",
        "damage": 28,
        "mana": 14,
        "speed": 650,
        "radius": 17,
        "color": (255, 128, 48),
        "glow": (255, 75, 20),
        "description": "A blazing orb that detonates on impact.",
        "icon": "✦",
    },
    "ICE_BLAST": {
        "name": "Ice Blast",
        "element": "Frost",
        "damage": 20,
        "mana": 12,
        "speed": 570,
        "radius": 16,
        "color": (112, 221, 255),
        "glow": (42, 164, 255),
        "description": "A shard of frost that slows its target.",
        "icon": "❄",
    },
    "LIGHTNING": {
        "name": "Lightning Strike",
        "element": "Storm",
        "damage": 24,
        "mana": 17,
        "speed": 920,
        "radius": 11,
        "color": (208, 153, 255),
        "glow": (143, 79, 255),
        "description": "A fast arcane bolt with a crackling impact.",
        "icon": "ϟ",
    },
    "HEALING": {
        "name": "Healing Aura",
        "element": "Life",
        "damage": 0,
        "mana": 22,
        "speed": 0,
        "radius": 0,
        "color": (113, 239, 174),
        "glow": (42, 208, 132),
        "description": "Restore health with a bloom of life energy.",
        "icon": "✚",
    },
}

STAGES = [
    {
        "name": "The Forgotten Forest",
        "subtitle": "Where old magic sleeps beneath the roots",
        "background": "forgotten_forest.jpg",
        "enemy_name": "Moonfang Stalker",
        "boss_name": "Hellfang Alpha",
        "enemy_asset": "hellfang_alpha.png",
        "boss_asset": "hellfang_alpha.png",
        "palette": (255, 130, 70),
        "boss_health": 280,
        "regular_health": 90,
    },
    {
        "name": "The Crystal Temple",
        "subtitle": "A sanctuary fractured by living crystal",
        "background": "crystal_temple.jpg",
        "enemy_name": "Prism Wraith",
        "boss_name": "Crystal Warden",
        "enemy_asset": "crystal_warden.png",
        "boss_asset": "crystal_warden.png",
        "palette": (90, 208, 255),
        "boss_health": 350,
        "regular_health": 115,
    },
    {
        "name": "The Void Citadel",
        "subtitle": "Beyond the gate, the stars go silent",
        "background": "void_citadel.jpg",
        "enemy_name": "Abyssal Hound",
        "boss_name": "The Void Guardian",
        "enemy_asset": "hellfang_alpha.png",
        "boss_asset": "void_guardian.png",
        "palette": (190, 113, 255),
        "boss_health": 480,
        "regular_health": 140,
    },
]

# Physical card contents. Scanning a valid card unlocks its spell permanently
# for the current run; Fireball is available from the beginning.
QR_PAYLOADS = {
    "SPELLBOUND:FIREBALL": "FIREBALL",
    "SPELLBOUND:ICE_BLAST": "ICE_BLAST",
    "SPELLBOUND:LIGHTNING": "LIGHTNING",
    "SPELLBOUND:HEALING": "HEALING",
}
