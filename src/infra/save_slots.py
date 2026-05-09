"""Helpers for managing named save slots on disk."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import re


SAVE_DIR = "saves"
SAVE_FILE_SUFFIXES = {".json", ".sqlite"}
NO_SAVES_MESSAGE = "No saves found"


@dataclass(frozen=True)
class SaveSlot:
    """Metadata for a single save file (name, path, and last-modified timestamp)."""

    name: str
    path: Path
    modified_at: datetime


def list_save_slots(save_dir: str = SAVE_DIR) -> list[SaveSlot]:
    """Return all save slots in save_dir sorted by last-modified (newest first)."""
    directory = Path(save_dir)
    if not directory.exists():
        return []

    save_slots: list[SaveSlot] = []
    for path in directory.iterdir():
        if not path.is_file() or path.suffix.lower() not in SAVE_FILE_SUFFIXES:
            continue
        save_slots.append(
            SaveSlot(
                name=path.stem,
                path=path,
                modified_at=datetime.fromtimestamp(path.stat().st_mtime),
            )
        )

    return sorted(
        save_slots,
        key=lambda slot: (slot.modified_at, slot.name.casefold()),
        reverse=True,
    )


def format_save_slot_label(save_slot: SaveSlot) -> str:
    """Return a human-readable label for the save slot including its timestamp."""
    timestamp = save_slot.modified_at.strftime("%Y-%m-%d %H:%M:%S")
    return f"{save_slot.name} | {timestamp}"


def sanitize_save_name(save_name: str) -> str:
    """Strip filesystem-unsafe characters and collapse whitespace in a save name."""
    cleaned_name = re.sub(r'[\\/:*?"<>|]+', " ", save_name).strip()
    return re.sub(r"\s+", " ", cleaned_name)


def build_save_path(save_name: str, save_dir: str = SAVE_DIR) -> Path:
    """Return the full Path for a save file given its display name."""
    cleaned_name = sanitize_save_name(save_name)
    if not cleaned_name:
        raise ValueError("Save name cannot be empty.")
    return Path(save_dir) / f"{cleaned_name}.sqlite"


def find_save_slot_by_name(save_name: str, save_slots: list[SaveSlot]) -> SaveSlot | None:
    """Look up a save slot by name (case-insensitive); return None if not found."""
    cleaned_name = sanitize_save_name(save_name)
    if not cleaned_name:
        return None

    for save_slot in save_slots:
        if save_slot.name.casefold() == cleaned_name.casefold():
            return save_slot
    return None
