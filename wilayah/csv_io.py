import csv
import os

from .config import CSV_FIELDS, LEVELS

LEGACY_FIELD_ALIASES = {
    "nama_bps": "nama_bpjs",
}


def csv_path(level, output_dir):
    return os.path.join(output_dir, f"{level}.csv")


def validate_csv_header(level, reader, path):
    if reader.fieldnames is None:
        raise ValueError(f"File CSV {path} tidak memiliki header")
    accepted_fields = set(CSV_FIELDS[level]) | set(LEGACY_FIELD_ALIASES.values())
    missing = [
        field
        for field in CSV_FIELDS[level]
        if field not in reader.fieldnames and LEGACY_FIELD_ALIASES.get(field) not in reader.fieldnames
    ]
    extra = [field for field in reader.fieldnames if field not in accepted_fields]
    if missing or extra:
        raise ValueError(
            f"Kolom {level}.csv tidak sesuai. "
            f"Expected {CSV_FIELDS[level]}, found {reader.fieldnames}."
        )


def normalize_csv_row(row):
    row = dict(row)
    for field, legacy_field in LEGACY_FIELD_ALIASES.items():
        if field not in row and legacy_field in row:
            row[field] = row.get(legacy_field, "")
        row.pop(legacy_field, None)
    return row


def read_existing_codes(output_dir):
    existing = {level: set() for level in LEVELS}
    for level in LEVELS:
        path = csv_path(level, output_dir)
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8", newline="") as csvfile:
            reader = csv.DictReader(csvfile)
            validate_csv_header(level, reader, path)
            for row in reader:
                existing[level].add(row.get("kode", ""))
    return existing


def read_existing_rows(output_dir):
    rows = {level: [] for level in LEVELS}
    for level in LEVELS:
        path = csv_path(level, output_dir)
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8", newline="") as csvfile:
            reader = csv.DictReader(csvfile)
            validate_csv_header(level, reader, path)
            rows[level].extend(normalize_csv_row(row) for row in reader)
    return rows


def child_codes_from_existing(level, parent, existing_rows):
    if level == "provinsi":
        return [row.get("kode", "") for row in existing_rows["provinsi"]]
    if level == "kabupaten":
        return [
            row.get("kode", "")
            for row in existing_rows["kabupaten"]
            if row.get("kode_provinsi", "") == parent
        ]
    if level == "kecamatan":
        return [
            row.get("kode", "")
            for row in existing_rows["kecamatan"]
            if row.get("kode_kab_kota", "") == parent
        ]
    if level == "desa":
        return [
            row.get("kode", "")
            for row in existing_rows["desa"]
            if row.get("kode_kecamatan", "") == parent
        ]
    return []


def open_selected_csv_writers(output_dir, selected_levels):
    writers = {}
    files = {}
    os.makedirs(output_dir, exist_ok=True)
    for level in selected_levels:
        path = csv_path(level, output_dir)
        file_exists = os.path.exists(path)
        csvfile = open(path, "a", encoding="utf-8", newline="")
        writer = csv.DictWriter(csvfile, fieldnames=CSV_FIELDS[level])
        if not file_exists:
            writer.writeheader()
        writers[level] = writer
        files[level] = csvfile
    return files, writers


def close_csv_files(files):
    for csvfile in files.values():
        csvfile.close()


def flush_csv_files(files):
    for csvfile in files.values():
        csvfile.flush()


def append_csv_row(level, row, writers, files):
    writers[level].writerow(row)
    files[level].flush()


def append_rows(level, rows, writers, files, existing_codes, existing_rows):
    if level not in writers:
        return 0

    added = 0
    for row in rows:
        if row["kode"] not in existing_codes[level]:
            append_csv_row(level, row, writers, files)
            existing_codes[level].add(row["kode"])
            existing_rows[level].append(row)
            added += 1
    skipped = len(rows) - added
    if rows:
        print(f"Menyimpan {level}: tambah={added} lewati_sudah_ada={skipped}")
    return added
