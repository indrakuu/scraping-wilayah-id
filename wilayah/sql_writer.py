import os

from .config import CSV_FIELDS, LEVELS
from .csv_io import read_existing_rows

MYSQL_CREATE_TABLES = {
    "provinsi": """
CREATE TABLE IF NOT EXISTS `provinsi` (
  `kode` VARCHAR(32) NOT NULL,
  `nama` VARCHAR(255) NOT NULL,
  `kode_bps` VARCHAR(32) NOT NULL,
  `nama_bps` VARCHAR(255) NOT NULL,
  `kode_dagri` VARCHAR(32) NOT NULL,
  `nama_dagri` VARCHAR(255) NOT NULL,
  PRIMARY KEY (`kode`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
""".strip(),
    "kabupaten": """
CREATE TABLE IF NOT EXISTS `kabupaten` (
  `kode` VARCHAR(32) NOT NULL,
  `nama` VARCHAR(255) NOT NULL,
  `kode_provinsi` VARCHAR(32) NOT NULL,
  `kode_bps` VARCHAR(32) NOT NULL,
  `nama_bps` VARCHAR(255) NOT NULL,
  `kode_dagri` VARCHAR(32) NOT NULL,
  `nama_dagri` VARCHAR(255) NOT NULL,
  PRIMARY KEY (`kode`),
  KEY `idx_kabupaten_kode_provinsi` (`kode_provinsi`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
""".strip(),
    "kecamatan": """
CREATE TABLE IF NOT EXISTS `kecamatan` (
  `kode` VARCHAR(32) NOT NULL,
  `nama` VARCHAR(255) NOT NULL,
  `kode_kab_kota` VARCHAR(32) NOT NULL,
  `kode_bps` VARCHAR(32) NOT NULL,
  `nama_bps` VARCHAR(255) NOT NULL,
  `kode_dagri` VARCHAR(32) NOT NULL,
  `nama_dagri` VARCHAR(255) NOT NULL,
  PRIMARY KEY (`kode`),
  KEY `idx_kecamatan_kode_kab_kota` (`kode_kab_kota`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
""".strip(),
    "desa": """
CREATE TABLE IF NOT EXISTS `desa` (
  `kode` VARCHAR(32) NOT NULL,
  `nama` VARCHAR(255) NOT NULL,
  `kode_kecamatan` VARCHAR(32) NOT NULL,
  `kode_bps` VARCHAR(32) NOT NULL,
  `nama_bps` VARCHAR(255) NOT NULL,
  `kode_dagri` VARCHAR(32) NOT NULL,
  `nama_dagri` VARCHAR(255) NOT NULL,
  PRIMARY KEY (`kode`),
  KEY `idx_desa_kode_kecamatan` (`kode_kecamatan`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
""".strip(),
}

POSTGRESQL_CREATE_TABLES = {
    "provinsi": """
CREATE TABLE IF NOT EXISTS "provinsi" (
  "kode" VARCHAR(32) NOT NULL,
  "nama" VARCHAR(255) NOT NULL,
  "kode_bps" VARCHAR(32) NOT NULL,
  "nama_bps" VARCHAR(255) NOT NULL,
  "kode_dagri" VARCHAR(32) NOT NULL,
  "nama_dagri" VARCHAR(255) NOT NULL,
  PRIMARY KEY ("kode")
);
""".strip(),
    "kabupaten": """
CREATE TABLE IF NOT EXISTS "kabupaten" (
  "kode" VARCHAR(32) NOT NULL,
  "nama" VARCHAR(255) NOT NULL,
  "kode_provinsi" VARCHAR(32) NOT NULL,
  "kode_bps" VARCHAR(32) NOT NULL,
  "nama_bps" VARCHAR(255) NOT NULL,
  "kode_dagri" VARCHAR(32) NOT NULL,
  "nama_dagri" VARCHAR(255) NOT NULL,
  PRIMARY KEY ("kode")
);
CREATE INDEX IF NOT EXISTS "idx_kabupaten_kode_provinsi" ON "kabupaten" ("kode_provinsi");
""".strip(),
    "kecamatan": """
CREATE TABLE IF NOT EXISTS "kecamatan" (
  "kode" VARCHAR(32) NOT NULL,
  "nama" VARCHAR(255) NOT NULL,
  "kode_kab_kota" VARCHAR(32) NOT NULL,
  "kode_bps" VARCHAR(32) NOT NULL,
  "nama_bps" VARCHAR(255) NOT NULL,
  "kode_dagri" VARCHAR(32) NOT NULL,
  "nama_dagri" VARCHAR(255) NOT NULL,
  PRIMARY KEY ("kode")
);
CREATE INDEX IF NOT EXISTS "idx_kecamatan_kode_kab_kota" ON "kecamatan" ("kode_kab_kota");
""".strip(),
    "desa": """
CREATE TABLE IF NOT EXISTS "desa" (
  "kode" VARCHAR(32) NOT NULL,
  "nama" VARCHAR(255) NOT NULL,
  "kode_kecamatan" VARCHAR(32) NOT NULL,
  "kode_bps" VARCHAR(32) NOT NULL,
  "nama_bps" VARCHAR(255) NOT NULL,
  "kode_dagri" VARCHAR(32) NOT NULL,
  "nama_dagri" VARCHAR(255) NOT NULL,
  PRIMARY KEY ("kode")
);
CREATE INDEX IF NOT EXISTS "idx_desa_kode_kecamatan" ON "desa" ("kode_kecamatan");
""".strip(),
}

