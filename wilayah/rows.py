from .config import LEVELS


def build_row(level, item, parent_generic=""):
    row = {
        "kode": item.get("kode", ""),
        "nama": item.get("nama", ""),
        "kode_bps": item.get("kode_bps", ""),
        "nama_bps": item.get("nama_bps", item.get("nama_bpjs", "")),
        "kode_dagri": item.get("kode_dagri", ""),
        "nama_dagri": item.get("nama_dagri", ""),
    }
    if level == "kabupaten":
        row["kode_provinsi"] = parent_generic or ""
    elif level == "kecamatan":
        row["kode_kab_kota"] = parent_generic or ""
    elif level == "desa":
        row["kode_kecamatan"] = parent_generic or ""
    return row


def level_range(start_level, max_level):
    return LEVELS[LEVELS.index(start_level) : LEVELS.index(max_level) + 1]


def filter_rows_by_level(rows, selected_level):
    if not selected_level:
        return rows
    return [row for row in rows if row.get("level") == selected_level]


def filter_rows_by_levels(rows, output_levels):
    if not output_levels:
        return rows
    allowed = set(output_levels)
    return [row for row in rows if row.get("level") in allowed]
