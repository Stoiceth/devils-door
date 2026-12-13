import math

import pygame

from dsa.linked_queue import Queue
from dsa.sorting import merge_sort
from game import config
from game.audio import audio
from game.demon_sprites import DemonSpriteSystem

T = config.TILE


# ---------- shared drawing helpers (the editor uses these too) ----------

def draw_spikes_up(surface, c, r, height, color):
    base = (r + 1) * T
    for i in range(3):
        left = c * T + i * T / 3
        pygame.draw.polygon(surface, color,
                            [(left, base), (left + T / 6, base - height), (left + T / 3, base)])


def draw_spikes_down(surface, x, top, color):
    """Spikes hanging from a ceiling. x = left edge, top = y of the spike base (pixels)."""
    for i in range(3):
        left = x + i * T / 3
        pygame.draw.polygon(surface, color,
                            [(left, top), (left + T / 6, top + T * 0.6), (left + T / 3, top)])


def draw_saw(surface, center, angle):
    cx, cy = center
    radius = T * 0.45
    points = []
    for i in range(16):                       # 8 teeth: alternate outer and inner points
        a = angle + i * math.pi / 8
        rr = radius if i % 2 == 0 else radius * 0.72
        points.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    pygame.draw.polygon(surface, (170, 170, 180), points)
    pygame.draw.circle(surface, config.DARK, (int(cx), int(cy)), int(radius * 0.25))


def circle_hits_rect(center, radius, rect):
    """True if a circle overlaps a rectangle (closest-point test)."""
    nearest_x = max(rect.left, min(center[0], rect.right))
    nearest_y = max(rect.top, min(center[1], rect.bottom))
    return (center[0] - nearest_x) ** 2 + (center[1] - nearest_y) ** 2 < radius ** 2


# ---------- traps ----------

def trigger_center(data):
    """The point a trap's trigger radius is measured from. The editor draws the same circle."""
    x, y = data.get("x", 0), data.get("y", 0)
    if data.get("type") == "pusher":
        return ((x + data.get("w", 2) / 2) * T, (y + data.get("h", 3) / 2) * T)
    return ((x + 0.5) * T, (y + 0.5) * T)


class Trap:
    """Base trap.
    trigger_x: the column that ARMS the trap (None = active from the start).
    radius: once armed, the trap fires only when the player is within this many tiles
            (None = fires as soon as it is armed)."""

    def __init__(self, data):
        self.x = data.get("x", 0)
        self.y = data.get("y", 0)
        self.radius = data.get("radius")
        self.trigger_x = data.get("trigger_x")
        self.trigger_dir = data.get("trigger_dir", "both")   # both | left_to_right | right_to_left
        if self.trigger_x is None and self.radius is not None:
            self.trigger_x = 0                     # radius only: armed from the start
        self.trigger_point = trigger_center(data)
        self.active = self.trigger_x is None

    def in_range(self, rect):
        if self.radius is None:
            return True
        cx, cy = self.trigger_point
        return (rect.centerx - cx) ** 2 + (rect.centery - cy) ** 2 <= (self.radius * T) ** 2

    def activate(self, level):
        self.active = True

    def update(self, dt, level, player_rect):
        pass

    def kills(self, rect):
        return False

    def draw(self, surface):
        pass


