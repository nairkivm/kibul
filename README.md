# kibul

Generator data sintetis Indonesia untuk belajar analisis data.

Namanya "kibul" karena semua datanya memang kibul: palsu, dibuat mesin, dan tidak berasal dari orang atau usaha nyata.

## Status

Dalam pengembangan menuju versi 0.1. Yang sudah berfungsi adalah batch CSV bersih untuk toko online fast food. Bidang elektronik, penyuntikan masalah, dan stream menyusul sesuai [rancangan](docs/rancangan.md).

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

```powershell
.venv\Scripts\kibul batch --jumlah 1000 --seed 42
```

Perintah ini menulis 1.000 baris ke `kibul_fastfood.csv`. Satu baris mewakili satu produk dalam satu pesanan. Seed yang sama menghasilkan data yang sama.

Kalau CSV terbuka dalam satu kolom di Excel, tambahkan `--pemisah titik-koma`. Opsi lain ada di `kibul batch --help`, dan arti tiap kolom ada di [rancangan](docs/rancangan.md#3-skema-minimum).

## Menambah produk atau bidang

Salin [fastfood.toml](src/kibul/bidang/fastfood.toml), ubah isinya, lalu jalankan:

```powershell
.venv\Scripts\kibul batch --bidang warungku.toml
```

## Pengembangan

```powershell
.venv\Scripts\python -m pip install -e . pytest
.venv\Scripts\python -m pytest
```

## Lisensi

[MIT](LICENSE)
