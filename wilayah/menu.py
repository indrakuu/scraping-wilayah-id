import os
import re
import sys

from .api import fetch_level_data
from .config import LEVELS
from .rows import level_range


def periode_sort_key(period):
    text = f"{period.get('kode', '')} {period.get('nama', '')}"
    numbers = [int(value) for value in re.findall(r"\d+", text)]
    return tuple(numbers)


def sorted_periods_latest_first(periods):
    return sorted(periods, key=periode_sort_key, reverse=True)


def read_key():
    if os.name == "nt":
        import msvcrt

        key = msvcrt.getwch()
        if key in ("\x00", "\xe0"):
            key += msvcrt.getwch()
        return key

    import termios
    import tty

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        key = sys.stdin.read(1)
        if key == "\x1b":
            key += sys.stdin.read(2)
        return key
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def select_menu(title, options):
    if not options:
        raise ValueError("Tidak ada pilihan yang tersedia.")

    if not sys.stdin.isatty():
        return options[0][1]

    selected = 0
    while True:
        print(f"\n{title}")
        print("Gunakan panah atas/bawah lalu Enter, atau ketik nomor pilihan.")
        for index, (label, _) in enumerate(options, start=1):
            marker = ">" if index - 1 == selected else " "
            print(f"{marker} {index}. {label}")

        key = read_key()
        if key in ("\r", "\n"):
            print()
            return options[selected][1]
        if key in ("\x00H", "\xe0H", "\x1b[A"):
            selected = (selected - 1) % len(options)
        elif key in ("\x00P", "\xe0P", "\x1b[B"):
            selected = (selected + 1) % len(options)
        elif key.isdigit():
            number = key
            print(key, end="", flush=True)
            while True:
                next_key = read_key()
                if next_key in ("\r", "\n"):
                    break
                if next_key.isdigit():
                    number += next_key
                    print(next_key, end="", flush=True)
            print()
            index = int(number)
            if 1 <= index <= len(options):
                return options[index - 1][1]
            print(f"Pilihan nomor {number} tidak tersedia.")
        else:
            print("Tombol tidak dikenali. Gunakan panah, Enter, atau angka.")


def choose_period(periods, periode_arg):
    sorted_periods = sorted_periods_latest_first(periods)
    latest = sorted_periods[0]

    def print_available_periods():
        print("Daftar periode yang tersedia:")
        for index, period in enumerate(sorted_periods, start=1):
            marker = " (terbaru)" if period == latest else ""
            print(f"  {index}. {period.get('kode')} : {period.get('nama')}{marker}")

    if periode_arg:
        selected = next((p for p in periods if p.get("kode") == periode_arg), None)
        if selected is None:
            print(f"Periode '{periode_arg}' tidak tersedia.", file=sys.stderr)
            print_available_periods()
            print("Gunakan salah satu kode periode di atas, atau kosongkan --periode untuk memilih dari prompt.", file=sys.stderr)
            sys.exit(1)
        return selected

    if not sys.stdin.isatty():
        return latest

    print_available_periods()
    choice = input(f"Pilih periode [1-{len(sorted_periods)}], atau tekan Enter untuk periode terbaru: ").strip()
    if not choice:
        return latest

    if choice.isdigit():
        selected_index = int(choice)
        if 1 <= selected_index <= len(sorted_periods):
            return sorted_periods[selected_index - 1]

    selected = next((p for p in sorted_periods if p.get("kode") == choice), None)
    if selected is not None:
        return selected

    print(f"Pilihan periode '{choice}' tidak valid.", file=sys.stderr)
    print_available_periods()
    sys.exit(1)


def item_label(item):
    return f"{item.get('kode', '')} - {item.get('nama', '')}"


def choose_item(level, parent, periode, title):
    items = fetch_level_data(level, parent, periode)
    if not items:
        print(f"Tidak ada data {level} untuk parent={parent}.", file=sys.stderr)
        sys.exit(1)
    return select_menu(title, [(item_label(item), item) for item in items])


def default_scrape_plan(periode, max_level):
    return {
        "start_level": "provinsi",
        "parent": periode,
        "max_level": max_level,
        "output_levels": LEVELS[: LEVELS.index(max_level) + 1],
    }


def choose_scrape_plan(periode, max_level, level_arg, from_csv):
    if level_arg:
        effective_max_level = max_level
        if LEVELS.index(level_arg) > LEVELS.index(effective_max_level):
            effective_max_level = level_arg
        return {
            "start_level": "provinsi",
            "parent": periode,
            "max_level": effective_max_level,
            "output_levels": [level_arg],
        }

    if from_csv or not sys.stdin.isatty():
        return default_scrape_plan(periode, max_level)

    scope = select_menu(
        "Mau scraping apa?",
        [
            ("Provinsi saja", "provinsi"),
            ("Kabupaten/Kota pada provinsi tertentu", "kabupaten"),
            ("Kecamatan pada kabupaten/kota tertentu", "kecamatan"),
            ("Desa/Kelurahan pada kecamatan tertentu", "desa"),
            ("Semua provinsi sampai desa", "semua"),
        ],
    )

    if scope == "semua":
        return default_scrape_plan(periode, "desa")
    if scope == "provinsi":
        return {
            "start_level": "provinsi",
            "parent": periode,
            "max_level": "provinsi",
            "output_levels": ["provinsi"],
        }

    province = choose_item("provinsi", periode, periode, "Pilih provinsi:")
    if scope == "kabupaten":
        max_choice = select_menu(
            "Ambil sampai level mana?",
            [
                ("Kabupaten/Kota saja", "kabupaten"),
                ("Sampai kecamatan", "kecamatan"),
                ("Sampai desa/kelurahan", "desa"),
            ],
        )
        return {
            "start_level": "kabupaten",
            "parent": province["kode"],
            "max_level": max_choice,
            "output_levels": level_range("kabupaten", max_choice),
        }

    regency = choose_item("kabupaten", province["kode"], periode, "Pilih kabupaten/kota:")
    if scope == "kecamatan":
        max_choice = select_menu(
            "Ambil sampai level mana?",
            [
                ("Kecamatan saja", "kecamatan"),
                ("Sampai desa/kelurahan", "desa"),
            ],
        )
        return {
            "start_level": "kecamatan",
            "parent": regency["kode"],
            "max_level": max_choice,
            "output_levels": level_range("kecamatan", max_choice),
        }

    district = choose_item("kecamatan", regency["kode"], periode, "Pilih kecamatan:")
    return {
        "start_level": "desa",
        "parent": district["kode"],
        "max_level": "desa",
        "output_levels": ["desa"],
    }
