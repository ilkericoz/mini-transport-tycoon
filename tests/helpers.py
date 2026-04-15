"""Shared test helpers."""

from unittest.mock import MagicMock


def make_mock_surface():
    """Return a MagicMock that quacks like a pygame Surface.

    Suitable for patching ``src.ui.Sprite.pygame.image.load``.
    """
    surf = MagicMock()
    surf.get_size.return_value = (256, 256)
    surf.convert_alpha.return_value = surf
    sub = MagicMock()
    sub.get_height.return_value = 32
    sub.get_width.return_value = 32
    surf.subsurface.return_value = sub
    return surf
