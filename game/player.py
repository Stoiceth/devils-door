import pygame
from game import config
from game.audio import audio

T = config.TILE

# ====================================================================
# Player - the hero: movement, collision and animation
# An AABB box against the tile grid; the demon reuses the same approach.
# ====================================================================
class Player:
    _loaded_sprites = None

    @classmethod
    # Load idle / walk / jump frames once from assets/player (_0 is a header).
    def load_sprites(cls):
        if cls._loaded_sprites is not None:
            return cls._loaded_sprites

        cls._loaded_sprites = {"idle": [], "walk": [], "jump": []}
        folder = config.ROOT / "assets" / "player"

        # Load idle frames (skip 0 as it's a header)
        i = 1
        while True:
            path = folder / f"idle_{i}.png"
            if path.exists():
                img = pygame.image.load(path)
                if pygame.display.get_init() and pygame.display.get_surface():
                    img = img.convert_alpha()
                # Scale to fit character size nicely (e.g. height around 36px)
                cls._loaded_sprites["idle"].append(img)
                i += 1
            else:
                break

        # Load walk frames (skip 0 as it's a header)
        i = 1
        while True:
            path = folder / f"walk_{i}.png"
            if path.exists():
                img = pygame.image.load(path)
                if pygame.display.get_init() and pygame.display.get_surface():
                    img = img.convert_alpha()
                cls._loaded_sprites["walk"].append(img)
                i += 1
            else:
                break

        # Load jump frames (skip 0 as it's a header)
        i = 1
        while True:
            path = folder / f"jump_{i}.png"
            if path.exists():
                img = pygame.image.load(path)
                if pygame.display.get_init() and pygame.display.get_surface():
                    img = img.convert_alpha()
                cls._loaded_sprites["jump"].append(img)
                i += 1
            else:
                break

        return cls._loaded_sprites

    # State: collision box, velocity, ground flags and animation timers.
    def __init__(self, x, y):
        # The collision box - the sprite is only the picture drawn on top.
        self.rect = pygame.FRect(x, y, config.PLAYER_W, config.PLAYER_H)
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.launched = False
        self.spawn_timer = 0.5
        self.walk_timer = 0.0

        # Animation state
        self.sprites = self.load_sprites()
        self.anim_state = "idle"
        self.anim_frame = 0.0
        self.anim_speed = 8.0 # frames per second
        self.facing_right = True

    # Remember the jump press for a few frames (jump buffering).
    def queue_jump(self):
        self.jump_buffer = config.JUMP_BUFFER

    # Releasing early cuts the jump short (variable jump height).
    def release_jump(self):
        if self.vy < 0 and not self.launched:
            self.vy *= 0.5

    # A trampoline boost: upward speed that ignores the normal jump.
    def launch(self, speed):
        self.vy = -speed
        self.on_ground = False
        self.coyote = 0.0
        self.launched = True

    # One physics step: input -> gravity -> collision -> animation.
    def update(self, dt, level, keys, inverted=False):
        if self.spawn_timer > 0:
            self.spawn_timer -= dt
            return

        # Read horizontal input; invert zones swap left and right.
        right = keys[pygame.K_RIGHT] or keys[pygame.K_d]
        left = keys[pygame.K_LEFT] or keys[pygame.K_a]
        if inverted:
            left, right = right, left

        dx = right - left
        # Instant acceleration - the movement feels snappy.
        self.vx = dx * config.MOVE_SPEED

        if dx != 0:
            self.facing_right = (dx > 0)

        # Gravity, capped at the terminal fall speed.
        self.vy = min(self.vy + config.GRAVITY * dt, config.MAX_FALL)

        # Coyote time: you may still jump just after walking off a ledge.
        self.coyote = config.COYOTE_TIME if self.on_ground else max(0.0, self.coyote - dt)
        self.jump_buffer = max(0.0, self.jump_buffer - dt)
        # Jump only when a recent press meets ground (or coyote) time.
        if self.jump_buffer > 0 and self.coyote > 0:
            self.vy = -config.JUMP_SPEED
            self.jump_buffer = 0.0
            self.coyote = 0.0
            self.launched = False
            audio.play_sfx("jump")

        self.walk_timer -= dt
        if dx != 0 and self.on_ground and self.walk_timer <= 0:
            audio.play_sfx("walk")
            self.walk_timer = 0.25

        # Resolve X and Y separately - the standard trick for tile collisions.
        self._move_x(self.vx * dt, level)
        self._move_y(self.vy * dt, level)

        # Keep the player inside the screen.
        self.rect.left = max(self.rect.left, 0)
        self.rect.right = min(self.rect.right, config.WIDTH)

        # Update animation state
        # Pick the animation: jump while airborne, walk while moving, else idle.
        if not self.on_ground:
            self.anim_state = "jump"
            # Choose frame based on vertical velocity
            if self.vy < -200:
                self.anim_frame = 0 # Takeoff
            elif self.vy < 200:
                self.anim_frame = 1 # Mid-air
            else:
                self.anim_frame = 2 # Falling
        elif dx != 0:
            self.anim_state = "walk"
            # Advance walk frame
            frames = self.sprites.get(self.anim_state, self.sprites["idle"])
            if frames:
                self.anim_frame = (self.anim_frame + self.anim_speed * dt) % len(frames)
        else:
            self.anim_state = "idle"
            # Advance idle frame
            frames = self.sprites.get(self.anim_state, self.sprites["idle"])
            if frames:
                self.anim_frame = (self.anim_frame + self.anim_speed * dt) % len(frames)

    # Move sideways, then push out of any solid cell we entered.
    def _move_x(self, dx, level):
        self.rect.x += dx
        for c, r in level.cells_touching(self.rect):
            if level.is_solid(c, r):
                if dx > 0:
                    self.rect.right = c * T
                elif dx < 0:
                    self.rect.left = (c + 1) * T
                self.vx = 0
        for block in level.blockers:
            if self.rect.colliderect(block):
                if dx > 0:
                    self.rect.right = block.left
                elif dx < 0:
                    self.rect.left = block.right
                self.vx = 0

    # Called when a downward move hits the ground.
    def _land(self):
        self.on_ground = True
        self.launched = False

    # Move vertically: land on floors, bump into ceilings.
    def _move_y(self, dy, level):
        self.rect.y += dy
        self.on_ground = False
        for c, r in level.cells_touching(self.rect):
            if level.is_solid(c, r):
                if dy > 0:
                    self.rect.bottom = r * T
                    self._land()
                elif dy < 0:
                    self.rect.top = (r + 1) * T
                self.vy = 0
        for block in level.blockers:
            if self.rect.colliderect(block):
                if dy > 0:
                    self.rect.bottom = block.top
                    self._land()
                elif dy < 0:
                    self.rect.top = block.bottom
                self.vy = 0

    # Draw the current frame (flipped when facing left), anchored at the feet.
    def draw(self, surface):
        frames = self.sprites.get(self.anim_state, self.sprites["idle"])
        if not frames:
            # Fallback to rectangle if sprites failed
            pygame.draw.rect(surface, config.DARK, self.rect)
            return

        idx = int(self.anim_frame) % len(frames)
        frame = frames[idx]

        # Scale frame to match character bounding box height (with a bit of padding)
        target_h = int(config.PLAYER_H * 1.6)
        aspect = frame.get_width() / frame.get_height()
        target_w = int(target_h * aspect)

        scaled = pygame.transform.scale(frame, (target_w, target_h))
        if not self.facing_right:
            scaled = pygame.transform.flip(scaled, True, False)

        # Center sprite over collision rect, anchored at the bottom feet.
        draw_rect = scaled.get_rect(midbottom=self.rect.midbottom)

        if self.spawn_timer > 0:
            scale = 1 - (self.spawn_timer * 2)
            if scale > 0:
                sw = int(target_w * scale)
                sh = int(target_h * scale)
                if sw > 0 and sh > 0:
                    s_scaled = pygame.transform.scale(scaled, (sw, sh))
                    s_rect = s_scaled.get_rect(midbottom=self.rect.midbottom)
                    surface.blit(s_scaled, s_rect)
        else:
            surface.blit(scaled, draw_rect)
