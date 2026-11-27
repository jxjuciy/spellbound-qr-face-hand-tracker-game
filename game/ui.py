"""Polished fantasy RPG interface components."""

import math
import pygame

from .config import COLORS, SCREEN_WIDTH, SCREEN_HEIGHT, SPELLS


def draw_panel(surface, rect, fill=(13, 18, 36, 220), border=None, radius=14):
    panel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(panel, fill, panel.get_rect(), border_radius=radius)
    pygame.draw.rect(
        panel, border or COLORS["gold"], panel.get_rect(),
        width=2, border_radius=radius
    )
    # Small corner accents create a framed fantasy panel without excessive clutter.
    accent = COLORS["gold_light"]
    for x in (10, rect.width - 10):
        for y in (10, rect.height - 10):
            pygame.draw.circle(panel, accent, (x, y), 3)
    surface.blit(panel, rect.topleft)


def draw_text(surface, text, font, color, position, center=False, shadow=True):
    image = font.render(text, True, color)
    rect = image.get_rect()
    if center:
        rect.center = position
    else:
        rect.topleft = position
    if shadow:
        shadow_image = font.render(text, True, (5, 7, 15))
        surface.blit(shadow_image, rect.move(2, 2))
    surface.blit(image, rect)
    return rect


def draw_bar(surface, x, y, width, height, value, maximum, color, label, font):
    draw_text(surface, label, font, COLORS["muted"], (x, y - 23))
    pygame.draw.rect(surface, (9, 12, 27), (x, y, width, height), border_radius=height // 2)
    ratio = max(0.0, min(1.0, value / max(1, maximum)))
    fill_width = max(0, int(width * ratio))
    if fill_width:
        pygame.draw.rect(surface, color, (x, y, fill_width, height), border_radius=height // 2)
        pygame.draw.line(surface, (255, 255, 255), (x + 5, y + 2), (x + max(5, fill_width - 5), y + 2), 1)
    pygame.draw.rect(surface, COLORS["gold"], (x, y, width, height), 1, border_radius=height // 2)


def draw_hud(surface, fonts, player, enemy, spell_id, stage_name, stage_number,
             face_status, hand_status, camera_status, score, unlocked_spells,
             charge, qr_mode):
    draw_panel(surface, pygame.Rect(18, 16, 335, 112))
    draw_text(surface, "ARCANE WIZARD", fonts["small_bold"], COLORS["gold_light"], (36, 25))
    draw_bar(surface, 36, 62, 280, 15, player.health, player.max_health,
             COLORS["red"], "VITALITY", fonts["tiny"])
    draw_bar(surface, 36, 99, 280, 12, player.mana, player.max_mana,
             COLORS["blue"], "MANA", fonts["tiny"])

    draw_panel(surface, pygame.Rect(430, 15, 420, 45), fill=(11, 14, 29, 205))
    draw_text(surface, f"CHAPTER {stage_number}  ·  {stage_name.upper()}",
              fonts["small_bold"], COLORS["gold_light"], (640, 37), center=True)

    if enemy is not None:
        boss_rect = pygame.Rect(925, 16, 337, 90)
        draw_panel(surface, boss_rect)
        draw_text(surface, enemy.name.upper(), fonts["small_bold"], COLORS["white"], (944, 25))
        draw_bar(surface, 944, 70, 295, 17, enemy.health, enemy.max_health,
                 COLORS["red"], "FOE VITALITY", fonts["tiny"])

    # Bottom-left spell plate.
    spell = SPELLS[spell_id]
    draw_panel(surface, pygame.Rect(18, 615, 310, 84), fill=(12, 16, 32, 232))
    pygame.draw.circle(surface, spell["color"], (60, 656), 27, 3)
    draw_text(surface, spell["icon"], fonts["large"], spell["color"], (60, 654), center=True)
    draw_text(surface, "EQUIPPED SPELL", fonts["tiny"], COLORS["muted"], (100, 630))
    draw_text(surface, spell["name"].upper(), fonts["medium"], COLORS["white"], (100, 652))

    # Spell slots show actual unlock state.
    for index, key in enumerate(SPELLS):
        x = 890 + index * 92
        unlocked = key in unlocked_spells
        active = key == spell_id
        color = SPELLS[key]["color"] if unlocked else (75, 79, 99)
        slot = pygame.Rect(x, 625, 78, 70)
        draw_panel(surface, slot, fill=(12, 16, 32, 220), border=color, radius=10)
        draw_text(surface, SPELLS[key]["icon"], fonts["medium"], color, (x + 39, 651), center=True)
        draw_text(surface, str(index + 1), fonts["tiny"], COLORS["gold"], (x + 39, 685), center=True)
        if active:
            pygame.draw.rect(surface, COLORS["gold_light"], slot.inflate(4, 4), 2, border_radius=12)

    # Tracking and charge strip.
    draw_panel(surface, pygame.Rect(360, 615, 500, 84), fill=(12, 16, 32, 232))
    draw_text(surface, f"HAND  {hand_status}", fonts["tiny"], COLORS["blue"], (378, 625))
    draw_text(surface, f"FACE  {face_status}", fonts["tiny"], COLORS["gold_light"], (570, 625))
    draw_text(surface, "MAGIC CHARGE", fonts["tiny"], COLORS["muted"], (378, 660))
    pygame.draw.rect(surface, (35, 39, 59), (495, 664, 340, 15), border_radius=8)
    pygame.draw.rect(surface, COLORS["purple"], (495, 664, int(340 * charge), 15), border_radius=8)
    pygame.draw.rect(surface, COLORS["gold"], (495, 664, 340, 15), 1, border_radius=8)

    # Compact status indicator.
    camera_color = COLORS["green"] if camera_status else COLORS["red"]
    status_text = "CAMERA READY" if camera_status else "KEYBOARD MODE"
    draw_text(surface, status_text, fonts["tiny"], camera_color, (1030, 595))
    if qr_mode:
        draw_text(surface, "QR SCAN ACTIVE  ·  SHOW A SPELL CARD", fonts["tiny"],
                  COLORS["gold_light"], (640, 92), center=True)


def draw_magic_hand(surface, position, gesture, spell_color, time_value, charge, hand_image=None):
    """Render the illustrated spectral hand with a gesture-responsive energy aura."""
    if position is None:
        return
    x, y = map(int, position)
    pulse = 1.0 + math.sin(time_value * 5.0) * 0.08
    radius = int((54 + charge * 22) * pulse)

    glow = pygame.Surface((190, 190), pygame.SRCALPHA)
    center = (95, 95)
    pygame.draw.circle(glow, (*spell_color, 22), center, radius + 25)
    pygame.draw.circle(glow, (*spell_color, 48), center, radius + 8, 8)
    pygame.draw.circle(glow, (*spell_color, 170), center, radius, 2)
    surface.blit(glow, (x - 95, y - 95), special_flags=pygame.BLEND_ADD)

    # Use the illustrated spectral-hand artwork for open-palm and pinch poses.
    if hand_image is not None and gesture != "FIST":
        target_height = 220 + int(charge * 24)
        ratio = target_height / hand_image.get_height()
        target_size = (int(hand_image.get_width() * ratio), target_height)
        sprite = pygame.transform.smoothscale(hand_image, target_size)
        if gesture == "PINCH":
            sprite = pygame.transform.rotate(sprite, -7)
        sprite.set_alpha(205)
        surface.blit(sprite, sprite.get_rect(center=(x, y)))

    # Charging pose: a compact clenched spectral fist with a bright core.
    hand = pygame.Surface((150, 170), pygame.SRCALPHA)
    palm = pygame.Rect(52, 73, 48, 56)
    pygame.draw.ellipse(hand, (*spell_color, 58), palm.inflate(24, 22))
    pygame.draw.ellipse(hand, (*spell_color, 235), palm, 3)

    if gesture == "FIST":
        pygame.draw.rect(hand, (*spell_color, 225), (55, 77, 48, 42), border_radius=13)
        for offset in (0, 11, 22, 33):
            pygame.draw.line(hand, (245, 250, 255, 220),
                             (59 + offset, 87), (59 + offset, 106), 3)
    elif hand_image is None:
        finger_data = ((56, 35), (67, 53), (80, 50), (93, 39))
        for fx, length in finger_data:
            pygame.draw.line(hand, (*spell_color, 235), (fx, 86), (fx, 86 - length), 7)
            pygame.draw.circle(hand, (245, 250, 255, 235), (fx, 86 - length), 5)
        pygame.draw.line(hand, (*spell_color, 235), (54, 99), (38, 82), 7)
        pygame.draw.circle(hand, (245, 250, 255, 235), (38, 82), 5)

    pygame.draw.circle(hand, (255, 255, 255, 230), (76, 100), 5)
    if gesture == "FIST" or hand_image is None:
        surface.blit(hand, (x - 75, y - 85), special_flags=pygame.BLEND_ADD)


def draw_button(surface, rect, text, font, mouse_position, active=False):
    hovered = rect.collidepoint(mouse_position)
    fill = (43, 40, 75, 245) if hovered or active else (17, 22, 42, 235)
    border = COLORS["gold_light"] if hovered or active else COLORS["gold"]
    draw_panel(surface, rect, fill=fill, border=border, radius=10)
    draw_text(surface, text, font, COLORS["white"], rect.center, center=True)
    return hovered
