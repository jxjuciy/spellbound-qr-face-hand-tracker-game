"""Main SPELLBOUND game application and state controller."""

import math
import random
import pygame

from .config import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE, COLORS, SPELLS, STAGES,
    ASSET_DIR, QR_PAYLOADS
)
from .assets import AssetBank
from .audio import SoundBank
from .tracking import CameraTracker
from .entities import Player, Enemy, Projectile, EnemyBolt
from .effects import ParticleSystem, DamageNumber
from .stages import StageDirector
from .ui import draw_panel, draw_text, draw_hud, draw_magic_hand, draw_button


class SpellboundGame:
    """Owns the game loop and connects tracking input to gameplay systems."""

    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.assets = AssetBank().load_all()
        self.sounds = SoundBank(ASSET_DIR)
        self.fonts = {
            "tiny": self.assets.font(13),
            "small": self.assets.font(17),
            "small_bold": self.assets.font(17, bold=True),
            "medium": self.assets.font(25, bold=True),
            "large": self.assets.font(42, bold=True, serif=True),
            "title": self.assets.font(68, bold=True, serif=True),
        }

        self.camera = CameraTracker()
        self.tracking = self.camera.state
        self.director = StageDirector()
        self.effects = ParticleSystem()
        self.damage_numbers = []
        self.projectiles = []
        self.enemy_bolts = []
        self.player = Player(self.assets)

        self.state = "MENU"
        self.running = True
        self.time = 0.0
        self.menu_buttons = {}
        self.pause_buttons = {}
        self.collection_card_rects = {}
        self.back_button = pygame.Rect(510, 625, 260, 48)
        self.score = 0
        self.unlocked_spells = {"FIREBALL"}
        self.equipped_spell = "FIREBALL"
        self.qr_mode = False
        self.qr_message = ""
        self.qr_message_time = 0.0
        self.previous_gesture = "NONE"
        self.previous_expression = "NEUTRAL"
        self.aim_position = (930, 420)
        self.hand_position = None
        self.screen_shake = 0.0
        self.screen_shake_amount = 0.0
        self.stage_transition_time = 0.0
        self.scene_fade = 0.0
        self.stage_clear_title = ""
        self.settings_fullscreen = False
        self.background_cache = {}
        self.environment_particles = []
        self._spawn_environment_particles()

        self.enemy = None
        self.spawn_encounter()

    @property
    def stage(self):
        return STAGES[self.director.stage_index]

    def _spawn_environment_particles(self):
        for _ in range(85):
            self.environment_particles.append({
                "x": random.uniform(0, SCREEN_WIDTH),
                "y": random.uniform(80, SCREEN_HEIGHT),
                "speed": random.uniform(7, 28),
                "size": random.choice((1, 1, 2, 3)),
                "phase": random.random() * math.tau,
            })

    def spawn_encounter(self):
        stage = self.stage
        boss = self.director.is_boss_encounter
        enemy_name = stage["boss_name"] if boss else stage["enemy_name"]
        health = stage["boss_health"] if boss else stage["regular_health"]
        asset_name = stage["boss_asset"] if boss else stage["enemy_asset"]
        asset_key = asset_name.removesuffix(".png")
        image = self.assets.enemies.get(asset_key)
        self.enemy = Enemy(
            image=image,
            name=enemy_name,
            health=health,
            boss=boss,
            palette=stage["palette"],
        )

    def start_new_game(self):
        self.director.start()
        self.player = Player(self.assets)
        self.score = 0
        self.unlocked_spells = {"FIREBALL"}
        self.equipped_spell = "FIREBALL"
        self.projectiles.clear()
        self.enemy_bolts.clear()
        self.damage_numbers.clear()
        self.effects = ParticleSystem()
        self.spawn_encounter()
        self.state = "PLAYING"
        self.stage_transition_time = 0
        self.scene_fade = 255.0

    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.035)
            self.time += dt
            self.handle_events()
            self.update(dt)
            self.draw()
            pygame.display.flip()

        self.camera.close()
        pygame.quit()

    def handle_events(self):
        mouse_position = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                elif event.key == pygame.K_ESCAPE:
                    if self.state == "PLAYING":
                        self.state = "PAUSE"
                    elif self.state == "PAUSE":
                        self.state = "PLAYING"
                    else:
                        self.state = "MENU"
                elif event.key == pygame.K_p and self.state == "PLAYING":
                    self.state = "PAUSE"
                elif event.key == pygame.K_q and self.state == "PLAYING":
                    self.qr_mode = not self.qr_mode
                    self.qr_message = "Show a printed spell card to the camera" if self.qr_mode else "QR scanning closed"
                    self.qr_message_time = 2.5
                elif event.key == pygame.K_e and self.state == "PLAYING":
                    self.player.charging = True
                    self.player.charge = 0.0
                elif event.key == pygame.K_w or event.key == pygame.K_UP:
                    if self.state == "PLAYING":
                        self.player.jump()
                elif event.key == pygame.K_RETURN:
                    if self.state in ("MENU", "VICTORY", "DEFEAT"):
                        self.start_new_game()
                    elif self.state == "HOW_TO_PLAY":
                        self.state = "MENU"
                    elif self.state == "COLLECTION":
                        self.state = "MENU"
                elif event.key == pygame.K_h and self.state == "MENU":
                    self.state = "HOW_TO_PLAY"
                elif event.key == pygame.K_c and self.state == "MENU":
                    self.state = "CALIBRATION"
                elif event.key == pygame.K_l and self.state == "MENU":
                    self.state = "COLLECTION"
                elif event.key == pygame.K_s and self.state == "MENU":
                    self.state = "SETTINGS"
                elif event.key == pygame.K_r and self.state in ("VICTORY", "DEFEAT"):
                    self.start_new_game()
                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                    index = event.key - pygame.K_1
                    spell_id = list(SPELLS.keys())[index]
                    self.equip_spell(spell_id)

            if event.type == pygame.KEYUP and event.key == pygame.K_e:
                if self.player.charging and self.state == "PLAYING":
                    self.player.charging = False
                    self.cast_spell(self.aim_position)

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                point = event.pos
                if self.state == "MENU":
                    if self.menu_buttons["start"].collidepoint(point):
                        self.start_new_game()
                    elif self.menu_buttons["how"].collidepoint(point):
                        self.state = "HOW_TO_PLAY"
                    elif self.menu_buttons["collection"].collidepoint(point):
                        self.state = "COLLECTION"
                    elif self.menu_buttons["calibration"].collidepoint(point):
                        self.state = "CALIBRATION"
                    elif self.menu_buttons["settings"].collidepoint(point):
                        self.state = "SETTINGS"
                    elif self.menu_buttons["exit"].collidepoint(point):
                        self.running = False
                elif self.state == "PLAYING":
                    self.aim_position = point
                    self.cast_spell(point)
                elif self.state == "PAUSE":
                    if self.pause_buttons["resume"].collidepoint(point):
                        self.state = "PLAYING"
                    elif self.pause_buttons["menu"].collidepoint(point):
                        self.state = "MENU"
                elif self.state in ("HOW_TO_PLAY", "CALIBRATION", "COLLECTION", "SETTINGS"):
                    if self.back_button.collidepoint(point):
                        self.state = "MENU"
                    elif self.state == "COLLECTION":
                        self._handle_collection_click(point)
                    elif self.state == "SETTINGS":
                        if self.settings_fullscreen_button.collidepoint(point):
                            self.toggle_fullscreen()
                        elif self.settings_camera_button.collidepoint(point):
                            self.camera.close()
                            self.camera = CameraTracker()

    def _handle_collection_click(self, point):
        for spell_id, rect in self.collection_card_rects.items():
            if rect.collidepoint(point) and spell_id in self.unlocked_spells:
                self.equip_spell(spell_id)

    def toggle_fullscreen(self):
        self.settings_fullscreen = not self.settings_fullscreen
        if self.settings_fullscreen:
            self.screen = pygame.display.set_mode(
                (SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN
            )
        else:
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))

    def equip_spell(self, spell_id):
        if spell_id not in SPELLS:
            return
        if spell_id not in self.unlocked_spells:
            self.qr_message = "That spell is locked. Scan its physical QR card."
            self.qr_message_time = 2.2
            return
        self.equipped_spell = spell_id
        self.qr_message = f"{SPELLS[spell_id]['name']} equipped"
        self.qr_message_time = 1.6

    def unlock_from_qr(self, value):
        spell_id = QR_PAYLOADS.get(value)
        if not spell_id:
            self.qr_message = "Unknown spell card"
            self.qr_message_time = 2.2
            return
        self.unlocked_spells.add(spell_id)
        self.equipped_spell = spell_id
        self.qr_message = f"{SPELLS[spell_id]['name']} unlocked and equipped!"
        self.qr_message_time = 2.5
        self.effects.burst((SCREEN_WIDTH // 2, 270), SPELLS[spell_id]["color"], 36, 220)

    def update(self, dt):
        qr_active = self.state == "PLAYING" and self.qr_mode
        self.tracking = self.camera.update(qr_scan_enabled=qr_active)

        if self.tracking.hand_x is not None:
            target = (
                int(250 + self.tracking.hand_x * 820),
                int(150 + self.tracking.hand_y * 420),
            )
            if self.hand_position is None:
                self.hand_position = target
            else:
                self.hand_position = (
                    int(self.hand_position[0] * 0.72 + target[0] * 0.28),
                    int(self.hand_position[1] * 0.72 + target[1] * 0.28),
                )
            self.aim_position = self.hand_position
        else:
            self.hand_position = None

        if self.tracking.qr_code:
            self.unlock_from_qr(self.tracking.qr_code)

        if self.state == "PLAYING":
            self._update_gameplay(dt)

        elif self.state == "STAGE_CLEAR":
            self.stage_transition_time -= dt
            if self.stage_transition_time <= 0:
                result = self.director.next_encounter()
                if result == "VICTORY":
                    self.state = "VICTORY"
                else:
                    self.spawn_encounter()
                    self.scene_fade = 235.0
                    self.state = "PLAYING"

        self.effects.update(dt)
        for number in self.damage_numbers:
            number.update(dt)
        self.damage_numbers = [number for number in self.damage_numbers if number.life > 0]

        for particle in self.environment_particles:
            particle["y"] -= particle["speed"] * dt
            particle["x"] += math.sin(self.time + particle["phase"]) * 8 * dt
            if particle["y"] < 65:
                particle["y"] = SCREEN_HEIGHT - random.randint(10, 140)
                particle["x"] = random.uniform(0, SCREEN_WIDTH)

        self.qr_message_time = max(0.0, self.qr_message_time - dt)
        self.screen_shake = max(0.0, self.screen_shake - dt)
        self.scene_fade = max(0.0, self.scene_fade - 420.0 * dt)

    def _update_gameplay(self, dt):
        keys = pygame.key.get_pressed()
        direction = int(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - int(keys[pygame.K_a] or keys[pygame.K_LEFT])
        running = bool(keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])
        self.player.update(dt, direction, running)

        gesture = self.tracking.gesture
        if gesture == "PINCH":
            self.aim_position = self.enemy.target_point
        if gesture == "FIST" and self.previous_gesture != "FIST":
            self.player.charging = True
            self.player.charge = 0.0
        elif gesture == "OPEN" and self.previous_gesture == "FIST":
            self.player.charging = False
            self.cast_spell(self.aim_position)
        self.previous_gesture = gesture

        expression = self.tracking.expression
        if (
            expression == "SURPRISED"
            and self.previous_expression != "SURPRISED"
            and self.player.shield_cooldown <= 0
        ):
            self.player.shield_time = 2.0
            self.player.shield_cooldown = 8.0
            self.effects.burst(self.player.center, (114, 207, 255), 25, 155)
            self.sounds.play("shield", 0.55)
        self.previous_expression = expression

        attack_event = self.enemy.update(dt)
        if attack_event == "attack":
            # Later stages use wider volleys so their boss encounters feel distinct.
            if self.director.stage_index == 0:
                target_offsets = (0,)
            elif self.director.stage_index == 1:
                target_offsets = (-75, 0, 75) if self.enemy.boss else (-35, 35)
            else:
                target_offsets = (-105, -35, 35, 105) if self.enemy.boss else (-45, 45)

            for offset in target_offsets:
                self.enemy_bolts.append(
                    EnemyBolt(
                        (self.enemy.x - 90, self.enemy.y - 145),
                        (self.player.x + 20, self.player.y - 100 + offset),
                        self.stage["palette"],
                    )
                )
            self.screen_shake = max(self.screen_shake, 0.18)
            self.screen_shake_amount = 5

        self._update_projectiles(dt)
        self._update_enemy_bolts(dt)

        if self.enemy.health <= 0:
            self._complete_encounter()

        if self.player.health <= 0:
            self.state = "DEFEAT"

    def cast_spell(self, target):
        if self.player.cast_cooldown > 0 or self.state != "PLAYING":
            return
        if self.equipped_spell not in self.unlocked_spells:
            return

        spell = SPELLS[self.equipped_spell]
        if self.player.mana < spell["mana"]:
            self.qr_message = "Not enough mana"
            self.qr_message_time = 1.5
            return

        self.player.mana -= spell["mana"]
        charge_multiplier = 1.0 + self.player.charge * 0.9
        happy_bonus = (
            1.25 if self.tracking.expression == "HAPPY"
            and self.tracking.expression_confidence >= 0.5 else 1.0
        )

        if self.equipped_spell == "HEALING":
            healing = int(32 * charge_multiplier)
            self.player.health = min(self.player.max_health, self.player.health + healing)
            self.effects.burst(self.player.center, spell["color"], 38, 170)
            self.sounds.play("healing")
            self.qr_message = f"Life magic restores {healing} vitality"
            self.qr_message_time = 2.0
        else:
            damage = spell["damage"] * charge_multiplier * happy_bonus
            origin = (self.player.x + 70, self.player.y - 175)
            self.projectiles.append(
                Projectile(origin, target, self.equipped_spell, spell, damage)
            )
            self.effects.burst(origin, spell["color"], 15, 115)
            self.sounds.play({
                "FIREBALL": "fireball",
                "ICE_BLAST": "ice_blast",
                "LIGHTNING": "lightning",
            }.get(self.equipped_spell, "ui"))
            self.qr_message = f"{spell['name']} unleashed"
            self.qr_message_time = 1.4

        self.player.cast_cooldown = 0.72
        self.player.charge = 0.0
        self.player.charging = False
        self.player.set_state("cast")

    def _update_projectiles(self, dt):
        for projectile in self.projectiles:
            projectile.update(dt)
            self.effects.trail(
                (projectile.x, projectile.y),
                projectile.spell["color"],
                2 if projectile.spell_id != "LIGHTNING" else 3,
            )
            hit = math.hypot(projectile.x - self.enemy.x, projectile.y - (self.enemy.y - 150)) < (
                105 if self.enemy.boss else 82
            )
            if hit and projectile.alive:
                self.enemy.take_damage(projectile.damage, projectile.spell_id)
                projectile.alive = False
                self.effects.burst(
                    (projectile.x, projectile.y),
                    projectile.spell["glow"],
                    42 if projectile.spell_id == "FIREBALL" else 28,
                    270,
                )
                self.sounds.play("impact", 0.8)
                self.damage_numbers.append(
                    DamageNumber((self.enemy.x - 25, self.enemy.y - 255), projectile.damage, projectile.spell["color"])
                )
                self.screen_shake = 0.24 if projectile.spell_id == "FIREBALL" else 0.13
                self.screen_shake_amount = 8 if projectile.spell_id == "FIREBALL" else 4

        self.projectiles = [projectile for projectile in self.projectiles if projectile.alive]

    def _update_enemy_bolts(self, dt):
        for bolt in self.enemy_bolts:
            bolt.update(dt)
            if bolt.alive and math.hypot(bolt.x - self.player.x, bolt.y - (self.player.y - 100)) < 55:
                bolt.alive = False
                damage = self.player.take_damage(18 if self.enemy.boss else 12)
                self.damage_numbers.append(
                    DamageNumber((self.player.x - 18, self.player.y - 270), damage, COLORS["red"])
                )
                self.effects.burst(self.player.center, (255, 105, 132), 22, 170)
                self.sounds.play("impact", 0.6)
        self.enemy_bolts = [bolt for bolt in self.enemy_bolts if bolt.alive]

    def _complete_encounter(self):
        if self.director.encounter_index == 0:
            self.stage_clear_title = f"{self.stage['boss_name']} approaches"
            self.qr_message = "A greater presence emerges..."
        else:
            self.stage_clear_title = f"{self.stage['name']} cleared"
            if self.director.stage_index == 2:
                self.stage_clear_title = "The Void Guardian falls"
        self.state = "STAGE_CLEAR"
        self.stage_transition_time = 2.8
        self.scene_fade = 110.0
        self.projectiles.clear()
        self.enemy_bolts.clear()
        self.player.health = min(self.player.max_health, self.player.health + 24)
        self.player.mana = min(self.player.max_mana, self.player.mana + 28)
        self.effects.burst((SCREEN_WIDTH // 2, 370), COLORS["gold"], 55, 260)

        if self.director.encounter_index == 1 and self.enemy.boss:
            # StageDirector advances to the next stage after the boss encounter.
            pass

    def _draw_background(self, surface, dt):
        stage = self.stage
        image = self.assets.backgrounds.get(stage["background"].replace(".jpg", ""))
        if image is None:
            surface.fill((13, 19, 38))
        else:
            cache_key = (stage["background"], SCREEN_WIDTH + 80, SCREEN_HEIGHT + 20)
            if cache_key not in self.background_cache:
                self.background_cache[cache_key] = pygame.transform.smoothscale(
                    image, (SCREEN_WIDTH + 80, SCREEN_HEIGHT + 20)
                )
            scaled = self.background_cache[cache_key]
            offset = int(math.sin(self.time * 0.13) * 24)
            surface.blit(scaled, (-40 + offset, -10))

        # Atmospheric color wash and vignette.
        wash = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        pygame.draw.rect(wash, (*stage["palette"], 20), wash.get_rect())
        pygame.draw.rect(wash, (3, 5, 16, 95), (0, 0, SCREEN_WIDTH, 120))
        pygame.draw.rect(wash, (3, 5, 16, 90), (0, 540, SCREEN_WIDTH, 180))
        surface.blit(wash, (0, 0))

        # Midground silhouettes move faster than the distant painted backdrop.
        # Each stage has its own architectural language.
        midground = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        drift = int(self.time * 18)
        for index in range(9):
            x = (index * 185 + drift) % (SCREEN_WIDTH + 220) - 110
            base_y = 590
            if self.director.stage_index == 0:
                trunk = (8, 20, 34, 205)
                pygame.draw.polygon(midground, trunk, [
                    (x - 16, base_y), (x - 8, 365), (x + 8, 350),
                    (x + 20, base_y)
                ])
                pygame.draw.polygon(midground, (10, 31, 43, 190), [
                    (x - 85, 420), (x - 25, 300), (x + 5, 405),
                    (x + 70, 285), (x + 105, 430)
                ])
            elif self.director.stage_index == 1:
                column = (13, 28, 52, 190)
                pygame.draw.polygon(midground, column, [
                    (x - 24, base_y), (x - 15, 305), (x + 15, 305),
                    (x + 27, base_y)
                ])
                pygame.draw.polygon(midground, (62, 163, 220, 75), [
                    (x - 8, 390), (x, 300), (x + 9, 390)
                ])
            else:
                spire = (19, 12, 44, 205)
                pygame.draw.polygon(midground, spire, [
                    (x - 34, base_y), (x - 8, 355), (x + 2, 250),
                    (x + 20, 380), (x + 45, base_y)
                ])
                pygame.draw.circle(midground, (157, 79, 255, 75), (x + 4, 385), 13)
        surface.blit(midground, (0, 0))

        # A moving colored light bloom adds a subtle dynamic focal point.
        light = pygame.Surface((260, 260), pygame.SRCALPHA)
        light_center = (130, 130)
        light_color = stage["palette"]
        for radius, alpha in ((112, 8), (82, 12), (48, 18)):
            pygame.draw.circle(light, (*light_color, alpha), light_center, radius)
        light_x = 760 + int(math.sin(self.time * 0.24) * 45)
        surface.blit(light, (light_x - 130, 85), special_flags=pygame.BLEND_ADD)

        # Foreground depth: dark root silhouettes and layered grass.
        for index in range(20):
            x = (index * 83 + int(self.time * 10)) % (SCREEN_WIDTH + 80) - 40
            height = 20 + (index * 17) % 45
            color = (8, 15, 25)
            pygame.draw.line(surface, color, (x, SCREEN_HEIGHT), (x - 9, SCREEN_HEIGHT - height), 4)
            pygame.draw.line(surface, color, (x, SCREEN_HEIGHT - 15), (x + 14, SCREEN_HEIGHT - height - 5), 3)

        for particle in self.environment_particles:
            alpha = 85 + int(60 * (0.5 + 0.5 * math.sin(self.time * 2 + particle["phase"])))
            size = particle["size"]
            dot = pygame.Surface((size * 5, size * 5), pygame.SRCALPHA)
            pygame.draw.circle(dot, (*stage["palette"], alpha), (size * 2, size * 2), size)
            surface.blit(dot, (int(particle["x"]), int(particle["y"])), special_flags=pygame.BLEND_ADD)

        # A gentle fog band drifts along the ground.
        fog = pygame.Surface((SCREEN_WIDTH, 115), pygame.SRCALPHA)
        for i in range(8):
            x = int((i * 190 + self.time * 22) % (SCREEN_WIDTH + 250) - 125)
            pygame.draw.ellipse(fog, (145, 185, 225, 12), (x, 45 + (i % 3) * 12, 260, 45))
        surface.blit(fog, (0, 490))

    def draw(self):
        self.screen.fill(COLORS["ink"])
        if self.state not in ("PLAYING", "PAUSE", "STAGE_CLEAR", "VICTORY", "DEFEAT"):
            self._draw_background(self.screen, 1 / FPS)

        if self.state == "MENU":
            self._draw_menu()
        elif self.state == "SETTINGS":
            self._draw_settings()
        elif self.state == "HOW_TO_PLAY":
            self._draw_how_to_play()
        elif self.state == "CALIBRATION":
            self._draw_calibration()
        elif self.state == "COLLECTION":
            self._draw_collection()
        elif self.state in ("PLAYING", "PAUSE", "STAGE_CLEAR", "VICTORY", "DEFEAT"):
            self._draw_battle()
            if self.state == "PAUSE":
                self._draw_pause()
            elif self.state == "STAGE_CLEAR":
                self._draw_stage_clear()
            elif self.state == "VICTORY":
                self._draw_end_screen(True)
            elif self.state == "DEFEAT":
                self._draw_end_screen(False)

    def _draw_menu(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((4, 7, 20, 110))
        self.screen.blit(overlay, (0, 0))
        draw_text(self.screen, "SPELLBOUND", self.fonts["title"], COLORS["gold_light"],
                  (SCREEN_WIDTH // 2, 185), center=True)
        draw_text(self.screen, "RISE OF THE ARCANE", self.fonts["medium"], COLORS["white"],
                  (SCREEN_WIDTH // 2, 242), center=True)
        draw_text(self.screen, "A WEBCAM-POWERED FANTASY ACTION RPG", self.fonts["small"],
                  COLORS["muted"], (SCREEN_WIDTH // 2, 287), center=True)

        self.menu_buttons = {
            "start": pygame.Rect(500, 340, 280, 48),
            "how": pygame.Rect(500, 398, 280, 42),
            "collection": pygame.Rect(500, 450, 280, 42),
            "calibration": pygame.Rect(500, 502, 280, 42),
            "settings": pygame.Rect(500, 554, 280, 42),
            "exit": pygame.Rect(500, 606, 280, 38),
        }
        mouse = pygame.mouse.get_pos()
        labels = {
            "start": "BEGIN ADVENTURE",
            "how": "HOW TO PLAY",
            "collection": "SPELL COLLECTION",
            "calibration": "CAMERA CALIBRATION",
            "settings": "SETTINGS",
            "exit": "EXIT",
        }
        for key, rect in self.menu_buttons.items():
            draw_button(self.screen, rect, labels[key], self.fonts["small_bold"], mouse)

        draw_text(self.screen, "A / D MOVE     W JUMP     E CHARGE / RELEASE     Q SCAN QR",
                  self.fonts["tiny"], COLORS["muted"], (SCREEN_WIDTH // 2, 675), center=True)

    def _draw_how_to_play(self):
        self._draw_title_panel("HOW TO PLAY")
        instructions = [
            ("MOVE", "A / D or arrow keys"),
            ("RUN", "Hold SHIFT while moving"),
            ("JUMP", "W or UP arrow"),
            ("AIM", "Move your tracked hand, or move the mouse"),
            ("CHARGE", "Hold a fist, or hold E on the keyboard"),
            ("CAST", "Open your palm after charging, or release E"),
            ("SCAN SPELL", "Press Q and show a printed QR spell card"),
            ("FACE ABILITIES", "Smile boosts damage; surprise triggers a shield"),
            ("PAUSE", "P or ESC"),
        ]
        for index, (title, detail) in enumerate(instructions):
            y = 205 + index * 48
            draw_text(self.screen, title, self.fonts["small_bold"], COLORS["gold"], (280, y))
            draw_text(self.screen, detail, self.fonts["small"], COLORS["white"], (500, y))
        self.back_button = pygame.Rect(510, 625, 260, 48)
        draw_button(self.screen, self.back_button, "BACK TO MENU", self.fonts["small_bold"], pygame.mouse.get_pos())

    def _draw_calibration(self):
        self._draw_title_panel("CAMERA CALIBRATION")
        camera_text = "CAMERA CONNECTED" if self.tracking.camera_ok else "CAMERA NOT AVAILABLE — KEYBOARD MODE ENABLED"
        color = COLORS["green"] if self.tracking.camera_ok else COLORS["red"]
        draw_text(self.screen, camera_text, self.fonts["medium"], color, (SCREEN_WIDTH // 2, 250), center=True)
        draw_text(self.screen, f"HAND: {self.tracking.gesture}", self.fonts["small_bold"],
                  COLORS["blue"], (340, 320))
        draw_text(self.screen, f"FACE: {self.tracking.expression}", self.fonts["small_bold"],
                  COLORS["gold"], (340, 365))
        preview = self.camera.preview_rgb()
        if preview is not None:
            preview_surface = pygame.surfarray.make_surface(preview.swapaxes(0, 1))
            preview_surface = pygame.transform.smoothscale(preview_surface, (360, 270))
            draw_panel(self.screen, pygame.Rect(690, 245, 380, 290))
            self.screen.blit(preview_surface, (700, 255))
        else:
            draw_panel(self.screen, pygame.Rect(690, 245, 380, 290))
            draw_text(self.screen, "LIVE CAMERA PREVIEW",
                      self.fonts["small_bold"], COLORS["muted"],
                      (880, 380), center=True)
        draw_text(self.screen, "Center your face and show your palm to calibrate.",
                  self.fonts["small"], COLORS["white"], (SCREEN_WIDTH // 2, 565), center=True)
        self.back_button = pygame.Rect(510, 625, 260, 48)
        draw_button(self.screen, self.back_button, "BACK TO MENU", self.fonts["small_bold"], pygame.mouse.get_pos())

    def _draw_collection(self):
        self._draw_title_panel("SPELL COLLECTION")
        self.collection_card_rects = {}
        for index, (spell_id, spell) in enumerate(SPELLS.items()):
            x = 180 + index * 235
            rect = pygame.Rect(x, 290, 190, 225)
            unlocked = spell_id in self.unlocked_spells
            border = spell["color"] if unlocked else (75, 80, 105)
            draw_panel(self.screen, rect, fill=(12, 17, 34, 238), border=border, radius=16)
            draw_text(self.screen, spell["icon"], self.fonts["large"], border,
                      (rect.centerx, rect.y + 62), center=True)
            draw_text(self.screen, spell["name"], self.fonts["small_bold"],
                      COLORS["white"] if unlocked else COLORS["muted"],
                      (rect.centerx, rect.y + 120), center=True)
            status = "UNLOCKED" if unlocked else "LOCKED · SCAN QR"
            draw_text(self.screen, status, self.fonts["tiny"],
                      COLORS["green"] if unlocked else COLORS["muted"],
                      (rect.centerx, rect.y + 160), center=True)
            self.collection_card_rects[spell_id] = rect
        draw_text(self.screen, "Scan physical spell cards during gameplay with Q to unlock new magic.",
                  self.fonts["small"], COLORS["muted"], (SCREEN_WIDTH // 2, 560), center=True)
        self.back_button = pygame.Rect(510, 625, 260, 48)
        draw_button(self.screen, self.back_button, "BACK TO MENU", self.fonts["small_bold"], pygame.mouse.get_pos())

    def _draw_settings(self):
        self._draw_title_panel("SETTINGS")
        draw_text(self.screen, "DISPLAY", self.fonts["small_bold"], COLORS["gold"],
                  (360, 270))
        self.settings_fullscreen_button = pygame.Rect(570, 255, 330, 48)
        draw_button(
            self.screen, self.settings_fullscreen_button,
            "FULLSCREEN: ON" if self.settings_fullscreen else "FULLSCREEN: OFF",
            self.fonts["small_bold"], pygame.mouse.get_pos()
        )
        draw_text(self.screen, "CAMERA", self.fonts["small_bold"], COLORS["gold"],
                  (360, 365))
        self.settings_camera_button = pygame.Rect(570, 350, 330, 48)
        draw_button(
            self.screen, self.settings_camera_button, "RECONNECT CAMERA",
            self.fonts["small_bold"], pygame.mouse.get_pos()
        )
        draw_text(self.screen, "Keyboard and mouse controls remain available if camera tracking is unavailable.",
                  self.fonts["small"], COLORS["muted"], (SCREEN_WIDTH // 2, 475), center=True)
        self.back_button = pygame.Rect(510, 625, 260, 48)
        draw_button(self.screen, self.back_button, "BACK TO MENU",
                    self.fonts["small_bold"], pygame.mouse.get_pos())

    def _draw_title_panel(self, title):
        panel = pygame.Rect(180, 105, 920, 525)
        draw_panel(self.screen, panel, fill=(8, 12, 27, 230))
        draw_text(self.screen, title, self.fonts["large"], COLORS["gold_light"],
                  (SCREEN_WIDTH // 2, 155), center=True)

    def _draw_battle(self):
        offset_x = 0
        offset_y = 0
        if self.screen_shake > 0:
            strength = self.screen_shake_amount * (self.screen_shake / 0.25)
            offset_x = random.randint(-int(strength), int(strength))
            offset_y = random.randint(-int(strength), int(strength))
        world = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        self._draw_background(world, 1 / FPS)

        self.player.draw(world)
        if self.enemy:
            self.enemy.draw(world)

        for projectile in self.projectiles:
            projectile.draw(world)
        for bolt in self.enemy_bolts:
            bolt.draw(world)
        self.effects.draw(world)

        for number in self.damage_numbers:
            number.draw(world, self.fonts["medium"])

        if self.player.charging:
            self._draw_charge_runes(world)
        if self.hand_position:
            spell_color = SPELLS[self.equipped_spell]["color"]
            draw_magic_hand(
                world, self.hand_position, self.tracking.gesture,
                spell_color, self.time, self.player.charge,
                self.assets.spectral_hand
            )

        self.screen.blit(world, (offset_x, offset_y))

        draw_hud(
            self.screen, self.fonts, self.player, self.enemy,
            self.equipped_spell, self.stage["name"], self.director.stage_index + 1,
            self.tracking.expression, self.tracking.gesture,
            self.tracking.camera_ok, self.score, self.unlocked_spells,
            self.player.charge, self.qr_mode,
        )

        if self.qr_mode:
            draw_panel(self.screen, pygame.Rect(475, 105, 330, 52), fill=(13, 19, 38, 235))
            draw_text(self.screen, "QR SCANNING ACTIVE · SHOW A CARD",
                      self.fonts["small_bold"], COLORS["gold_light"],
                      (640, 131), center=True)
            preview = self.camera.preview_rgb()
            if preview is not None:
                preview_surface = pygame.surfarray.make_surface(preview.swapaxes(0, 1))
                preview_surface = pygame.transform.smoothscale(preview_surface, (230, 150))
                draw_panel(self.screen, pygame.Rect(525, 165, 250, 170))
                self.screen.blit(preview_surface, (535, 175))

        if self.qr_message_time > 0:
            draw_panel(self.screen, pygame.Rect(400, 550, 480, 45), fill=(12, 17, 34, 220))
            draw_text(self.screen, self.qr_message, self.fonts["small"],
                      COLORS["gold_light"], (640, 572), center=True)

        if self.scene_fade > 0:
            fade_layer = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            fade_layer.fill((4, 5, 18, int(self.scene_fade)))
            self.screen.blit(fade_layer, (0, 0))

    def _draw_charge_runes(self, surface):
        x, y = self.player.center
        radius = 76 + int(self.player.charge * 34)
        alpha = 120 + int(self.player.charge * 100)
        ring = pygame.Surface((220, 220), pygame.SRCALPHA)
        center = (110, 110)
        pygame.draw.circle(ring, (*COLORS["purple"], alpha), center, radius, 2)
        pygame.draw.circle(ring, (*COLORS["gold"], 90), center, radius - 13, 1)
        for index in range(8):
            angle = self.time * 0.8 + index * math.tau / 8
            px = center[0] + math.cos(angle) * radius
            py = center[1] + math.sin(angle) * radius
            pygame.draw.circle(ring, (*COLORS["gold_light"], 220), (int(px), int(py)), 4)
        surface.blit(ring, (int(x - 110), int(y - 210)), special_flags=pygame.BLEND_ADD)

    def _draw_pause(self):
        shade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        shade.fill((3, 5, 16, 175))
        self.screen.blit(shade, (0, 0))
        draw_text(self.screen, "PAUSED", self.fonts["large"], COLORS["gold_light"],
                  (SCREEN_WIDTH // 2, 290), center=True)
        self.pause_buttons = {
            "resume": pygame.Rect(490, 370, 300, 50),
            "menu": pygame.Rect(490, 435, 300, 50),
        }
        mouse = pygame.mouse.get_pos()
        draw_button(self.screen, self.pause_buttons["resume"], "RESUME", self.fonts["small_bold"], mouse)
        draw_button(self.screen, self.pause_buttons["menu"], "MAIN MENU", self.fonts["small_bold"], mouse)

    def _draw_stage_clear(self):
        self._draw_center_overlay("ENCOUNTER CLEARED", self.stage_clear_title,
                                  "The next challenge is approaching...")

    def _draw_end_screen(self, victory):
        title = "VICTORY" if victory else "THE ARCANE FADES"
        subtitle = "The realm is safe — for now." if victory else "The Void has consumed your light."
        self._draw_center_overlay(title, subtitle, "Press R or ENTER to begin a new adventure")

    def _draw_center_overlay(self, title, subtitle, footer):
        shade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        shade.fill((3, 5, 16, 185))
        self.screen.blit(shade, (0, 0))
        rect = pygame.Rect(220, 245, 840, 230)
        draw_panel(self.screen, rect, fill=(12, 16, 34, 245))
        draw_text(self.screen, title, self.fonts["large"], COLORS["gold_light"],
                  (SCREEN_WIDTH // 2, 310), center=True)
        draw_text(self.screen, subtitle, self.fonts["medium"], COLORS["white"],
                  (SCREEN_WIDTH // 2, 370), center=True)
        draw_text(self.screen, footer, self.fonts["small"], COLORS["muted"],
                  (SCREEN_WIDTH // 2, 425), center=True)