class Spike(Trap):
    """Visible spike, or a hidden one that pops up if it has a trigger_x.
    angle: 0=up, 90=right, 180=down, 270=left (degrees)"""
    RISE_TIME = 0.08

    def __init__(self, data):
        super().__init__(data)
        self.angle = data.get("angle", 0)  # 0, 90, 180, 270
        self.progress = 1.0 if self.active else 0.0

    def update(self, dt, level, player_rect):
        if self.active and self.progress < 1.0:
            self.progress = min(1.0, self.progress + dt / self.RISE_TIME)

    def _get_orientation(self):
        """Convert angle to orientation: 'up', 'right', 'down', 'left'"""
        a = self.angle % 360
        if a == 0:
            return "up"
        elif a == 90:
            return "right"
        elif a == 180:
            return "down"
        else:  # 270
            return "left"

    def hitbox(self):
        h = T * 0.6 * self.progress
        orient = self._get_orientation()
        if orient == "up":
            return pygame.FRect(self.x * T + 4, (self.y + 1) * T - h, T - 8, h)
        elif orient == "down":
            return pygame.FRect(self.x * T + 4, self.y * T, T - 8, h)
        elif orient == "right":
            return pygame.FRect(self.x * T + T - h, self.y * T + 4, h, T - 8)
        else:  # left
            return pygame.FRect(self.x * T, self.y * T + 4, h, T - 8)

    def kills(self, rect):
        return self.progress >= 0.5 and rect.colliderect(self.hitbox())

    def draw(self, surface):
        if self.progress > 0:
            orient = self._get_orientation()
            height = T * 0.6 * self.progress
            if orient == "up":
                draw_spikes_up(surface, self.x, self.y, height, config.DARK)
            elif orient == "down":
                draw_spikes_down(surface, self.x * T, self.y * T, config.DARK)
            elif orient == "right":
                # Draw spikes pointing right
                base_y = self.y * T + T // 2
                for i in range(3):
                    top = base_y - T / 2 + i * T / 3
                    pygame.draw.polygon(surface, config.DARK,
                                        [(self.x * T + T, top), (self.x * T + T - height, top + T / 6), (self.x * T + T, top + T / 3)])
            else:  # left
                base_y = self.y * T + T // 2
                for i in range(3):
                    top = base_y - T / 2 + i * T / 3
                    pygame.draw.polygon(surface, config.DARK,
                                        [(self.x * T, top), (self.x * T + height, top + T / 6), (self.x * T, top + T / 3)])


