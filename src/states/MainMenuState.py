import pygame
import pygame_gui
from src.states.State import State
from src.states.PlayState import PlayState
class MainMenuState(State):
    def __init__(self, game,screen_size=(1024, 768)):
        super().__init__(game)
        self.manager = pygame_gui.UIManager(screen_size, 'game/assets/theme.json')
        self.buttons = self.create_buttons()
        background = pygame.image.load("game/assets/images/bg.png").convert()
        self.background = pygame.transform.scale(background, (screen_size[0], screen_size[1]))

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
        screen.blit(self.background, (0, 0))
        self.manager.draw_ui(screen)

    def create_buttons(self):
        center_screen = (1024//2,768//2)
        button_width = 200
        button_height = 50
        button_spacing = 20
        main_menu_buttons_names = ['New Game','Load Game','Exit']
        buttons=[]
        for i, text in enumerate(main_menu_buttons_names):
            rect = pygame.Rect(0, 0, button_width, button_height)
            rect.centerx = center_screen[0]
            rect.y = center_screen[1] + i * (button_height + button_spacing)

            button = pygame_gui.elements.UIButton(
                relative_rect=rect,
                text=text,
                manager=self.manager
            )
            buttons.append(button)
        return buttons


    