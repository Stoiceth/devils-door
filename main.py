import pygame

from db.database import Database
from game import config
from game.levels_seed import LEVELS
from game.scene import SceneManager, LoadingScene
from ui.profiles import ProfileScene
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    db = Database(config.DB_PATH)

    pygame.init()
    pygame.mixer.init()
    screen = pygame.display.set_mode(
        (config.WIDTH, config.HEIGHT), pygame.SCALED | pygame.FULLSCREEN)
    pygame.display.set_caption(config.TITLE)
    clock = pygame.time.Clock()

    manager = SceneManager(db)

    # Start with a loading screen that syncs the database
    sync_task = lambda: db.sync_official_levels(LEVELS)
    profile_factory = lambda m: ProfileScene(m)
    manager.push(LoadingScene(manager, sync_task, profile_factory, style="startup"))

    try:
        while not manager.is_empty():
            dt = min(clock.tick(config.FPS) / 1000.0, config.MAX_DT)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                    continue
                if manager.is_empty():
                    break
                manager.current.handle_event(event)

            if manager.is_empty():
                break

            manager.current.update(dt)
            manager.current.draw(screen)
            pygame.display.flip()
    finally:
        manager.clear()
        db.close()
        pygame.quit()


if __name__ == "__main__":
    main()