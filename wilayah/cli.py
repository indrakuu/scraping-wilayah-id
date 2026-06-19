import argparse
import json
import os
import sys

from .api import fetch_periods
from .config import DEFAULT_MAX_LEVEL, DEFAULT_RETRIES, DEFAULT_TIMEOUT, DEFAULT_WORKERS, LEVELS
from .csv_io import close_csv_files, open_selected_csv_writers, read_existing_codes, read_existing_rows
from .http_client import configure_http
from .menu import choose_period, choose_scrape_plan
from .progress import load_progress, progress_path, validate_completed_progress
from .rows import filter_rows_by_levels
from .scraper import collect_rows, process_csv_parallel, process_level
from .sql_writer import (
    default_output_path,
    default_split_sql_dir,
    rows_from_existing_csv,
    write_split_sql_output,
    write_sql_output,
)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Mengambil data wilayah Indonesia dari API BPS.",
        add_help=False,
    )
    parser._optionals.title = "opsi"
    parser.add_argument("-h", "--help", action="help", help="Tampilkan pesan bantuan ini lalu keluar.")
    parser.add_argument("--periode", help="Kode periode yang dipakai, contoh: 2025_2.2025. Jika kosong, pilih dari prompt atau pakai periode terbaru.")
    parser.add_argument("--level", choices=LEVELS, help="Hanya simpan output untuk level tertentu.")
    parser.add_argument("--max-level", choices=LEVELS, help="Level terdalam yang akan diambil. Default: desa.")
    parser.add_argument("--format", choices=["csv", "json", "sql"], default="csv", help="Format output.")
    parser.add_argument("--out-dir", default=".", help="Folder output CSV.")
    parser.add_argument("--output", help="Path file output untuk JSON/SQL, atau folder output saat --split-sql.")
    parser.add_argument("--resume", action="store_true", help="Melanjutkan dari CSV dan checkpoint yang sudah ada.")
    parser.add_argument("--from-csv", action="store_true", help="Membuat SQL dari CSV di --out-dir tanpa scraping ulang.")
    parser.add_argument("--split-sql", action="store_true", help="Membuat satu file SQL per level wilayah. --output menjadi folder tujuan.")
    parser.add_argument("--sql-dialect", choices=["mysql", "postgresql"], default="mysql", help="Dialect SQL untuk --format sql.")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, help="Batas waktu HTTP per request dalam detik.")
    parser.add_argument("--retries", type=int, default=DEFAULT_RETRIES, help="Jumlah retry saat request gagal.")
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS, help="Jumlah worker paralel untuk output CSV.")
    return parser.parse_args()


def effective_max_level(args):
    if args.level and args.max_level is None:
        max_level = args.level
    else:
        max_level = args.max_level or DEFAULT_MAX_LEVEL

    if args.level and LEVELS.index(args.level) > LEVELS.index(max_level):
        max_level = args.level
    return max_level


def write_sql_from_rows(args, rows, periode, periode_name, max_level, output_levels):
    if args.split_sql:
        output_dir = default_split_sql_dir(args.output)
        paths = write_split_sql_output(
            output_dir,
            periode,
            periode_name,
            max_level,
            rows,
            args.sql_dialect,
            args.level,
            output_levels,
        )
        print(f"Data SQL terpisah tersimpan ke {os.path.abspath(output_dir)}")
        for path in paths:
            print(f"  - {path}")
    else:
        output = default_output_path(args.output, args.format)
        write_sql_output(output, periode, periode_name, max_level, rows, args.sql_dialect, args.level, output_levels)
        print(f"Data SQL tersimpan ke {output}")


def handle_from_csv(args, max_level):
    try:
        rows = rows_from_existing_csv(args.out_dir, max_level)
    except Exception as exc:
        print(f"Error membaca data CSV: {exc}", file=sys.stderr)
        sys.exit(1)

    output_levels = [args.level] if args.level else LEVELS[: LEVELS.index(max_level) + 1]
    rows = filter_rows_by_levels(rows, output_levels)
    if args.split_sql:
        output_dir = default_split_sql_dir(args.output)
        paths = write_split_sql_output(
            output_dir,
            args.periode or "dari-csv",
            "dibuat dari CSV",
            args.level or max_level,
            rows,
            args.sql_dialect,
            args.level,
            output_levels,
        )
        print(f"Data SQL terpisah dari CSV tersimpan ke {os.path.abspath(output_dir)}")
        for path in paths:
            print(f"  - {path}")
    else:
        output = default_output_path(args.output, args.format)
        write_sql_output(output, args.periode or "dari-csv", "dibuat dari CSV", args.level or max_level, rows, args.sql_dialect, args.level, output_levels)
        print(f"Data SQL dari CSV tersimpan ke {output}")


