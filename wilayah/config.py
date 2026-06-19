BASE_URL = "https://sig.bps.go.id"

LEVELS = ["provinsi", "kabupaten", "kecamatan", "desa"]

CSV_FIELDS = {
    "provinsi": ["kode", "nama", "kode_bps", "nama_bps", "kode_dagri", "nama_dagri"],
    "kabupaten": ["kode", "nama", "kode_provinsi", "kode_bps", "nama_bps", "kode_dagri", "nama_dagri"],
    "kecamatan": ["kode", "nama", "kode_kab_kota", "kode_bps", "nama_bps", "kode_dagri", "nama_dagri"],
    "desa": ["kode", "nama", "kode_kecamatan", "kode_bps", "nama_bps", "kode_dagri", "nama_dagri"],
}

DEFAULT_TIMEOUT = 20
DEFAULT_RETRIES = 3
DEFAULT_WORKERS = 8
DEFAULT_MAX_LEVEL = "desa"
PROGRESS_FILENAME = ".scrap_wilayah_progress.json"
