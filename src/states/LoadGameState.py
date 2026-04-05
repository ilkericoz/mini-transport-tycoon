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
        background = pygame.image.load("game/assets/images/bg.png").convert()
        self.background = pygame.transform.scale(background, (screen_size[0], screen_size[1]))
        self._bg_scaled = None
        self._bg_size = (0, 0)

    def handle_event(self, event):
        self.manager.process_events(event)
        if event.type == pygame_gui.UI_SELECTION_LIST_NEW_SELECTION:
            if event.ui_element == self.save_list:
                selection = self.save_list.get_single_selection()
                if selection and "(Empty)" not in selection:
                    self.load_button.enable()
                else:
                    self.load_button.disable()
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
        current_size = screen.get_size()
        if self._bg_scaled is None or current_size != self._bg_size:
            self._bg_scaled = pygame.transform.scale(self.background, current_size)
            self._bg_size = current_size
        screen.blit(self._bg_scaled, (0, 0))
        self._update_layout(screen)
        font = pygame.font.Font(None, 64)
        title = font.render("Load Game", True, (255, 255, 255))
        title_rect = title.get_rect(center=(current_size[0] // 2, 200))
        screen.blit(title, title_rect)
        self.manager.draw_ui(screen)
    
    def _build_ui(self):
        center_x, center_y = self.screen_size[0] // 2, self.screen_size[1]//2
        saves = []
        filepath = os.path.join(SAVE_DIR, SAVE_FILE)
        if os.path.exists(filepath):
            saves.append("Save Slot 1")
        else:
            saves.append("No saves found")

        self.save_list = pygame_gui.elements.UISelectionList(
            relative_rect=pygame.Rect(0, 0, 300, 100),
            item_list=saves,
            manager=self.manager)
        self.save_list.set_relative_position((center_x - 300 // 2, center_y - 100))

        self.back_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(0, 0, 140, 50),
            text="Back to main menu",
            manager=self.manager
        )
        self.back_button.set_relative_position((center_x - 140 - 20 // 2, center_y + 20))

        self.load_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(0, 0, 140, 50),
            text="Load",
            manager=self.manager
        )
        self.load_button.set_relative_position((center_x + 20 // 2, center_y + 20))
        self.save_list.selected_item = None
        self.load_button.disable()
    
    def _update_layout(self, screen):
        width, height = screen.get_size()

        center_x = width // 2
        center_y = height // 2

        list_width, list_height = 300, 100
        btn_w, btn_h = 140, 50
        spacing = 20

        # Save list (above buttons)
        self.save_list.set_relative_position((
            center_x - list_width // 2,
            center_y - list_height - spacing
        ))

        # Buttons (same row, like a split layout)
        self.back_button.set_relative_position((
            center_x - btn_w - spacing // 2,
            center_y
        ))

        self.load_button.set_relative_position((
            center_x + spacing // 2,
            center_y
        ))