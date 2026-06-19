import json
import os

from .config import LEVELS, PROGRESS_FILENAME
from .csv_io import child_codes_from_existing


def validate_completed_progress(completed, existing_rows):
    valid = set()
    dropped = 0
    for key in completed:
        parts = key.split("|", 3)
        if len(parts) != 4:
            dropped += 1
            continue

        _, _, level, parent = parts
        if level not in LEVELS:
            dropped += 1
            continue

        if child_codes_from_existing(level, parent, existing_rows):
            valid.add(key)
        else:
            dropped += 1

    if dropped:
        print(f"Mengabaikan {dropped} checkpoint lama karena baris CSV yang cocok tidak ditemukan.")
    return valid


def progress_path(output_dir):
    return os.path.join(output_dir, PROGRESS_FILENAME)


def load_progress(output_dir, periode, max_level):
    path = progress_path(output_dir)
    if not os.path.exists(path):
        return set()

    with open(path, "r", encoding="utf-8") as progress_file:
        data = json.load(progress_file)

    if data.get("periode") != periode or data.get("max_level") != max_level:
        print(
            f"Mengabaikan file progress untuk periode={data.get('periode')} "
            f"max_level={data.get('max_level')}; saat ini periode={periode} max_level={max_level}."
        )
        return set()

    return set(data.get("completed", []))


def save_progress(output_dir, periode, max_level, completed):
    os.makedirs(output_dir, exist_ok=True)
    path = progress_path(output_dir)
    tmp_path = f"{path}.tmp"
    data = {
        "version": 1,
        "periode": periode,
        "max_level": max_level,
        "completed": sorted(completed),
    }
    with open(tmp_path, "w", encoding="utf-8") as progress_file:
        json.dump(data, progress_file, indent=2, ensure_ascii=False)
        progress_file.write("\n")
    os.replace(tmp_path, path)


def progress_key(periode, max_level, level, parent):
    return f"{periode}|{max_level}|{level}|{parent}"
