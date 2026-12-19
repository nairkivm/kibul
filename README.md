# kibul

Bahasa Indonesia | [English](README.en.md)

Generator data sintetis Indonesia untuk belajar analisis data.

Namanya "kibul" karena semua datanya memang kibul: palsu, dibuat mesin, dan tidak berasal dari orang atau usaha nyata.

## Status

Dalam pengembangan menuju versi 0.1. Batch, data berantakan, dan stream sudah berfungsi untuk toko online fast food dan elektronik. Alasan di balik desainnya ada di [rancangan](docs/rancangan.md).

## Pemasangan

Perlu Python 3.11 ke atas.

```powershell
git clone https://github.com/nairkivm/kibul.git
cd kibul
python -m venv .venv
.venv\Scripts\python -m pip install .
```

Di Linux, ganti `.venv\Scripts\` dengan `.venv/bin/`.

## Pemakaian

Aktifkan dulu lingkungannya dengan `.venv\Scripts\Activate.ps1` (Windows) atau `source .venv/bin/activate` (Linux). Kalau PowerShell menolak menjalankan skrip, tulis `.venv\Scripts\kibul` sebagai pengganti `kibul`.

### Batch CSV

```powershell
kibul batch --rows 1000 --seed 42
kibul batch --business electronics --rows 500 --seed 42
```

Hasilnya `kibul_fastfood.csv` dan `kibul_electronics.csv`. Satu baris mewakili satu produk dalam satu pesanan. Seed yang sama menghasilkan data yang sama.

Kalau CSV terbuka dalam satu kolom di Excel, tambahkan `--delimiter semicolon`.

### Data berantakan

```powershell
kibul batch --rows 1000 --seed 42 --issues duplicates=5 missing=10 --output latihan.csv
```

Angkanya persen dari jumlah baris bersih. Contoh di atas menghasilkan 1.050 baris: 1.000 baris ditambah 50 salinan.

| Jenis | Yang terjadi | Kolom |
|---|---|---|
| `duplicates` | Baris disalin persis | Seluruh baris |
| `missing` | Nilai dihapus | `nama_pelanggan`, `kota`, `kanal`, `metode_bayar` |
| `format` | `14/03/2025 18:42`, `Rp18.000` | `waktu_pesanan`, `harga_satuan` |
| `category` | Huruf besar-kecil atau spasi berbeda | `kota`, `kanal`, `metode_bayar` |
| `invalid` | Jumlah negatif, diskon 150% | `jumlah`, `diskon_persen` |

Untuk mendapat versi bersihnya sebagai pembanding, jalankan perintah yang sama tanpa `--issues`, dengan nama `--output` yang berbeda.

### Stream

```powershell
kibul stream --rate 2
kibul stream --rate 5 --max 100 --issues missing=10 --output stream.jsonl
```

Setiap baris adalah satu objek JSON. Hentikan dengan Ctrl+C. Di Windows, pakai `--output` untuk menyimpan ke berkas, karena pengalihan `>` di PowerShell bisa mengubah encoding.

Semua opsi ada di `kibul batch --help` dan `kibul stream --help`.

## Kolom data

| Kolom | Arti |
|---|---|
| `id_pesanan` | Kunci pesanan |
| `no_item` | Urutan item dalam pesanan |
| `waktu_pesanan` | Tanggal dan jam pesanan, WIB |
| `id_pelanggan` | Kunci pelanggan |
| `nama_pelanggan` | Nama pelanggan, dibuat acak |
| `kota` | Kota pelanggan |
| `kanal` | Tempat pesanan dibuat |
| `metode_bayar` | Metode pembayaran |
| `id_produk` | Kunci produk |
| `nama_produk` | Nama produk |
| `kategori_produk` | Kategori produk |
| `harga_satuan` | Harga per unit dalam rupiah |
| `jumlah` | Unit yang dibeli |
| `diskon_persen` | Diskon item dalam persen |
| `total_item` | Total dalam rupiah setelah diskon |
| `status_pesanan` | `Selesai` atau `Dibatalkan` |
| `level_pedas` | Tingkat pedas, khusus fast food |
| `layanan` | `Antar` atau `Ambil Sendiri`, khusus fast food |
| `merek` | Merek fiktif, khusus elektronik |
| `garansi_bulan` | Lama garansi dalam bulan, khusus elektronik |

Data bersih tidak punya nilai kosong. Untuk menghitung omzet, saring dulu `status_pesanan` yang bernilai `Selesai`.

## Menambah produk atau bidang

Salin [fastfood.toml](src/kibul/bidang/fastfood.toml), ubah isinya, lalu jalankan:

```powershell
kibul batch --business warungku.toml
```

## Pengembangan

```powershell
.venv\Scripts\python -m pip install -e . pytest
.venv\Scripts\python -m pytest
```

## Lisensi

[MIT](LICENSE)
