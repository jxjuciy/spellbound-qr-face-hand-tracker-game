"""Spell particles, floating damage text, and screen impact effects."""

import math
import random
import pygame


class Particle:
    def __init__(self, x, y, color, velocity, lifetime=0.7, radius=4):
        self.x = float(x)
        self.y = float(y)
        self.color = color
        self.vx, self.vy = velocity
        self.life = lifetime
        self.max_life = lifetime
        self.radius = radius

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= 0.985
        self.vy += 20 * dt
        self.life -= dt

    def draw(self, surface):
        if self.life <= 0:
            return
        alpha_ratio = max(0.0, self.life / self.max_life)
        radius = max(1, int(self.radius * alpha_ratio))
        glow = pygame.Surface((radius * 6, radius * 6), pygame.SRCALPHA)
        center = radius * 3
        pygame.draw.circle(glow, (*self.color, int(45 * alpha_ratio)), (center, center), radius * 3)
        pygame.draw.circle(glow, (*self.color, int(180 * alpha_ratio)), (center, center), radius)
        surface.blit(glow, (int(self.x - center), int(self.y - center)), special_flags=pygame.BLEND_ADD)


class ParticleSystem:
    def __init__(self):
        self.particles = []

    def burst(self, position, color, count=24, speed=180, lifetime=0.8):
        x, y = position
        for _ in range(count):
            angle = random.random() * math.tau
            velocity = (
                math.cos(angle) * random.uniform(speed * 0.25, speed),
                math.sin(angle) * random.uniform(speed * 0.25, speed),
            )
            self.particles.append(
                Particle(x, y, color, velocity, random.uniform(lifetime * 0.45, lifetime), random.randint(2, 6))
            )

    def trail(self, position, color, count=2):
        x, y = position
        for _ in range(count):
            self.particles.append(
                Particle(
                    x + random.uniform(-5, 5),
                    y + random.uniform(-5, 5),
                    color,
                    (random.uniform(-35, 35), random.uniform(-35, 35)),
                    random.uniform(0.2, 0.45),
                    random.randint(2, 4),
                )
            )

    def update(self, dt):
        for particle in self.particles:
            particle.update(dt)
        self.particles = [particle for particle in self.particles if particle.life > 0]

    def draw(self, surface):
        for particle in self.particles:
            particle.draw(surface)


class DamageNumber:
    def __init__(self, position, amount, color):
        self.x, self.y = position
        self.amount = int(amount)
        self.color = color
        self.life = 1.0

    def update(self, dt):
        self.y -= 42 * dt
        self.life -= dt

    def draw(self, surface, font):
        if self.life <= 0:
            return
        text = font.render(str(self.amount), True, self.color)
        shadow = font.render(str(self.amount), True, (10, 10, 20))
        surface.blit(shadow, (int(self.x + 2), int(self.y + 2)))
        surface.blit(text, (int(self.x), int(self.y)))

