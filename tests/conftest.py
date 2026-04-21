"""Shared test fixtures."""

import os
import pygame
import pytest


@pytest.fixture(autouse=True, scope="session")
def _init_pygame():
    """Initialize pygame display once for all tests that need sprite loading."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    pygame.display.set_mode((1, 1))
    yield
    pygame.quit()
