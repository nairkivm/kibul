"""Antarmuka baris perintah kibul."""

import argparse
import math
import secrets
import sys
from datetime import date

from kibul import bersih, keluaran, stream
from kibul.konfigurasi import KesalahanKonfigurasi, muat_bidang
from kibul.masalah import JENIS, PERSEN_DEFAULT, suntik

PEMISAH = {"koma": ",", "titik-koma": ";"}


class KesalahanOpsi(ValueError):
    """Gabungan opsi tidak masuk akal."""


def utama(argumen=None):
    opsi = _buat_parser().parse_args(argumen)
    try:
        return opsi.jalankan(opsi)
    except (KesalahanKonfigurasi, KesalahanOpsi) as e:
        return _gagal(e)
    except FileExistsError:
        return _gagal(f"berkas '{opsi.keluar}' sudah ada. Pakai --timpa untuk menggantinya")
    except OSError as e:
        return _gagal(f"tidak bisa menulis ke '{opsi.keluar}': {e.strerror}")


def _buat_parser():
    parser = argparse.ArgumentParser(
        prog="kibul",
        description="Generator data sintetis UMKM Indonesia untuk belajar analisis data.",
    )
    sub = parser.add_subparsers(dest="perintah", required=True, metavar="perintah")

    batch = sub.add_parser("batch", help="buat satu berkas CSV")
    _opsi_bersama(batch, "kibul_<bidang>.csv")
    batch.add_argument(
        "--jumlah", type=_bulat_positif, default=1000, help="jumlah baris bersih (default: 1000)"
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
    batch.set_defaults(jalankan=_batch)

    alir = sub.add_parser("stream", help="keluarkan JSON Lines satu per satu sampai dihentikan")
    _opsi_bersama(alir, "stdout")
    alir.add_argument("--laju", type=_laju, default=1, help="record per detik (default: 1)")
    alir.add_argument(
        "--maks", type=_bulat_positif, help="berhenti setelah sekian record (default: tanpa batas)"
    )
    alir.set_defaults(jalankan=_stream)
    return parser


def _opsi_bersama(parser, keluar_default):
    parser.add_argument(
        "--bidang", default="fastfood", help="nama bidang bawaan atau path berkas .toml (default: fastfood)"
    )
    parser.add_argument("--seed", type=int, help="bilangan bulat penentu hasil acak (default: acak)")
    parser.add_argument(
        "--masalah",
        type=_masalah,
        nargs="+",
        action="extend",
        default=[],
        metavar="JENIS=PERSEN",
        help=f"masalah yang disuntikkan: {', '.join(JENIS)}. "
        f"Tanpa persen berarti {PERSEN_DEFAULT}",
    )
    parser.add_argument(
        "--keluar", help=f"path berkas keluaran, atau - untuk stdout (default: {keluar_default})"
    )
    parser.add_argument("--timpa", action="store_true", help="timpa berkas yang sudah ada")


def _batch(opsi):
    if opsi.sampai < opsi.mulai:
        raise KesalahanOpsi("--sampai tidak boleh sebelum --mulai")
    bidang, masalah, seed = _siapkan(opsi)
    opsi.keluar = opsi.keluar or f"kibul_{bidang.nama}.csv"

    baris = bersih.buat_baris(bidang, opsi.jumlah, seed, opsi.mulai, opsi.sampai)
    baris, banyak_kena = suntik(baris, masalah, seed)
    for jenis, banyak in banyak_kena.items():
        if banyak == 0 and masalah[jenis] > 0:
            print(
                f"kibul: peringatan: {jenis}={masalah[jenis]:g} tidak mengenai satu baris pun "
                f"karena datanya hanya {opsi.jumlah} baris",
                file=sys.stderr,
            )

    try:
        with keluaran.buka(opsi.keluar, opsi.timpa) as tulis:
            tulis(keluaran.ke_csv(baris, bidang.kolom, PEMISAH[opsi.pemisah]))
    except keluaran.PipaTertutup:
        pass

    ringkasan = f"bidang={bidang.nama} seed={seed} baris_bersih={opsi.jumlah}"
    if banyak_kena:
        ringkasan += " masalah=" + ",".join(f"{j}:{n}" for j, n in banyak_kena.items())
    tujuan = "stdout" if opsi.keluar == "-" else opsi.keluar
    print(f"{ringkasan} baris_akhir={len(baris)} berkas={tujuan}", file=sys.stderr)
    return 0


def _stream(opsi):
    bidang, masalah, seed = _siapkan(opsi)
    opsi.keluar = opsi.keluar or "-"
    record = stream.buat_record(bidang, masalah, seed)
    banyak = 0

    with keluaran.buka(opsi.keluar, opsi.timpa) as tulis:
        berhenti = stream.PermintaanBerhenti()
        print(
            f"bidang={bidang.nama} seed={seed} laju={opsi.laju:g} (Ctrl+C untuk berhenti)",
            file=sys.stderr,
        )

        def tulis_record(r):
            nonlocal banyak
            tulis(keluaran.ke_json(r))
            banyak += 1

        try:
            stream.jalankan(record, tulis_record, opsi.laju, opsi.maks, berhenti)
        except keluaran.PipaTertutup:
            pass
    print(f"selesai record={banyak}", file=sys.stderr)
    return 0


def _siapkan(opsi):
    masalah = dict(opsi.masalah)
    if len(masalah) != len(opsi.masalah):
        raise KesalahanOpsi("jenis yang sama ditulis lebih dari sekali di --masalah")
    seed = secrets.randbelow(2**32) if opsi.seed is None else opsi.seed
    return muat_bidang(opsi.bidang), masalah, seed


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


def _angka(teks):
    try:
        return float(teks)
    except ValueError:
        return math.nan


def _laju(teks):
    nilai = _angka(teks)
    if not 0 < nilai < math.inf:
        raise argparse.ArgumentTypeError(f"'{teks}' harus angka lebih dari 0")
    return nilai


def _masalah(teks):
    jenis, ada_persen, persen = teks.partition("=")
    if jenis not in JENIS:
        raise argparse.ArgumentTypeError(
            f"masalah '{jenis}' tidak dikenal. Pilihan: {', '.join(JENIS)}"
        )
    nilai = _angka(persen) if ada_persen else PERSEN_DEFAULT
    if not 0 <= nilai <= 100:
        raise argparse.ArgumentTypeError(f"persen di '{teks}' harus angka 0 sampai 100")
    return jenis, nilai


def _tanggal(teks):
    try:
        return date.fromisoformat(teks)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{teks}' bukan tanggal berformat TTTT-BB-HH") from None
