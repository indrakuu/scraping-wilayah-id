# Scraping Wilayah Indonesia

Script untuk mengambil data wilayah Indonesia dari API BPS SIG dan menghasilkan output dalam format CSV, JSON, atau SQL.

URL dasar:

```text
https://sig.bps.go.id
```

Data diambil dari endpoint:

- `rest-drop-down/getwilayah`
- `rest-bridging/getwilayah`

Contoh endpoint lengkap:

```text
https://sig.bps.go.id/rest-drop-down/getwilayah
https://sig.bps.go.id/rest-bridging/getwilayah
```

Level wilayah yang didukung:

```text
provinsi -> kabupaten -> kecamatan -> desa
```

## Fitur

- Ekspor ke CSV, JSON, atau SQL.
- Resume proses scraping dari hasil CSV yang sudah ada.
- Checkpoint otomatis agar proses tidak selalu mengulang dari awal.
- Pengambilan data paralel untuk mempercepat output CSV.
- Membuat SQL untuk MySQL/MariaDB atau PostgreSQL.
- Membuat SQL satu file besar atau dipisah per level wilayah.
- Aman dari duplikasi saat resume dan import SQL ulang.

## Persyaratan

- Python 3.8 atau lebih baru.

## Penggunaan Dasar

Jalankan dari folder project:

```powershell
python main.py --format csv --out-dir output_folder
```

Output CSV akan dibuat di folder `output_folder`.

## Periode Data

Jika `--periode` tidak diisi, script akan menampilkan daftar periode saat dijalankan di terminal interaktif.

Contoh tampilan:

```text
Daftar periode yang tersedia:
  1. 2025_2.2025 : Semester 2 2025 (terbaru)
  2. 2025_1.2025 : Semester 1 2025
Pilih periode [1-2], atau tekan Enter untuk periode terbaru:
```

Tekan Enter untuk memakai periode terbaru, atau ketik nomor periode yang ingin dipakai.

Jika ingin langsung menentukan periode tanpa prompt:

```powershell
python main.py --format csv --out-dir output_folder --periode 2025_2.2025
```

Jika script dijalankan non-interaktif, periode terbaru akan dipakai otomatis.

## Mode Interaktif

Jika script dijalankan langsung di terminal tanpa `--level`, setelah memilih periode script akan menampilkan pilihan scraping:

```text
Mau scraping apa?
  1. Provinsi saja
  2. Kabupaten/Kota pada provinsi tertentu
  3. Kecamatan pada kabupaten/kota tertentu
  4. Desa/Kelurahan pada kecamatan tertentu
  5. Semua provinsi sampai desa
```

Gunakan tombol panah atas/bawah lalu Enter, atau ketik nomor pilihan.

Jika memilih `Kabupaten/Kota pada provinsi tertentu`, script akan meminta provinsi terlebih dahulu. Setelah itu, kamu bisa memilih:

- kabupaten/kota saja;
- sampai kecamatan;
- sampai desa/kelurahan.

Jika memilih `Kecamatan pada kabupaten/kota tertentu`, script akan meminta provinsi dan kabupaten/kota terlebih dahulu. Setelah itu, kamu bisa memilih:

- kecamatan saja;
- sampai desa/kelurahan.

Jika memilih `Desa/Kelurahan pada kecamatan tertentu`, script akan meminta provinsi, kabupaten/kota, dan kecamatan terlebih dahulu, lalu hanya mengambil desa/kelurahan pada kecamatan tersebut.

## Resume Scraping

Jika proses terhenti karena koneksi putus, timeout, atau terminal tertutup, lanjutkan dengan:

```powershell
python main.py --format csv --out-dir output_folder --resume
```

Saat `--resume` digunakan, script akan:

- membaca CSV yang sudah ada,
- melewati data yang sudah tersimpan,
- membaca checkpoint dari `output_folder/.scrap_wilayah_progress.json`,
- melanjutkan bagian yang belum selesai.

## Mempercepat Scraping

Untuk CSV, script mendukung worker paralel. Default-nya `8`.

```powershell
python main.py --format csv --out-dir output_folder --resume --workers 12
```

Jika koneksi stabil, nilai `--workers 12` sampai `--workers 20` biasanya lebih cepat. Jika sering timeout atau error dari server, turunkan ke `8`, `6`, atau `4`.

## Ekspor SQL

### MySQL atau MariaDB

Buat satu file SQL langsung dari API:

