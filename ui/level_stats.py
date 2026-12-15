import pygame

from game import config
from game.level import Level
from game.scene import Scene
from game.stats import build_leaderboard, death_heatmap
from ui.widgets import Button, draw_text

T = config.TILE
PANEL_W = 330


# Level statistics - leaderboard, best times and the death heatmap.
class LevelStatsScene(Scene):
    def __init__(self, manager, level_id):
        super().__init__(manager)
        db = manager.db
        self.level = Level(db.get_level(level_id))
        self.heat = death_heatmap(db.get_death_points(level_id))
        self.board = build_leaderboard(db.get_completed_runs(level_id))
        self.total_deaths = sum(self.heat.values())
        self.overlay = self._render_heatmap()
        self.back_button = Button("Back", (config.WIDTH - PANEL_W // 2, config.HEIGHT - 35),
                                  size=(140, 40), font_size=26)

    # Shade each tile by how many deaths happened there.
    def _render_heatmap(self):
        surf = pygame.Surface((config.WIDTH, config.HEIGHT), pygame.SRCALPHA)
        if not self.heat:
            return surf
        peak = max(self.heat.values())
        for (c, r), count in self.heat.items():
            alpha = 60 + int(180 * count / peak)     # more deaths = more red
            surf.fill((255, 0, 0, alpha), (c * T, r * T, T, T))
        return surf

    def handle_event(self, event):
        if self.back_button.handle_event(event) or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
            self.manager.pop()

    def draw(self, surface):
        self.level.draw(surface)
        surface.blit(self.overlay, (0, 0))

        draw_text(surface, f"{self.level.name}  -  {self.total_deaths} deaths recorded",
                  28, config.DARK, ((config.WIDTH - PANEL_W) // 2, 24))

        panel = pygame.Surface((PANEL_W, config.HEIGHT), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 190))
        px = config.WIDTH - PANEL_W
        surface.blit(panel, (px, 0))

        cx = px + PANEL_W // 2
        draw_text(surface, "LEADERBOARD", 40, config.YELLOW, (cx, 40))
        if not self.board:
            draw_text(surface, "No finishes yet", 28, config.WHITE, (cx, 110))
        for i, run in enumerate(self.board, start=1):
            line = f"{i}. {run['username']}   {run['time_ms'] / 1000:.2f}s   {run['deaths']}d"
            color = config.YELLOW if i == 1 else config.WHITE
            draw_text(surface, line, 26, color, (cx, 70 + i * 34))
        self.back_button.draw(surface)
