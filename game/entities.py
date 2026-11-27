"""Player, enemy, projectile, and sprite animation gameplay objects."""

import math
import pygame

from .config import FLOOR_Y, PLAYER_START_X, ENEMY_START_X
from .assets import SpriteAnimation


class Player:
    def __init__(self, assets):
        self.assets = assets
        self.x = float(PLAYER_START_X)
        self.y = float(FLOOR_Y)
        self.vy = 0.0
        self.speed = 330.0
        self.jump_speed = -690.0
        self.gravity = 1750.0
        self.on_ground = True

        self.max_health = 150
        self.health = self.max_health
        self.max_mana = 100
        self.mana = self.max_mana
        self.shield_time = 0.0
        self.shield_cooldown = 0.0
        self.cast_cooldown = 0.0
        self.charge = 0.0
        self.charging = False
        self.facing = 1
        self.state = "idle"
        self.animations = {}
        self.current_animation = None
        self.hurt_time = 0.0
        self.land_time = 0.0
        self.sprite_cache = {}

        for name, duration, loop in (
            ("idle", 0.28, True),
            ("move", 0.16, True),
            ("run", 0.10, True),
            ("cast", 0.10, False),
            ("hurt", 0.16, False),
            ("shield", 0.18, True),
            ("jump", 0.13, False),
            ("fall", 0.18, True),
            ("land", 0.10, False),
        ):
            frames = assets.wizard_animation_frames(name)
            self.animations[name] = SpriteAnimation(frames, duration, loop)
        self.set_state("idle")

    @property
    def center(self):
        return (self.x, self.y - 105)

    def set_state(self, new_state):
        if new_state not in self.animations:
            new_state = "idle"
        if self.state != new_state:
            self.state = new_state
            self.current_animation = self.animations[new_state]
            self.current_animation.reset()

    def move(self, direction, dt, running=False):
        if direction:
            current_speed = 500.0 if running else self.speed
            self.x += direction * current_speed * dt
            self.x = max(105, min(475, self.x))
            self.facing = 1 if direction > 0 else -1

    def jump(self):
        if self.on_ground:
            self.vy = self.jump_speed
            self.on_ground = False
            self.set_state("jump")

    def update(self, dt, direction, running=False):
        was_on_ground = self.on_ground
        self.move(direction, dt, running)
        self.vy += self.gravity * dt
        self.y += self.vy * dt
        if self.y >= FLOOR_Y:
            self.y = FLOOR_Y
            self.vy = 0
            self.on_ground = True
        else:
            self.on_ground = False

        if not was_on_ground and self.on_ground:
            self.land_time = 0.18
        self.land_time = max(0.0, self.land_time - dt)

        self.cast_cooldown = max(0.0, self.cast_cooldown - dt)
        self.shield_time = max(0.0, self.shield_time - dt)
        self.shield_cooldown = max(0.0, self.shield_cooldown - dt)
        self.hurt_time = max(0.0, self.hurt_time - dt)
        self.mana = min(self.max_mana, self.mana + 5.5 * dt)

        if self.charging:
            self.charge = min(1.0, self.charge + dt * 0.72)

        if self.hurt_time > 0:
            self.set_state("hurt")
        elif self.shield_time > 0:
            self.set_state("shield")
        elif self.cast_cooldown > 0.35:
            self.set_state("cast")
        elif not self.on_ground and self.vy < 0:
            self.set_state("jump")
        elif not self.on_ground:
            self.set_state("fall")
        elif self.land_time > 0:
            self.set_state("land")
        elif direction != 0 and running:
            self.set_state("run")
        elif direction != 0:
            self.set_state("move")
        else:
            self.set_state("idle")

        if self.current_animation:
            self.current_animation.update(dt)

    def take_damage(self, amount):
        if self.shield_time > 0:
            amount *= 0.35
        self.health = max(0, self.health - amount)
        self.hurt_time = 0.35
        return int(amount)

    def draw(self, surface):
        frame = self.current_animation.image if self.current_animation else None
        if frame is None:
            return
        draw_x = int(self.x)
        draw_y = int(self.y)
        target_height = 370 if self.state == "cast" else 350
        cache_key = (id(frame), target_height, self.facing)
        if cache_key not in self.sprite_cache:
            ratio = target_height / frame.get_height()
            size = (int(frame.get_width() * ratio), target_height)
            scaled = pygame.transform.smoothscale(frame, size)
            if self.facing < 0:
                scaled = pygame.transform.flip(scaled, True, False)
            self.sprite_cache[cache_key] = scaled
        sprite = self.sprite_cache[cache_key]
        if self.hurt_time > 0:
            sprite = sprite.copy()

        # A soft contact shadow anchors the illustrated character in the scene.
        shadow = pygame.Surface((170, 42), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (4, 8, 18, 115), shadow.get_rect())
        surface.blit(shadow, (draw_x - 85, draw_y - 18))

        if self.hurt_time > 0 and int(self.hurt_time * 30) % 2 == 0:
            sprite.set_alpha(155)
        surface.blit(sprite, sprite.get_rect(midbottom=(draw_x, draw_y)))

        if self.shield_time > 0:
            glow = pygame.Surface((240, 300), pygame.SRCALPHA)
            pygame.draw.ellipse(glow, (103, 205, 255, 35), (18, 8, 204, 280))
            pygame.draw.ellipse(glow, (143, 226, 255, 175), (18, 8, 204, 280), 3)
            surface.blit(glow, (draw_x - 120, draw_y - 305))


