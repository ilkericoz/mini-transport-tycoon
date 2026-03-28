import pygame_gui
import pygame
from src.core.game_state import PlaceRoadResult
from src.states.State import State
class PlayState(State):
    def __init__(self, game,screen_size=(1024, 768)):
        super().__init__(game)
        self._build_mode = False
        self.screen_size=screen_size
        self.manager = pygame_gui.UIManager(screen_size, 'game/assets/theme.json')
        self._create_buttons()

    def handle_event(self, event):
        self.manager.process_events(event)
        self.game._window.handle_event(event)
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.road_button:
                self.toggle_road_mode()
            
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self._build_mode:
                self.place_road(event.pos)


    def update(self, dt):
        self.game._window.handle_input()
        self.game._game_state.tick(dt)
        self.manager.update(dt)

    def render(self, screen):
        self.game._window.render()
        self.manager.draw_ui(screen)
        
    def _create_buttons(self):
        self.road_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(0, self.screen_size[1]-100, 150, 50),
            text="Build Road",
            manager=self.manager
        )

    def toggle_road_mode(self):
        self._build_mode = not self._build_mode
        if self._build_mode:
            self.road_button.select()
        else:
            self.road_button.unselect()
        print("Road mode ",self._build_mode)

    def place_road(self, mouse_pos):
        tile_x, tile_y = self.game._window.screen_to_tile(mouse_pos)

        result = self.game._game_state.place_road(tile_x, tile_y)

        if result == PlaceRoadResult.SUCCESS:
            print(f"Built road at {tile_x}, {tile_y}")

        elif result == PlaceRoadResult.INSUFFICIENT_FUNDS:
            print("Not enough money")

        elif result == PlaceRoadResult.TERRAIN_TOO_STEEP:
            print("Terrain too steep")

        elif result == PlaceRoadResult.TILE_OCCUPIED:
            print("Tile occupied")