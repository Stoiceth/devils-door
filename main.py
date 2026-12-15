import pygame

from db.database import Database
from game import config
from game.levels_seed import LEVELS
from game.scene import SceneManager, LoadingScene
from ui.profiles import ProfileScene
from pathlib import Path

ROOT = Path(__file__).resolve().parent


# ====================================================================
# Entry point - set up everything, then run the main loop
# Every screen in the game is a Scene on the manager's stack.
# ====================================================================
def main():
    # 1. Open (or create) the SQLite database.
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
    # 2. Start on the loading screen: it syncs story levels, then shows
    #    the profile selector.
    manager.push(LoadingScene(manager, sync_task, profile_factory, style="startup"))

    try:
        # 3. Main loop: handle input, update, draw - 60 times per second.
        while not manager.is_empty():
            # dt is clamped so one slow frame cannot teleport the player.
            dt = min(clock.tick(config.FPS) / 1000.0, config.MAX_DT)

            # Input goes to the scene on top of the stack (the visible one).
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

            # Only the top scene updates and draws; the ones below it wait.
            manager.current.update(dt)
            manager.current.draw(screen)
            pygame.display.flip()
    # Always release the database, audio and window - even on a crash.
    finally:
        manager.clear()
        db.close()
        pygame.quit()


if __name__ == "__main__":
    main()