def main():
    args = parse_args()
    max_level = effective_max_level(args)

    if args.workers < 1:
        print("--workers minimal 1.", file=sys.stderr)
        sys.exit(1)
    if args.from_csv and args.format != "sql":
        print("--from-csv hanya bisa dipakai bersama --format sql.", file=sys.stderr)
        sys.exit(1)

    configure_http(args.timeout, args.retries)

    if args.from_csv:
        handle_from_csv(args, max_level)
        return

    try:
        periods = fetch_periods()
    except Exception as exc:
        print(f"Error mengambil daftar periode: {exc}", file=sys.stderr)
        sys.exit(1)

    if not periods:
        print("API tidak mengembalikan data periode.", file=sys.stderr)
        sys.exit(1)

    selected_period = choose_period(periods, args.periode)
    periode_code = selected_period.get("kode")
    periode_name = selected_period.get("nama")
    scrape_plan = choose_scrape_plan(periode_code, max_level, args.level, args.from_csv)
    max_level = scrape_plan["max_level"]

    print(f"Menggunakan periode: {periode_code} ({periode_name})")
    if args.format == "csv":
        if args.resume:
            existing_codes = read_existing_codes(args.out_dir)
            existing_rows = read_existing_rows(args.out_dir)
            completed = load_progress(args.out_dir, periode_code, max_level)
            completed = validate_completed_progress(completed, existing_rows)
            if completed:
                print(f"Memuat {len(completed)} checkpoint selesai dari {progress_path(args.out_dir)}")
            else:
                print("Checkpoint progress yang cocok tidak ditemukan; baris CSV yang sudah ada tetap dicegah dari duplikasi.")
        else:
            existing_codes = {level: set() for level in LEVELS}
            existing_rows = {level: [] for level in LEVELS}
            completed = set()

        files, writers = open_selected_csv_writers(args.out_dir, scrape_plan["output_levels"])
        try:
            if args.workers > 1:
                print(f"Menggunakan {args.workers} worker paralel untuk scraping CSV.")
                process_csv_parallel(
                    periode_code,
                    scrape_plan["start_level"],
                    scrape_plan["parent"],
                    max_level,
                    writers,
                    files,
                    existing_codes,
                    existing_rows,
                    completed,
                    args.out_dir,
                    args.workers,
                )
            else:
                process_level(
                    scrape_plan["start_level"],
                    scrape_plan["parent"],
                    periode_code,
                    max_level,
                    writers,
                    files,
                    existing_codes,
                    completed,
                    args.out_dir,
                )
        except Exception as exc:
            close_csv_files(files)
            print(f"Error mengambil data wilayah: {exc}", file=sys.stderr)
            sys.exit(1)
        close_csv_files(files)
        print(f"File CSV tersimpan ke {os.path.abspath(args.out_dir)}")
    elif args.format == "json":
        try:
            rows = collect_rows(scrape_plan["start_level"], scrape_plan["parent"], periode_code, max_level=max_level)
            rows = filter_rows_by_levels(rows, scrape_plan["output_levels"])
        except Exception as exc:
            print(f"Error mengambil data wilayah: {exc}", file=sys.stderr)
            sys.exit(1)

        result = {
            "periode": periode_code,
            "periode_nama": periode_name,
            "level": args.level or ",".join(scrape_plan["output_levels"]),
            "data": rows,
        }
        output = default_output_path(args.output, args.format)
        with open(output, "w", encoding="utf-8") as jsonfile:
            json.dump(result, jsonfile, indent=2, ensure_ascii=False)
        print(f"Data wilayah tersimpan ke {output}")
    else:
        try:
            rows = collect_rows(scrape_plan["start_level"], scrape_plan["parent"], periode_code, max_level=max_level)
            rows = filter_rows_by_levels(rows, scrape_plan["output_levels"])
        except Exception as exc:
            print(f"Error mengambil data wilayah: {exc}", file=sys.stderr)
            sys.exit(1)

        write_sql_from_rows(args, rows, periode_code, periode_name, max_level, scrape_plan["output_levels"])