SQL_CREATE_TABLES = {"mysql": MYSQL_CREATE_TABLES, "postgresql": POSTGRESQL_CREATE_TABLES}


def sql_literal(value):
    if value is None:
        return "NULL"
    return "'" + str(value).replace("'", "''") + "'"


def quote_identifier(name, dialect):
    if dialect == "postgresql":
        return f'"{name}"'
    return f"`{name}`"


def write_sql_inserts(sqlfile, level, rows, dialect, batch_size=500):
    if not rows:
        return

    fields = CSV_FIELDS[level]
    table = quote_identifier(level, dialect)
    columns = ", ".join(quote_identifier(field, dialect) for field in fields)
    for index in range(0, len(rows), batch_size):
        batch = rows[index : index + batch_size]
        values = []
        for row in batch:
            row_values = ", ".join(sql_literal(row.get(field, "")) for field in fields)
            values.append(f"({row_values})")
        if dialect == "postgresql":
            sqlfile.write(f"INSERT INTO {table} ({columns}) VALUES\n")
        else:
            sqlfile.write(f"INSERT IGNORE INTO {table} ({columns}) VALUES\n")
        sqlfile.write(",\n".join(values))
        if dialect == "postgresql":
            sqlfile.write('\nON CONFLICT ("kode") DO NOTHING')
        sqlfile.write(";\n\n")


def sql_output_levels(max_level, selected_level=None, output_levels=None):
    if output_levels:
        return output_levels
    if selected_level:
        return [selected_level]
    return LEVELS[: LEVELS.index(max_level) + 1]


def write_sql_output(output, periode, periode_name, max_level, rows, dialect, selected_level=None, output_levels=None):
    grouped = {level: [] for level in LEVELS}
    for row in rows:
        grouped[row["level"]].append(row)

    included_levels = sql_output_levels(max_level, selected_level, output_levels)
    with open(output, "w", encoding="utf-8", newline="\n") as sqlfile:
        sqlfile.write("-- Data wilayah Indonesia dari API BPS\n")
        sqlfile.write(f"-- Periode: {periode} ({periode_name})\n\n")
        if dialect == "postgresql":
            sqlfile.write("SET client_encoding = 'UTF8';\n\n")
        else:
            sqlfile.write("SET NAMES utf8mb4;\n")
            sqlfile.write("SET FOREIGN_KEY_CHECKS = 0;\n\n")

        for level in included_levels:
            sqlfile.write(SQL_CREATE_TABLES[dialect][level])
            sqlfile.write("\n\n")

        for level in included_levels:
            write_sql_inserts(sqlfile, level, grouped[level], dialect)

        if dialect != "postgresql":
            sqlfile.write("SET FOREIGN_KEY_CHECKS = 1;\n")


def write_sql_level_output(output, periode, periode_name, level, rows, dialect):
    with open(output, "w", encoding="utf-8", newline="\n") as sqlfile:
        sqlfile.write("-- Data wilayah Indonesia dari API BPS\n")
        sqlfile.write(f"-- Periode: {periode} ({periode_name})\n")
        sqlfile.write(f"-- Level: {level}\n\n")
        if dialect == "postgresql":
            sqlfile.write("SET client_encoding = 'UTF8';\n\n")
        else:
            sqlfile.write("SET NAMES utf8mb4;\n\n")
        sqlfile.write(SQL_CREATE_TABLES[dialect][level])
        sqlfile.write("\n\n")
        write_sql_inserts(sqlfile, level, rows, dialect)


def write_split_sql_output(output_dir, periode, periode_name, max_level, rows, dialect, selected_level=None, output_levels=None):
    grouped = {level: [] for level in LEVELS}
    for row in rows:
        grouped[row["level"]].append(row)

    os.makedirs(output_dir, exist_ok=True)
    paths = []
    for level in sql_output_levels(max_level, selected_level, output_levels):
        path = os.path.join(output_dir, f"{level}.sql")
        write_sql_level_output(path, periode, periode_name, level, grouped[level], dialect)
        paths.append(path)
    return paths


def rows_from_existing_csv(output_dir, max_level):
    existing_rows = read_existing_rows(output_dir)
    rows = []
    for level in LEVELS[: LEVELS.index(max_level) + 1]:
        for row in existing_rows[level]:
            row = dict(row)
            row["level"] = level
            rows.append(row)
    return rows


def default_output_path(output, output_format):
    if output:
        return output
    if output_format == "json":
        return "wilayah.json"
    if output_format == "sql":
        return "wilayah.sql"
    return output


def default_split_sql_dir(output):
    return output or "sql_output"