```powershell
python main.py --format sql --output wilayah.sql
```

Buat SQL dari CSV yang sudah ada tanpa scraping ulang:

```powershell
python main.py --format sql --from-csv --out-dir output_folder --output wilayah.sql
```

Buat SQL terpisah per level:

```powershell
python main.py --format sql --from-csv --split-sql --out-dir output_folder --output sql_output
```

Hasilnya:

```text
sql_output/
  provinsi.sql
  kabupaten.sql
  kecamatan.sql
  desa.sql
```

SQL MySQL/MariaDB memakai:

- `CREATE TABLE IF NOT EXISTS`
- `PRIMARY KEY (kode)`
- `INSERT IGNORE`

### PostgreSQL

Tambahkan `--sql-dialect postgresql`.

Satu file:

```powershell
python main.py --format sql --from-csv --sql-dialect postgresql --out-dir output_folder --output wilayah_pg.sql
```

Terpisah per level:

```powershell
python main.py --format sql --from-csv --split-sql --sql-dialect postgresql --out-dir output_folder --output sql_output_pg
```

SQL PostgreSQL memakai:

- `CREATE TABLE IF NOT EXISTS`
- `PRIMARY KEY ("kode")`
- `ON CONFLICT ("kode") DO NOTHING`

## Ekspor JSON

```powershell
python main.py --format json --output wilayah.json
```

## Membatasi Level

Default scraping berjalan sampai `desa`. Jika hanya ingin sampai level tertentu:

```powershell
python main.py --format csv --out-dir output_folder --max-level kecamatan
```

Pilihan level:

- `provinsi`
- `kabupaten`
- `kecamatan`
- `desa`

## Mengambil Level Tertentu

Jika hanya ingin menyimpan satu level tertentu, gunakan `--level`.

Contoh hanya mengambil provinsi:

```powershell
python main.py --format csv --out-dir output_folder --level provinsi
```

Contoh hanya mengambil desa:

```powershell
python main.py --format csv --out-dir output_folder --level desa
```

Untuk `--level desa`, script tetap perlu menelusuri provinsi, kabupaten, dan kecamatan agar bisa menemukan daftar desa. Namun file yang disimpan hanya `desa.csv`.

Jika ingin mengambil satu level tertentu dari semua wilayah, gunakan `--level`. Jika ingin memilih wilayah induk tertentu, gunakan mode interaktif tanpa `--level`.

## Output CSV

Folder output CSV berisi:

- `provinsi.csv`
- `kabupaten.csv`
- `kecamatan.csv`
- `desa.csv`

Struktur kolom:

| File | Kolom |
| --- | --- |
| `provinsi.csv` | `kode`, `nama`, `kode_bps`, `nama_bps`, `kode_dagri`, `nama_dagri` |
| `kabupaten.csv` | `kode`, `nama`, `kode_provinsi`, `kode_bps`, `nama_bps`, `kode_dagri`, `nama_dagri` |
| `kecamatan.csv` | `kode`, `nama`, `kode_kab_kota`, `kode_bps`, `nama_bps`, `kode_dagri`, `nama_dagri` |
| `desa.csv` | `kode`, `nama`, `kode_kecamatan`, `kode_bps`, `nama_bps`, `kode_dagri`, `nama_dagri` |

## Sumber dan Pemetaan Data

Script ini mengambil dan menggabungkan dua jenis data dari API BPS SIG:

- Data wilayah dari endpoint `rest-drop-down/getwilayah`.
- Data bridging dari endpoint `rest-bridging/getwilayah`.

Data wilayah dipakai sebagai struktur utama hirarki wilayah:

```text
provinsi -> kabupaten -> kecamatan -> desa
```

Data bridging dipakai untuk melengkapi kode/nama wilayah menurut:

- BPS
- Kemendagri

Dengan begitu, setiap baris tidak hanya berisi kode wilayah dari API utama, tetapi juga pasangan kode BPS dan kode Kemendagri jika tersedia dari API bridging.

## Kode BPS dan Kode Kemendagri

Kode BPS dan kode Kemendagri bisa berbeda karena keduanya dibuat untuk kebutuhan yang berbeda.

- **BPS** memakai kode wilayah untuk kebutuhan statistik, survei, sensus, dan menjaga kesinambungan data antarperiode.
- **Kemendagri** memakai kode wilayah untuk administrasi pemerintahan dan kependudukan, seperti KTP, KK, pencatatan sipil, dan administrasi desa/kelurahan.

