import pygame_gui
import pygame
from src.core.game_state import PlaceRoadResult
from src.ui.map_renderer import MapRenderer
from src.states.State import State
from src.ui.game_mode import GameMode
class PlayState(State):
    def __init__(self, game,screen_size=(1024, 768)):
        super().__init__(game)
        # self._build_mode = False
        self.screen_size=screen_size
        # self.manager = pygame_gui.UIManager(screen_size, 'game/assets/theme.json')
        # self._create_buttons()
        self._hover_tile = None
        # self._feedback_label = None
        # self._feedback_timer = 0.0

    def handle_event(self, event):
        self.game._window.handle_event(event)

        mode = self.game._window.mode
        if event.type == pygame.MOUSEMOTION:
            if mode == GameMode.ROAD_BUILD:
                self._hover_tile = self.game._window.screen_to_tile(event.pos)
            else:
                self._hover_tile = None

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.game._window._ui_manager.get_hovering_any_element():
                return
            if event.button == 1 and self._hover_tile:
                if mode == GameMode.ROAD_BUILD:
                    self.place_road(event.pos)


    def update(self, dt):
        self.game._window.handle_input()
        self.game._game_state.tick(dt)
        self.game._window.update(dt)
        # if self._feedback_label:
        #     self._feedback_timer -= dt
        #     if self._feedback_timer <=0:
        #         self._feedback_label.kill()
        #         self._feedback_label = None

    def render(self, screen):
        self.game._window.render()
        mode = self.game._window.mode
        if mode == GameMode.ROAD_BUILD and self._hover_tile:
            tile_x, tile_y = self._hover_tile
            ts = MapRenderer.TILE_SIZE
            cam_x, cam_y = self.game._window._camera.get_offset()
            sx = tile_x * ts - cam_x
            sy = tile_y * ts - cam_y
            tile = self.game._map.get_tile(tile_x, tile_y)
            if self.game._terrain.can_build(tile):
                color = (255, 255, 0, 100)
            else:
                color = (255, 0, 0, 100)
            hover_surf = pygame.Surface((ts, ts), pygame.SRCALPHA)
            hover_surf.fill(color)
            screen.blit(hover_surf, (sx, sy))
        # self.manager.draw_ui(screen)
        
    # def _create_buttons(self):
    #     self.road_button = pygame_gui.elements.UIButton(
    #         relative_rect=pygame.Rect(0, self.screen_size[1]-100, 150, 50),
    #         text="Build Road",
    #         manager=self.manager
    #     )

    # def toggle_road_mode(self):
    #     self._build_mode = not self._build_mode
    #     if self._build_mode:
    #         self.road_button.select()
    #     else:
    #         self.road_button.unselect()
    #     print("Road mode ",self._build_mode)

    # def show_feedback_label(self, text,duration=2.0):
    #     if self._feedback_label:
    #         self._feedback_label.kill()
    #     rect = pygame.Rect(self.screen_size[0]//2-150,self.screen_size[1]//2,300,40)
    #     self._feedback_label = pygame_gui.elements.UILabel(relative_rect=rect,text=text, manager=self.manager)
    #     self._feedback_timer=duration

    def place_road(self, mouse_pos):
        tile_x, tile_y = self.game._window.screen_to_tile(mouse_pos)
        tile = self.game._map.get_tile(tile_x, tile_y)
        if not tile:
            return
        if self.game._terrain.can_build(tile):
            result = self.game._game_state.place_road(tile_x, tile_y)

            if result == PlaceRoadResult.SUCCESS:
                print(f"Built road at {tile_x}, {tile_y}")
                # self.game._window.show_feedback_label(f"Built road at {tile_x}, {tile_y}")

            elif result == PlaceRoadResult.INSUFFICIENT_FUNDS:
                self.game._window.show_feedback_label("Not enough money")

            elif result == PlaceRoadResult.TERRAIN_TOO_STEEP:
                self.game._window.show_feedback_label("Terrain too steep")

            elif result == PlaceRoadResult.TILE_OCCUPIED:
                self.game._window.show_feedback_label("Tile occupied")