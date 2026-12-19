# kibul

[Bahasa Indonesia](README.md) | English

A synthetic Indonesian data generator for learning data analysis.

"Kibul" is Indonesian slang for fooling someone. The name fits because all the data is fake: it is made by a machine and does not come from real people or businesses.

## Status

In development towards version 0.1. Batch output, messy data, and streaming work for an online fast food shop and an online electronics shop. The reasoning behind the design is in the [design document](docs/rancangan.md), in Indonesian.

## Installation

You need Python 3.11 or later.

```powershell
git clone https://github.com/nairkivm/kibul.git
cd kibul
python -m venv .venv
.venv\Scripts\python -m pip install .
```

On Linux, replace `.venv\Scripts\` with `.venv/bin/`.

## Usage

Activate the environment first with `.venv\Scripts\Activate.ps1` (Windows) or `source .venv/bin/activate` (Linux). If PowerShell refuses to run the script, type `.venv\Scripts\kibul` instead of `kibul`.

### CSV batch

```powershell
kibul batch --rows 1000 --seed 42
kibul batch --business electronics --rows 500 --seed 42
```

This writes `kibul_fastfood.csv` and `kibul_electronics.csv`. Each row is one product in one order. The same seed produces the same data.

If Excel opens the CSV as a single column, add `--delimiter semicolon`.

### Messy data

```powershell
kibul batch --rows 1000 --seed 42 --issues duplicates=5 missing=10 --output practice.csv
```

The numbers are percentages of the clean row count. This example produces 1,050 rows: 1,000 rows plus 50 copies.

| Type | What happens | Columns |
|---|---|---|
| `duplicates` | The row is copied exactly | Whole row |
| `missing` | The value is removed | `nama_pelanggan`, `kota`, `kanal`, `metode_bayar` |
| `format` | `14/03/2025 18:42`, `Rp18.000` | `waktu_pesanan`, `harga_satuan` |
| `category` | Letter case or spacing differs | `kota`, `kanal`, `metode_bayar` |
| `invalid` | Negative quantity, 150% discount | `jumlah`, `diskon_persen` |

To get the clean version for comparison, run the same command without `--issues` and with a different `--output` name.

### Stream

```powershell
kibul stream --rate 2
kibul stream --rate 5 --max 100 --issues missing=10 --output stream.jsonl
```

Each line is one JSON object. Press Ctrl+C to stop. On Windows, use `--output` to save to a file, because redirecting with `>` in PowerShell can change the encoding.

See `kibul batch --help` and `kibul stream --help` for all options.

## Data columns

Column names and values are in Indonesian.

| Column | Meaning |
|---|---|
| `id_pesanan` | Order key |
| `no_item` | Item position within the order |
| `waktu_pesanan` | Order date and time, Western Indonesia Time (UTC+7) |
| `id_pelanggan` | Customer key |
| `nama_pelanggan` | Customer name, randomly generated |
| `kota` | Customer city |
| `kanal` | Sales channel |
| `metode_bayar` | Payment method |
| `id_produk` | Product key |
| `nama_produk` | Product name |
| `kategori_produk` | Product category |
| `harga_satuan` | Unit price in rupiah |
| `jumlah` | Units bought |
| `diskon_persen` | Item discount in percent |
| `total_item` | Total in rupiah after discount |
| `status_pesanan` | `Selesai` (completed) or `Dibatalkan` (cancelled) |
| `level_pedas` | Spice level, fast food only |
| `layanan` | `Antar` (delivery) or `Ambil Sendiri` (pickup), fast food only |
| `merek` | Fictional brand, electronics only |
| `garansi_bulan` | Warranty in months, electronics only |

Clean data has no missing values. To calculate revenue, keep only rows where `status_pesanan` is `Selesai`.

## Adding products or businesses

Copy [fastfood.toml](src/kibul/bidang/fastfood.toml), edit it, then run the command below. The setting names in the file are in Indonesian.

```powershell
kibul batch --business myshop.toml
```

## Development

```powershell
.venv\Scripts\python -m pip install -e . pytest
.venv\Scripts\python -m pytest
```

## License

[MIT](LICENSE)
