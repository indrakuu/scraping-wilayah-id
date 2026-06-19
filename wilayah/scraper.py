from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

from .api import fetch_level_data
from .config import LEVELS
from .csv_io import append_csv_row, append_rows, child_codes_from_existing, flush_csv_files
from .progress import progress_key, save_progress
from .rows import build_row


def process_level(level, parent, periode, max_level, writers, files, existing_codes, completed, output_dir):
    key = progress_key(periode, max_level, level, parent)
    if key in completed:
        print(f"Melewati {level} yang sudah selesai: parent={parent}")
        return

    items = fetch_level_data(level, parent, periode)
    for item in items:
        row = build_row(level, item, parent if level != "provinsi" else "")
        if level in writers and row["kode"] not in existing_codes[level]:
            append_csv_row(level, row, writers, files)
            existing_codes[level].add(row["kode"])
        if LEVELS.index(level) < LEVELS.index(max_level):
            next_level = LEVELS[LEVELS.index(level) + 1]
            process_level(next_level, item["kode"], periode, max_level, writers, files, existing_codes, completed, output_dir)

    flush_csv_files(files)
    completed.add(key)
    save_progress(output_dir, periode, max_level, completed)


def fetch_level_task(level, parent, periode, max_level):
    items = fetch_level_data(level, parent, periode)
    rows = [build_row(level, item, parent if level != "provinsi" else "") for item in items]

    next_level = None
    next_parents = []
    if LEVELS.index(level) < LEVELS.index(max_level):
        next_level = LEVELS[LEVELS.index(level) + 1]
        next_parents = [item["kode"] for item in items]

    return {
        "level": level,
        "parent": parent,
        "rows": rows,
        "next_level": next_level,
        "next_parents": next_parents,
    }


def process_csv_parallel(
    periode,
    start_level,
    start_parent,
    max_level,
    writers,
    files,
    existing_codes,
    existing_rows,
    completed,
    output_dir,
    workers,
):
    futures = {}
    submitted = set()

    def submit_or_skip(executor, level, parent):
        task_key = progress_key(periode, max_level, level, parent)
        if task_key in submitted:
            return
        submitted.add(task_key)

        if task_key in completed:
            print(f"Melewati fetch {level} yang sudah selesai: parent={parent}")
            if LEVELS.index(level) < LEVELS.index(max_level):
                next_level = LEVELS[LEVELS.index(level) + 1]
                for next_parent in child_codes_from_existing(level, parent, existing_rows):
                    if next_parent:
                        submit_or_skip(executor, next_level, next_parent)
            return

        future = executor.submit(fetch_level_task, level, parent, periode, max_level)
        futures[future] = task_key

    with ThreadPoolExecutor(max_workers=workers) as executor:
        submit_or_skip(executor, start_level, start_parent)

        while futures:
            done, _ = wait(futures, return_when=FIRST_COMPLETED)
            for future in done:
                task_key = futures.pop(future)
                result = future.result()
                level = result["level"]

                append_rows(level, result["rows"], writers, files, existing_codes, existing_rows)
                flush_csv_files(files)
                completed.add(task_key)
                save_progress(output_dir, periode, max_level, completed)

                next_level = result["next_level"]
                if next_level:
                    for next_parent in result["next_parents"]:
                        submit_or_skip(executor, next_level, next_parent)


def collect_rows(level, parent, periode, max_level=None):
    rows = []
    current_index = LEVELS.index(level)
    if max_level is not None and current_index > LEVELS.index(max_level):
        return rows

    items = fetch_level_data(level, parent, periode)
    for item in items:
        row = build_row(level, item, parent if level != "provinsi" else "")
        row["level"] = level
        rows.append(row)

    if max_level is not None and current_index >= LEVELS.index(max_level):
        return rows

    next_level = LEVELS[current_index + 1] if current_index + 1 < len(LEVELS) else None
    if next_level:
        for item in items:
            rows.extend(collect_rows(next_level, item["kode"], periode, max_level=max_level))

    return rows
