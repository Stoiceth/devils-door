import pygame

from game import config
from game.scene import SceneManager
from ui.menu import MenuScene


def main():
    pygame.init()
    screen = pygame.display.set_mode((config.WIDTH, config.HEIGHT))
    pygame.display.set_caption(config.TITLE)
    clock = pygame.time.Clock()

    manager = SceneManager()
    manager.push(MenuScene(manager))

    try:
        while not manager.is_empty():
            dt = min(clock.tick(config.FPS) / 1000.0, config.MAX_DT)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                if manager.is_empty():
                    break
                manager.current.handle_event(event)

            if manager.is_empty():
                break

            manager.current.update(dt)
            manager.current.draw(screen)
            pygame.display.flip()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()