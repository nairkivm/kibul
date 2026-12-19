"""Antarmuka baris perintah kibul."""

import argparse
import secrets
import sys
from datetime import date

from kibul import bersih, keluaran
from kibul.konfigurasi import KesalahanKonfigurasi, muat_bidang

PEMISAH = {"koma": ",", "titik-koma": ";"}


def utama(argumen=None):
    parser = _buat_parser()
    opsi = parser.parse_args(argumen)
    try:
        return opsi.jalankan(opsi)
    except KesalahanKonfigurasi as e:
        return _gagal(e)


def _buat_parser():
    parser = argparse.ArgumentParser(
        prog="kibul",
        description="Generator data sintetis UMKM Indonesia untuk belajar analisis data.",
    )
    sub = parser.add_subparsers(dest="perintah", required=True, metavar="perintah")

    batch = sub.add_parser("batch", help="buat satu berkas CSV")
    batch.add_argument(
        "--bidang", default="fastfood", help="nama bidang bawaan atau path berkas .toml (default: fastfood)"
    )
    batch.add_argument("--seed", type=int, help="bilangan bulat penentu hasil acak (default: acak)")
    batch.add_argument(
        "--jumlah", type=_bulat_positif, default=1000, help="jumlah baris (default: 1000)"
    )
    batch.add_argument(
        "--mulai", type=_tanggal, default=date(2025, 1, 1), help="tanggal awal (default: 2025-01-01)"
    )
    batch.add_argument(
        "--sampai", type=_tanggal, default=date(2025, 12, 31), help="tanggal akhir (default: 2025-12-31)"
    )
    batch.add_argument(
        "--pemisah", choices=PEMISAH, default="koma", help="pemisah kolom CSV (default: koma)"
    )
    batch.add_argument(
        "--keluar", help="path berkas keluaran, atau - untuk stdout (default: kibul_<bidang>.csv)"
    )
    batch.add_argument("--timpa", action="store_true", help="timpa berkas yang sudah ada")
    batch.set_defaults(jalankan=_batch)
    return parser


def _batch(opsi):
    if opsi.sampai < opsi.mulai:
        return _gagal("--sampai tidak boleh sebelum --mulai")
    bidang = muat_bidang(opsi.bidang)
    seed = secrets.randbelow(2**32) if opsi.seed is None else opsi.seed
    tujuan = opsi.keluar or f"kibul_{bidang.nama}.csv"

    baris = bersih.buat_baris(bidang, opsi.jumlah, seed, opsi.mulai, opsi.sampai)
    try:
        keluaran.tulis(
            keluaran.ke_csv(baris, bidang.kolom, PEMISAH[opsi.pemisah]), tujuan, opsi.timpa
        )
    except FileExistsError:
        return _gagal(f"berkas '{tujuan}' sudah ada. Pakai --timpa untuk menggantinya")
    except OSError as e:
        return _gagal(f"tidak bisa menulis ke '{tujuan}': {e.strerror}")

    print(
        f"bidang={bidang.nama} seed={seed} baris_bersih={opsi.jumlah} "
        f"baris_akhir={len(baris)} berkas={'stdout' if tujuan == '-' else tujuan}",
        file=sys.stderr,
    )
    return 0


def _gagal(pesan):
    print(f"kibul: {pesan}", file=sys.stderr)
    return 2


def _bulat_positif(teks):
    try:
        nilai = int(teks)
    except ValueError:
        nilai = 0
    if nilai < 1:
        raise argparse.ArgumentTypeError(f"'{teks}' harus bilangan bulat minimal 1")
    return nilai


def _tanggal(teks):
    try:
        return date.fromisoformat(teks)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{teks}' bukan tanggal berformat TTTT-BB-HH") from None
