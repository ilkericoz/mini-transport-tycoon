import pygame
import pygame_gui
from State import State
from PlayState import PlayState
class MainMenuState(State):
    def __init__(self, game):
        super().__init__(game)
        self.manager = pygame_gui.UIManager((1024, 768))
        self.buttons = self.create_buttons()

    def handle_event(self, event):
        self.manager.process_events(event)

        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.buttons[0]:
                self.game.change_state(PlayState(self.game))
            elif event.ui_element == self.buttons[2]:
                print("exit")
                pygame.quit()
                exit()
    

    def update(self, dt):
        self.manager.update(dt)

    def render(self, screen):
        screen.fill((30, 30, 30))
        self.manager.draw_ui(screen)

    def create_buttons(self):
        center_screen = (1024//2,768//2)
        button_width = 200
        button_height = 50
        button_spacing = 20
        main_menu_buttons_names = ['New Game','Load Game','Exit']
        
        for i, text in enumerate(main_menu_buttons_names):
            rect = pygame.Rect(0, 0, button_width, button_height)
            rect.centerx = center_screen[0]
            rect.y = center_screen[1] + i * (button_height + button_spacing)

            button = pygame_gui.elements.UIButton(
                relative_rect=rect,
                text=text,
                manager=self.manager
            )
            self.buttons.append(button)


    