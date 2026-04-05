import os
import pygame
import pygame_gui
from src.states.State import State
SAVE_DIR = "saves"
SAVE_FILE = "savegame.json"

class LoadGameState(State):
    def __init__(self, game, screen_size=(1024, 768)):
        super().__init__(game)
        self.screen_size = screen_size
        self.manager = pygame_gui.UIManager(screen_size, 'game/assets/theme.json')
        self.save_list = None
        self.load_button = None
        self.back_button = None
        self.selected_index = 0
        self._build_ui()

    def handle_event(self, event):
        self.manager.process_events(event)

        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.back_button:
                from src.states.MainMenuState import MainMenuState
                self.game.change_state(MainMenuState(self.game))

            elif event.ui_element == self.load_button:
                filepath = os.path.join(SAVE_DIR, SAVE_FILE)
                if os.path.exists(filepath) and self.save_list.get_single_selection() != "No saves found":
                    self.game.load_game(filepath)

    def update(self, dt):
        self.manager.update(dt)

    def render(self, screen):
        screen.fill((30, 30, 30))
        font = pygame.font.Font(None, 64)
        title = font.render("Load Game", True, (255, 255, 255))
        screen.blit(title, (self.screen_size[0] // 2 - 150, 50))
        self.manager.draw_ui(screen)
    
    def _build_ui(self):
        width, height = self.screen_size
        saves = []
        filepath = os.path.join(SAVE_DIR, SAVE_FILE)
        if os.path.exists(filepath):
            saves.append("Save Slot 1")
        else:
            saves.append("No saves found")

        self.save_list = pygame_gui.elements.UISelectionList(
            relative_rect=pygame.Rect(width//2 - 150, 150, 300, 100),
            item_list=saves,
            manager=self.manager)
        self.back_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(width//2 - 150, 270, 140, 50),
            text="Back to main menu",
            manager=self.manager
        )

        self.load_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(width//2 + 10, 270, 140, 50),
            text="Load",
            manager=self.manager
        )