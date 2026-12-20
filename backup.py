"""Ekspor/impor backup JSON (tanpa Kivy)."""
import glob
import json
import os
from datetime import datetime


class BackupError(Exception):
    """Kesalahan baca/tulis berkas backup."""


def export_json(repo, folder, now=None):
    now = now or datetime.now()
    try:
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"backup_{now:%Y%m%d_%H%M%S}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(repo.export_data(), f, ensure_ascii=False, indent=2)
    except OSError as exc:
        raise BackupError(f"Gagal menulis backup: {exc}") from exc
    return path


def latest_backup(folder):
    files = sorted(glob.glob(os.path.join(folder, "backup_*.json")))
    return files[-1] if files else None


def import_json(repo, path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        raise BackupError(f"Gagal membaca backup: {exc}") from exc
    return repo.import_data(data)
