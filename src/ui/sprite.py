import pygame

class Sprite:
    """Sprite sheet loader that slices a PNG into a 2-D grid of frames."""

    def __init__(self, filename, frame_width, frame_height):
        """Load filename and cut it into frame_width × frame_height cells."""
        sheet = pygame.image.load(filename).convert_alpha()

        self._frames = []

        sheet_width, sheet_height = sheet.get_size()

        self._cols = sheet_width // frame_width
        self._rows = sheet_height // frame_height
        # sprite sheet looks like [[sprite0, sprite1...,sprite 0n ]
        #                          [sprite10, sprite11...,sprite1n]]
        # matrix. for example "road_spritesheet" has roads for all directions
        for row in range(self._rows):

            row_frames = []

            for col in range(self._cols):

                frame = sheet.subsurface(
                    (col * frame_width, row * frame_height, frame_width, frame_height)
                )

                row_frames.append(frame)

            self._frames.append(row_frames)

    def get(self, row, col):
        """Return the sprite surface at (row, col), clamped to valid indices."""
        row = max(0, min(row, self._rows - 1))
        col = max(0, min(col, self._cols - 1))
        return self._frames[row][col]
