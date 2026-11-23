import pygame


class Button:
    def __init__(self, x, y, w, h, text):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.clicked = False

    def draw(self, surface):
        action = False
        mouse_pos = pygame.mouse.get_pos()
        mouse_pressed = pygame.mouse.get_pressed()[0]

        color = (70, 70, 70)
        if self.rect.collidepoint(mouse_pos):
            color = (120, 120, 120)
            if mouse_pressed and not self.clicked:
                action  = True
                self.clicked = True

        if not mouse_pressed:
            self.clicked = False

        pygame.draw.rect(surface, color, self.rect, border_radius=10)

        font = pygame.font.SysFont(None, 30)
        text_surf = font.render(self.text, True, (255, 255, 255))
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)

        return action