class FallingSpike(Trap):
    """Hangs from a ceiling/wall. Drops when the player reaches trigger_x
    (default: one column before the spike).
    angle: 0=down, 90=left, 180=up, 270=right (degrees) - direction it falls"""
    START_SPEED = 300
    GRAVITY = 2500

    def __init__(self, data):
        super().__init__(data)
        self.angle = data.get("angle", 0)  # 0=down, 90=left, 180=up, 270=right
        if self.trigger_x is None:
            self.trigger_x = max(0, self.x - 1)
        self.active = False
        self.pos = [float(self.x * T + T / 2), float(self.y * T + T / 2)]  # center position
        self.vx = 0.0
        self.vy = 0.0
        self.gone = False

    def _get_direction_vector(self):
        """Get unit vector for fall direction based on angle"""
        a = self.angle % 360
        if a == 0:  # down
            return (0, 1)
        elif a == 90:  # left
            return (-1, 0)
        elif a == 180:  # up
            return (0, -1)
        else:  # 270, right
            return (1, 0)

    def activate(self, level):
        super().activate(level)
        dx, dy = self._get_direction_vector()
        self.vx = dx * self.START_SPEED
        self.vy = dy * self.START_SPEED

    def update(self, dt, level, player_rect):
        if not self.active or self.gone:
            return
        dx, dy = self._get_direction_vector()
        self.vx += dx * self.GRAVITY * dt
        self.vy += dy * self.GRAVITY * dt
        self.pos[0] += self.vx * dt
        self.pos[1] += self.vy * dt
        # Check if hit solid ground
        tip_x = int((self.pos[0] + dx * T * 0.6) // T)
        tip_y = int((self.pos[1] + dy * T * 0.6) // T)
        if level.is_solid(tip_x, tip_y) or self.pos[1] > config.HEIGHT or self.pos[1] < 0 or self.pos[0] < 0 or self.pos[0] > config.WIDTH:
            self.gone = True

    def hitbox(self):
        return pygame.FRect(self.pos[0] - T / 2 + 4, self.pos[1] - T / 2, T - 8, T * 0.6)

    def kills(self, rect):
        return not self.gone and rect.colliderect(self.hitbox())

    def draw(self, surface):
        if not self.gone:
            a = self.angle % 360
            if a == 0:
                draw_spikes_down(surface, int(self.pos[0] - T / 2), int(self.pos[1] - T / 2), config.DARK)
            elif a == 180:
                # Up - flip the down spike
                draw_spikes_up(surface, int(self.pos[0] - T / 2), int(self.pos[1] - T / 2), T * 0.6, config.DARK)
            elif a == 90:
                # Left - draw horizontal spike pointing left
                base_x = int(self.pos[0] - T / 2)
                base_y = int(self.pos[1] - T / 2)
                for i in range(3):
                    left = base_y + i * T / 3
                    pygame.draw.polygon(surface, config.DARK,
                                        [(base_x + T, left), (base_x + T - T * 0.6, left + T / 6), (base_x + T, left + T / 3)])
            else:  # 270, right
                base_x = int(self.pos[0] - T / 2)
                base_y = int(self.pos[1] - T / 2)
                for i in range(3):
                    left = base_y + i * T / 3
                    pygame.draw.polygon(surface, config.DARK,
                                        [(base_x, left), (base_x + T * 0.6, left + T / 6), (base_x, left + T / 3)])


class Saw(Trap):
    """Spinning blade patrolling back and forth. axis 'x' or 'y', range in tiles.
    angle: start angle offset in degrees (0, 90, 180, 270)"""
    RADIUS = T * 0.45

    def __init__(self, data):
        super().__init__(data)
        self.range = data.get("range", 4) * T
        self.speed = data.get("speed", 120)
        self.axis = data.get("axis", "x")
        self.travel = 0.0
        self.angle = math.radians(data.get("angle", 0))  # start angle in radians

    def update(self, dt, level, player_rect):
        self.angle += dt * 12
        if self.active:
            self.travel += self.speed * dt

    def center(self):
        offset = 0.0
        if self.range:
            offset = self.travel % (2 * self.range)     # go out, then come back
            if offset > self.range:
                offset = 2 * self.range - offset
        x = self.x * T + T / 2
        y = self.y * T + T / 2
        return (x + offset, y) if self.axis == "x" else (x, y + offset)

    def kills(self, rect):
        return circle_hits_rect(self.center(), self.RADIUS * 0.85, rect)

    def draw(self, surface):
        draw_saw(surface, self.center(), self.angle)


class InvertControls(Trap):
    """Invisible. Passing its column swaps left and right. Two of them swap back."""

    def __init__(self, data):
        super().__init__(data)
        self.angle = data.get("angle", 0)  # placeholder, not used yet
        if self.trigger_x is None:
            self.trigger_x = self.x
        self.active = False


class Devil(Trap):
    """Follows the player's exact trail, `delay` seconds behind.
    Every frame the player's position is enqueued; the devil dequeues the positions
    older than the delay. It walks where you walked, so it can never get stuck."""
    SIZE = 26

    def __init__(self, data):
        super().__init__(data)
        self.delay = data.get("delay", 1.2)
        self.clock = 0.0
        self.trail = Queue()
        # Spawn where the editor placed it; (0, 0) means "not placed", so it
        # appears only once the trail reaches it (keeps old levels unchanged).
        self.spawn = ((self.x + 0.5) * T, (self.y + 0.5) * T)
        self.pos = self.spawn if (self.x, self.y) != (0, 0) else None
        self.prev_pos = None
        self.attack_timer = 0.0
        # Animation state
        self.sprites = DemonSpriteSystem.load()
        self.anim_state = "chase"
        self.anim_frame = 0.0
        self.anim_speed = 8.0
        self.facing_right = True

    def update(self, dt, level, player_rect):
        self.clock += dt
        self.trail.enqueue((self.clock, player_rect.centerx, player_rect.centery))
        while not self.trail.is_empty() and self.trail.peek()[0] <= self.clock - self.delay:
            _, x, y = self.trail.dequeue()
            self.prev_pos = self.pos
            self.pos = (x, y)

        # Advance animation
        frames = self.sprites.get(self.anim_state, [])
        if frames:
            self.anim_frame = (self.anim_frame + self.anim_speed * dt) % len(frames)

        # Turn around based on movement direction
        if self.prev_pos is not None and self.pos is not None:
            if self.pos[0] > self.prev_pos[0] + 1:
                self.facing_right = True
            elif self.pos[0] < self.prev_pos[0] - 1:
                self.facing_right = False

    def hitbox(self):
        if self.pos is None:
            return None
        x, y = self.pos
        s = self.SIZE * 0.8
        return pygame.FRect(x - s / 2, y - s / 2, s, s)

    def kills(self, rect):
        hb = self.hitbox()
        if hb is not None and rect.colliderect(hb):
            self.attack_timer -= config.MAX_DT if hasattr(config, "MAX_DT") else 1 / 60
            if self.attack_timer <= 0:
                audio.play_sfx("attack")
                self.attack_timer = 0.5
            return True
        return False

    def draw(self, surface):
        if self.pos is None:
            return

        frames = self.sprites.get(self.anim_state, [])
        if frames:
            idx = int(self.anim_frame) % len(frames)
            frame = frames[idx]
            target_h = int(config.TILE * 1.4)
            aspect = frame.get_width() / frame.get_height()
            target_w = int(target_h * aspect)
            scaled = pygame.transform.scale(frame, (target_w, target_h))
            if not self.facing_right:
                scaled = pygame.transform.flip(scaled, True, False)
            draw_rect = scaled.get_rect(center=(int(self.pos[0]), int(self.pos[1])))
            surface.blit(scaled, draw_rect)
        else:
            # Fallback
            red = (200, 20, 20)
            body = pygame.Rect(0, 0, self.SIZE, self.SIZE)
            body.center = (int(self.pos[0]), int(self.pos[1]))
            pygame.draw.rect(surface, red, body, border_radius=6)
            pygame.draw.polygon(surface, red, [(body.left, body.top + 4), (body.left - 4, body.top - 10),
                                               (body.left + 8, body.top)])
            pygame.draw.polygon(surface, red, [(body.right, body.top + 4), (body.right + 4, body.top - 10),
                                               (body.right - 8, body.top)])
            for dx in (-6, 6):
                pygame.draw.circle(surface, config.WHITE, (body.centerx + dx, body.centery - 3), 4)
                pygame.draw.circle(surface, config.DARK, (body.centerx + dx, body.centery - 3), 2)


class FloorCollapse(Trap):
    FALL_SPEED = 600

    def __init__(self, data):
        super().__init__(data)
        width = data.get("width", 1)
        height = data.get("height", 1)
        self.cells = [(self.x + i, self.y + j) for i in range(width) for j in range(height)]
        self.offset = 0.0

    def activate(self, level):
        super().activate(level)
        for cell in self.cells:
            level.solid.discard(cell)

    def update(self, dt, level, player_rect):
        if self.active and self.offset < config.HEIGHT:
            self.offset += self.FALL_SPEED * dt

    def draw(self, surface):
        if not self.active or self.offset >= config.HEIGHT:
            return
        for c, r in self.cells:
            pygame.draw.rect(surface, config.YELLOW, (c * T, r * T + self.offset, T, T))


class DoorRun(Trap):
    SPEED = 900

    def __init__(self, data):
        super().__init__(data)
        self.target_x = data["to_x"] * T + 5

    def update(self, dt, level, player_rect):
        if not self.active:
            return
        step = self.SPEED * dt
        if level.door_x < self.target_x:
            level.door_x = min(self.target_x, level.door_x + step)
        else:
            level.door_x = max(self.target_x, level.door_x - step)

def draw_cannon(surface, c, r, direction):
    body = pygame.Rect(c * T + 4, r * T + 6, T - 8, T - 12)
    pygame.draw.rect(surface, config.DARK, body, border_radius=4)
    cx = c * T + T // 2
    cy = r * T + T // 2
    if direction == "left":
        barrel = pygame.Rect(c * T - 4, cy - 4, 12, 8)
    elif direction == "right":
        barrel = pygame.Rect(c * T + T - 8, cy - 4, 12, 8)
    elif direction == "up":
        barrel = pygame.Rect(cx - 4, r * T - 4, 8, 12)
    else:  # down
        barrel = pygame.Rect(cx - 4, r * T + T - 8, 8, 12)
    pygame.draw.rect(surface, config.DARK, barrel)


def draw_crumble(surface, rect):
    pygame.draw.rect(surface, (235, 160, 50), rect)
    pygame.draw.line(surface, config.DARK, (rect.left + 6, rect.top + 4), (rect.centerx, rect.centery), 2)
    pygame.draw.line(surface, config.DARK, (rect.centerx, rect.centery), (rect.right - 5, rect.bottom - 8), 2)


class Shot:
    """A bullet (flies straight) or a bomb (falls, then explodes on impact)."""
    GRAVITY = 1400
    MAX_FALL = 900
    BLAST_TIME = 0.25

    def __init__(self, x, y, vx, vy, bomb):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.bomb = bomb
        self.blast = 0.0          # > 0 while exploding
        self.done = False

    def update(self, dt, level):
        if self.done:
            return
        if self.blast > 0:
            self.blast -= dt
            if self.blast <= 0:
                self.done = True
            return
        if self.bomb:
            self.vy = min(self.vy + self.GRAVITY * dt, self.MAX_FALL)
        self.x += self.vx * dt
        self.y += self.vy * dt
        hit = level.is_solid(int(self.x // T), int(self.y // T))
        if not hit:
            # moving push walls count as solid for shots too
            for block in level.blockers:
                if circle_hits_rect((self.x, self.y), self.radius(), block):
                    hit = True
                    break
        out = not (0 <= self.x <= config.WIDTH and self.y <= config.HEIGHT)
        if hit and self.bomb:
            self.blast = self.BLAST_TIME
            audio.play_sfx("bomb_explode")
        elif hit or out:
            self.done = True

    def radius(self):
        if self.blast > 0:
            return T * 1.3            # explosion
        return T * 0.3 if self.bomb else T * 0.18

    def kills(self, rect):
        return not self.done and circle_hits_rect((self.x, self.y), self.radius(), rect)

    def draw(self, surface):
        if self.done:
            return
        center = (int(self.x), int(self.y))
        if self.blast > 0:
            pygame.draw.circle(surface, (255, 140, 0), center, int(self.radius()))
            pygame.draw.circle(surface, config.YELLOW, center, int(self.radius() * 0.6))
        else:
            pygame.draw.circle(surface, config.DARK, center, int(self.radius()))


class Cannon(Trap):
    """Fires every `interval` seconds. dir: 'left', 'right', 'down' (drops bombs), or 'up'.
    One cannon's shots expire in the order they were fired (FIFO), so they live in
    a Queue and dead shots are removed from the front in O(1)."""
    BULLET_SPEED = 260

    def __init__(self, data):
        super().__init__(data)
        self.dir = data.get("dir", "left")
        self.interval = data.get("interval", 1.6)
        self.timer = self.interval * 0.5          # first shot comes quickly
        self.shots = Queue()

    def _new_shot(self):
        cx = self.x * T + T / 2
        cy = self.y * T + T / 2
        if self.dir == "left":
            return Shot(cx - T / 2, cy, -self.BULLET_SPEED, 0, bomb=False)
        if self.dir == "right":
            return Shot(cx + T / 2, cy, self.BULLET_SPEED, 0, bomb=False)
        if self.dir == "up":
            return Shot(cx, cy - T / 2, 0, -self.BULLET_SPEED, bomb=False)
        return Shot(cx, cy + T / 2, 0, 60, bomb=True)

    def update(self, dt, level, player_rect):
        if self.active:
            self.timer -= dt
            if self.timer <= 0:
                self.timer += self.interval
                audio.play_sfx("cannon_shoot")
                self.shots.enqueue(self._new_shot())
        for shot in self.shots:
            shot.update(dt, level)
        while not self.shots.is_empty() and self.shots.peek().done:
            self.shots.dequeue()

    def kills(self, rect):
        return any(shot.kills(rect) for shot in self.shots)

    def draw(self, surface):
        for shot in self.shots:
            shot.draw(surface)
        draw_cannon(surface, self.x, self.y, self.dir)


class Crumble(Trap):
    """Floor tile that shakes, then vanishes DELAY seconds after the player stands on it.
    A row of them shrinks under your feet as you run."""
    DELAY = 0.4

    def __init__(self, data):
        super().__init__(data)
        self.angle = data.get("angle", 0)  # placeholder, not used yet
        self.timer = None         # starts counting once touched
        self.gone = False

    def rect(self):
        return pygame.FRect(self.x * T, self.y * T, T, T)

    def update(self, dt, level, player_rect):
        if self.gone:
            return
        if self.timer is None:
            feet = pygame.FRect(player_rect.left, player_rect.bottom, player_rect.width, 2)
            if feet.colliderect(self.rect()):
                self.timer = self.DELAY
        else:
            self.timer -= dt
            if self.timer <= 0:
                self.gone = True
                level.solid.discard((self.x, self.y))

    def draw(self, surface):
        if self.gone:
            return
        cell = self.rect()
        pygame.draw.rect(surface, config.BG, cell)           # hide the plain tile underneath
        if self.timer is not None:
            cell = cell.move(2 if int(self.timer * 40) % 2 else -2, 0)   # shake
        draw_crumble(surface, cell)

def draw_trampoline(surface, c, r, squash):
    base = (r + 1) * T
    top = base - T * 0.55 + squash * 40          # pad dips when it fires
    cx = c * T + T / 2
    pygame.draw.rect(surface, config.DARK, (cx - 3, top, 6, base - top))
    pygame.draw.rect(surface, (60, 160, 230), (c * T + 3, top - 4, T - 6, 7), border_radius=2)


class Pusher(Trap):
    """Solid block that slides in and shoves the player. dir: left / right / up / down.
    hidden=True: it doesn't exist until triggered, then appears and slides (spawns in).
    Stops after `dist` tiles or when it reaches new ground.
    Squeezing the player into ground or off the screen edge = crushed."""
    STEPS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}

    def __init__(self, data):
        super().__init__(data)
        self.block = pygame.FRect(self.x * T, self.y * T, data.get("w", 2) * T, data.get("h", 3) * T)
        self.dir = data.get("dir", "right")
        self.dist = data.get("dist", 8) * T
        self.speed = data.get("speed", 260)
        self.hidden = data.get("hidden", True)
        self.moved = 0.0
        self.crushed = False
        self.registered = False

    def _solid_cells(self, level, rect):
        return {cell for cell in level.cells_touching(rect) if level.is_solid(*cell)}

    def update(self, dt, level, player_rect):
        if not self.registered and (self.active or not self.hidden):
            level.blockers.append(self.block)    # the player now collides with it
            self.registered = True
        if not self.active or self.moved >= self.dist:
            return

        dx, dy = self.STEPS[self.dir]
        step = min(self.speed * dt, self.dist - self.moved)
        nxt = self.block.move(dx * step, dy * step)
        # only ground it is moving INTO stops it (a crusher may start inside a ceiling)
        if self._solid_cells(level, nxt) - self._solid_cells(level, self.block):
            self.moved = self.dist
            return
        self.block.x, self.block.y = nxt.x, nxt.y      # move in place: level.blockers holds this rect
        self.moved += step

        if player_rect.colliderect(self.block):
            if dx > 0:
                player_rect.left = self.block.right
            elif dx < 0:
                player_rect.right = self.block.left
            elif dy > 0:
                player_rect.top = self.block.bottom
            else:
                player_rect.bottom = self.block.top
            squeezed = bool(self._solid_cells(level, player_rect))
            off_screen = player_rect.left < 0 or player_rect.right > config.WIDTH
            if squeezed or off_screen:
                self.crushed = True

    def kills(self, rect):
        return self.crushed

    def draw(self, surface):
        if self.registered:
            pygame.draw.rect(surface, config.YELLOW, self.block)
            # Draw arrow indicator showing push direction
            cx = self.block.centerx
            cy = self.block.centery
            arrow_len = min(self.block.width, self.block.height) * 0.3
            if self.dir == "right":
                pygame.draw.polygon(surface, config.DARK,
                                    [(cx + arrow_len, cy), (cx, cy - arrow_len/2), (cx, cy + arrow_len/2)])
            elif self.dir == "left":
                pygame.draw.polygon(surface, config.DARK,
                                    [(cx - arrow_len, cy), (cx, cy - arrow_len/2), (cx, cy + arrow_len/2)])
            elif self.dir == "up":
                pygame.draw.polygon(surface, config.DARK,
                                    [(cx, cy - arrow_len), (cx - arrow_len/2, cy), (cx + arrow_len/2, cy)])
            else:  # down
                pygame.draw.polygon(surface, config.DARK,
                                    [(cx, cy + arrow_len), (cx - arrow_len/2, cy), (cx + arrow_len/2, cy)])


class Trampoline(Trap):
    """Spring on the floor. Touching it launches the player ~9 tiles up."""
    BOUNCE = 1050

    def __init__(self, data):
        super().__init__(data)
        self.angle = data.get("angle", 0)  # placeholder, not used yet
        self.squash = 0.0

    def pad(self):
        return pygame.FRect(self.x * T + 3, self.y * T + T * 0.6, T - 6, T * 0.4)

    def try_launch(self, player):
        feet = pygame.FRect(player.rect.left, player.rect.bottom - 4, player.rect.width, 6)
        if player.vy >= 0 and feet.colliderect(self.pad()):
            player.launch(self.BOUNCE)
            self.squash = 0.15
            return True
        return False

    def update(self, dt, level, player_rect):
        self.squash = max(0.0, self.squash - dt)

    def draw(self, surface):
        draw_trampoline(surface, self.x, self.y, self.squash)

TRAP_TYPES = {
    "spike": Spike,
    "falling_spike": FallingSpike,
    "saw": Saw,
    "invert": InvertControls,
    "devil": Devil,
    "cannon": Cannon,
    "crumble": Crumble,
    "pusher": Pusher,
    "trampoline": Trampoline,
    "floor_collapse": FloorCollapse,
    "door_run": DoorRun,
}


def make_trap(data):
    cls = TRAP_TYPES.get(data["type"])
    if cls is None:
        raise ValueError(f"Unknown trap type: {data['type']}")
    return cls(data)


class TrapSystem:
    def __init__(self, level, trap_data):
        self.level = level
        self.trap_data = trap_data
        self.reset()

    def reset(self):
        """Fresh traps and an untouched level. Called on every death."""
        self.level.reset()
        self.level.blockers = []        # forget every moving wall from the last life
        self.traps = [make_trap(d) for d in self.trap_data]
        waiting = [t for t in self.traps if not t.active]
        self.pending = Queue(merge_sort(waiting, key=lambda t: t.trigger_x))
        self.armed = []                 # reached their column, waiting for the player to come close
        self._prev_centerx = None       # for trigger direction crossing detection

    def update(self, dt, player_rect):
        # 1. Direction-agnostic arming: a pending trap is ready once the player
        #    reaches its trigger radius (if it has one) or passes its trigger
        #    column. Passing the column works in either direction, so paths
        #    that loop back left (e.g. Level 4 upper platforms) arm too.
        #    Scans every pending trap (trap counts are small) so a trap on the
        #    right isn't blocked by one on the left.
        prev_centerx = self._prev_centerx
        self._prev_centerx = player_rect.centerx
        now_armed = []
        for trap in list(self.pending):
            if trap.trigger_dir != "both":
                # Direction-restricted traps arm only when the player crosses
                # the trigger column in the allowed direction.
                x = trap.trigger_x * T
                if trap.trigger_dir == "left_to_right":
                    crossed = prev_centerx is not None and prev_centerx < x <= player_rect.centerx
                else:
                    crossed = prev_centerx is not None and prev_centerx > x >= player_rect.centerx
                if not crossed:
                    continue
            else:
                # "both" direction: arm when the player crosses the trigger
                # column in either direction. The radius is only checked AFTER
                # arming (step 2). Exception: trigger_x=0 means radius-only
                # trap armed from start. Traps without radius (e.g., InvertControls)
                # arm when player reaches the column (old behavior).
                x = trap.trigger_x * T
                if x == 0:
                    # Radius-only trap: already armed (handled in __init__),
                    # but if somehow still pending, arm immediately.
                    pass
                elif trap.radius is None:
                    # No radius: arm when player reaches the column (position-based)
                    if player_rect.centerx < x:
                        continue
                else:
                    crossed = (prev_centerx is not None and
                              ((prev_centerx < x <= player_rect.centerx) or
                               (prev_centerx > x >= player_rect.centerx)))
                    if not crossed:
                        continue
            now_armed.append(trap)
        for trap in now_armed:
            self.pending.remove(trap)
            self.armed.append(trap)
        # 2. Armed traps fire once the player is inside their radius
        if self.armed:
            still_waiting = []
            for trap in self.armed:
                if trap.in_range(player_rect):
                    trap.activate(self.level)
                else:
                    still_waiting.append(trap)
            self.armed = still_waiting
        for trap in self.traps:
            trap.update(dt, self.level, player_rect)

    def bounce(self, player):
        for trap in self.traps:
            if isinstance(trap, Trampoline) and trap.try_launch(player):
                return

    @property
    def inverted(self):
        """An odd number of triggered invert zones means left and right are swapped."""
        flips = sum(1 for t in self.traps if isinstance(t, InvertControls) and t.active)
        return flips % 2 == 1

    def kills(self, rect):
        return any(trap.kills(rect) for trap in self.traps)

    def killer(self, rect):
        """Name of the trap touching the player, or None. Saved as the death cause."""
        for trap in self.traps:
            if trap.kills(rect):
                return type(trap).__name__.lower()
        return None

    def draw(self, surface):
        for trap in self.traps:
            trap.draw(surface)