Format kodenya juga berbeda:

| Sumber | Contoh | Keterangan |
| --- | --- | --- |
| BPS | `1471010001` | Umumnya berupa angka tanpa titik. |
| Kemendagri | `14.71.01.1001` | Umumnya memakai titik sebagai pemisah hirarki wilayah. |

Titik pada kode Kemendagri dipakai untuk memisahkan bagian kode wilayah secara hirarkis, misalnya:

```text
14.71.01.1001
|  |  |  |
|  |  |  desa/kelurahan
|  |  kecamatan
|  kabupaten/kota
provinsi
```

Perbedaan kode bisa terjadi karena:

- pembaruan wilayah oleh Kemendagri dapat lebih cepat mengikuti perubahan administrasi;
- BPS dapat memakai pendekatan yang lebih stabil untuk menjaga data statistik tetap bisa dibandingkan antarperiode;
- pemekaran, penggabungan, atau perubahan nama wilayah tidak selalu tercermin di kedua sistem pada waktu yang sama.

Karena itu, output script ini menyimpan kode BPS dan Kemendagri berdampingan agar lebih mudah dipakai untuk pencocokan data lintas sumber.

## Penjelasan Kolom

| Kolom | Keterangan |
| --- | --- |
| `kode` | Kode wilayah utama dari API BPS SIG. Kolom ini juga dipakai sebagai primary key pada output SQL. |
| `nama` | Nama wilayah utama dari API BPS SIG. |
| `kode_provinsi` | Kode induk dari kode provinsi. |
| `kode_kab_kota` | Kode induk dari kode kabupaten/kota. |
| `kode_kecamatan` | Kode induk dari kode kecamatan. |
| `kode_bps` | Kode wilayah versi BPS dari data bridging. |
| `nama_bps` | Nama wilayah versi BPS dari data bridging. |
| `kode_dagri` | Kode wilayah versi Kemendagri dari data bridging. |
| `nama_dagri` | Nama wilayah versi Kemendagri dari data bridging. |

## Opsi CLI

| Opsi | Keterangan |
| --- | --- |
| `--periode` | Kode periode BPS. Jika kosong, pilih dari prompt terminal atau otomatis memakai periode terbaru. |
| `--level` | Hanya menyimpan output untuk level tertentu: `provinsi`, `kabupaten`, `kecamatan`, atau `desa`. |
| `--max-level` | Level terdalam yang akan diambil: `provinsi`, `kabupaten`, `kecamatan`, atau `desa`. Default: `desa`. |
| `--format` | Format output: `csv`, `json`, atau `sql`. |
| `--out-dir` | Folder output CSV atau sumber CSV saat memakai `--from-csv`. |
| `--output` | Path output JSON/SQL, atau folder output saat memakai `--split-sql`. |
| `--resume` | Melanjutkan scraping CSV dari file dan checkpoint yang sudah ada. |
| `--from-csv` | Membuat SQL dari CSV yang sudah ada tanpa scraping ulang. |
| `--split-sql` | Membuat satu file SQL per level wilayah. |
| `--sql-dialect` | Dialect SQL: `mysql` atau `postgresql`. Default: `mysql`. |
| `--timeout` | Batas waktu HTTP per request dalam detik. Default: `20`. |
| `--retries` | Jumlah retry saat request gagal. Default: `3`. |
| `--workers` | Jumlah worker paralel untuk scraping CSV. Default: `8`. |

## Aman dari Duplikasi

Saat `--resume`, script membaca kode wilayah yang sudah ada di CSV dan tidak menulis ulang baris dengan `kode` yang sama.

Untuk SQL:

- MySQL/MariaDB memakai `INSERT IGNORE`.
- PostgreSQL memakai `ON CONFLICT ("kode") DO NOTHING`.

Jangan menjalankan dua proses script sekaligus ke folder output yang sama, karena dua proses terpisah dapat menulis file yang sama secara bersamaan.

## Catatan

- Urutan baris CSV bisa tidak selalu sama saat `--workers` lebih dari `1`, karena request berjalan paralel.
- Checkpoint resume dibuat otomatis di folder output.
- Jika struktur CSV berubah atau ingin mulai benar-benar bersih, hapus folder output lama lalu jalankan tanpa `--resume`.
- Gunakan jumlah worker secara wajar agar tidak membebani server API.
