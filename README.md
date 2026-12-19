# kibul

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
kibul batch --jumlah 1000 --seed 42
kibul batch --bidang elektronik --jumlah 500 --seed 42
```

Hasilnya `kibul_fastfood.csv` dan `kibul_elektronik.csv`. Satu baris mewakili satu produk dalam satu pesanan. Seed yang sama menghasilkan data yang sama.

Kalau CSV terbuka dalam satu kolom di Excel, tambahkan `--pemisah titik-koma`.

### Data berantakan

```powershell
kibul batch --jumlah 1000 --seed 42 --masalah duplikat=5 kosong=10 --keluar latihan.csv
```

Angkanya persen dari jumlah baris bersih. Contoh di atas menghasilkan 1.050 baris: 1.000 baris ditambah 50 salinan.

| Jenis | Yang terjadi | Kolom |
|---|---|---|
| `duplikat` | Baris disalin persis | Seluruh baris |
| `kosong` | Nilai dihapus | `nama_pelanggan`, `kota`, `kanal`, `metode_bayar` |
| `format` | `14/03/2025 18:42`, `Rp18.000` | `waktu_pesanan`, `harga_satuan` |
| `kategori` | Huruf besar-kecil atau spasi berbeda | `kota`, `kanal`, `metode_bayar` |
| `tidak_valid` | Jumlah negatif, diskon 150% | `jumlah`, `diskon_persen` |

Untuk mendapat versi bersihnya sebagai pembanding, jalankan perintah yang sama tanpa `--masalah`, dengan nama `--keluar` yang berbeda.

### Stream

```powershell
kibul stream --laju 2
kibul stream --laju 5 --maks 100 --masalah kosong=10 --keluar stream.jsonl
```

Setiap baris adalah satu objek JSON. Hentikan dengan Ctrl+C. Di Windows, pakai `--keluar` untuk menyimpan ke berkas, karena pengalihan `>` di PowerShell bisa mengubah encoding.

Semua opsi ada di `kibul batch --help` dan `kibul stream --help`. Arti tiap kolom ada di [rancangan](docs/rancangan.md#3-skema-minimum).

## Menambah produk atau bidang

Salin [fastfood.toml](src/kibul/bidang/fastfood.toml), ubah isinya, lalu jalankan:

```powershell
kibul batch --bidang warungku.toml
```

## Pengembangan

```powershell
.venv\Scripts\python -m pip install -e . pytest
.venv\Scripts\python -m pytest
```

## Lisensi

[MIT](LICENSE)