class Enemy:
    def __init__(self, image, name, health, boss=False, palette=(255, 130, 70)):
        self.image = image
        self.name = name
        self.max_health = health
        self.health = health
        self.boss = boss
        self.palette = palette
        self.x = float(ENEMY_START_X)
        self.y = float(FLOOR_Y)
        self.state = "idle"
        self.timer = 1.6
        self.attack_phase = "idle"
        self.attack_time = 0.0
        self.hit_flash = 0.0
        self.frozen_time = 0.0
        self.alive = True
        self.bob_time = 0.0
        self.lunge_offset = 0.0
        self.facing = -1
        self.render_image = None
        if self.image is not None:
            target_height = 385 if self.boss else 285
            ratio = target_height / self.image.get_height()
            size = (int(self.image.get_width() * ratio), target_height)
            self.render_image = pygame.transform.smoothscale(self.image, size)
            if self.palette != (255, 130, 70):
                tint = pygame.Surface(self.render_image.get_size(), pygame.SRCALPHA)
                tint.fill((*self.palette, 55))
                self.render_image.blit(tint, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

    @property
    def target_point(self):
        return (self.x - 45, self.y - (155 if self.boss else 115))

    def take_damage(self, amount, spell_id):
        self.health = max(0, self.health - amount)
        self.hit_flash = 0.20
        if spell_id == "ICE_BLAST":
            self.frozen_time = max(self.frozen_time, 1.35)
        if self.health <= 0:
            self.alive = False

    def update(self, dt):
        self.bob_time += dt
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self.frozen_time = max(0.0, self.frozen_time - dt)
        self.timer -= dt
        self.lunge_offset *= 0.88

        if self.frozen_time > 0:
            self.state = "frozen"
            return None

        if self.attack_phase == "idle" and self.timer <= 0:
            self.attack_phase = "windup"
            self.attack_time = 0.65 if self.boss else 0.85
            self.state = "windup"

        elif self.attack_phase == "windup":
            self.attack_time -= dt
            self.state = "windup"
            if self.attack_time <= 0:
                self.attack_phase = "attack"
                self.attack_time = 0.28
                self.state = "attack"
                self.lunge_offset = -48 if self.boss else -30
                return "attack"

        elif self.attack_phase == "attack":
            self.attack_time -= dt
            self.state = "attack"
            if self.attack_time <= 0:
                self.attack_phase = "idle"
                self.timer = 1.35 if self.boss else 2.1
                self.state = "idle"

        if self.hit_flash > 0:
            self.state = "hurt"
        return None

    def draw(self, surface):
        if self.render_image is None:
            return

        draw_x = int(self.x + self.lunge_offset)
        draw_y = int(self.y + math.sin(self.bob_time * 2.2) * (5 if self.state == "idle" else 2))
        sprite = self.render_image
        if self.hit_flash > 0 or self.state == "frozen":
            sprite = sprite.copy()

        if self.state == "hurt" and int(self.hit_flash * 45) % 2 == 0:
            sprite.set_alpha(155)
        if self.state == "frozen":
            ice = pygame.Surface(sprite.get_size(), pygame.SRCALPHA)
            ice.fill((90, 205, 255, 95))
            sprite.blit(ice, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

        shadow = pygame.Surface((220 if self.boss else 170, 38), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (4, 6, 15, 125), shadow.get_rect())
        surface.blit(shadow, (draw_x - shadow.get_width() // 2, draw_y - 12))
        surface.blit(sprite, sprite.get_rect(midbottom=(draw_x, draw_y)))

        if self.state == "windup":
            glow = pygame.Surface((220, 220), pygame.SRCALPHA)
            pygame.draw.circle(glow, (*self.palette, 35), (110, 110), 82)
            pygame.draw.circle(glow, (*self.palette, 160), (110, 110), 82, 3)
            surface.blit(glow, (draw_x - 110, draw_y - 275))



class Projectile:
    def __init__(self, position, target, spell_id, spell, damage):
        self.x, self.y = map(float, position)
        self.target_x, self.target_y = map(float, target)
        self.spell_id = spell_id
        self.spell = spell
        self.damage = damage
        self.alive = True
        self.age = 0.0
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        distance = max(1.0, math.hypot(dx, dy))
        self.vx = dx / distance * spell["speed"]
        self.vy = dy / distance * spell["speed"]
        self.angle = math.atan2(dy, dx)

    def update(self, dt):
        self.age += dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.x > 1340 or self.x < -60 or self.y < -70 or self.y > 790:
            self.alive = False

    def draw(self, surface):
        color = self.spell["color"]
        glow_color = self.spell["glow"]
        radius = self.spell["radius"]

        glow = pygame.Surface((radius * 9, radius * 9), pygame.SRCALPHA)
        center = glow.get_width() // 2
        for layer, alpha in ((3.5, 26), (2.4, 45), (1.5, 65)):
            pygame.draw.circle(glow, (*glow_color, alpha), (center, center), int(radius * layer))
        surface.blit(glow, (int(self.x - center), int(self.y - center)), special_flags=pygame.BLEND_ADD)

        if self.spell_id == "LIGHTNING":
            tail_x = int(self.x - math.cos(self.angle) * 70)
            tail_y = int(self.y - math.sin(self.angle) * 70)
            head = (int(self.x), int(self.y))
            tail = (tail_x, tail_y)
            pygame.draw.line(surface, (235, 221, 255), head, tail, 7)
            pygame.draw.line(surface, color, head, tail, 3)
        else:
            pygame.draw.circle(surface, color, (int(self.x), int(self.y)), radius)
            pygame.draw.circle(surface, (255, 248, 220), (int(self.x), int(self.y)), max(3, radius // 3))


class EnemyBolt:
    def __init__(self, start, target, color):
        self.x, self.y = map(float, start)
        self.target = target
        self.color = color
        self.speed = 320
        self.radius = 14
        self.alive = True
        dx = target[0] - self.x
        dy = target[1] - self.y
        distance = max(1, math.hypot(dx, dy))
        self.vx = dx / distance * self.speed
        self.vy = dy / distance * self.speed

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.x < -50 or self.y < -50 or self.y > 780:
            self.alive = False

    def draw(self, surface):
        glow = pygame.Surface((90, 90), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*self.color, 45), (45, 45), 35)
        surface.blit(glow, (int(self.x - 45), int(self.y - 45)), special_flags=pygame.BLEND_ADD)
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)
