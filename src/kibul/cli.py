"""Antarmuka baris perintah kibul."""

import argparse
import math
import secrets
import sys
from datetime import date

from kibul import bersih, keluaran, stream
from kibul.konfigurasi import KesalahanKonfigurasi, muat_bidang
from kibul.masalah import JENIS, PERSEN_DEFAULT, suntik

PEMISAH = {"comma": ",", "semicolon": ";"}


class KesalahanOpsi(ValueError):
    """Gabungan opsi tidak masuk akal."""


def utama(argumen=None):
    opsi = _buat_parser().parse_args(argumen)
    try:
        return opsi.jalankan(opsi)
    except (KesalahanKonfigurasi, KesalahanOpsi) as e:
        return _gagal(e)
    except FileExistsError:
        return _gagal(f"'{opsi.output}' already exists. Use --overwrite to replace it")
    except OSError as e:
        return _gagal(f"cannot write to '{opsi.output}': {e.strerror}")


def _buat_parser():
    parser = argparse.ArgumentParser(
        prog="kibul",
        description="Generate synthetic Indonesian small-business data for learning data analysis.",
    )
    sub = parser.add_subparsers(dest="perintah", required=True, metavar="command")

    batch = sub.add_parser("batch", help="write one CSV file")
    _opsi_bersama(batch, "kibul_<business>.csv")
    batch.add_argument(
        "--rows", type=_bulat_positif, default=1000, help="number of clean rows (default: 1000)"
    )
    batch.add_argument(
        "--start", type=_tanggal, default=date(2025, 1, 1), help="first order date (default: 2025-01-01)"
    )
    batch.add_argument(
        "--end", type=_tanggal, default=date(2025, 12, 31), help="last order date (default: 2025-12-31)"
    )
    batch.add_argument(
        "--delimiter", choices=PEMISAH, default="comma", help="CSV delimiter (default: comma)"
    )
    batch.set_defaults(jalankan=_batch)

    alir = sub.add_parser("stream", help="emit JSON Lines one by one until stopped")
    _opsi_bersama(alir, "stdout")
    alir.add_argument("--rate", type=_laju, default=1, help="records per second (default: 1)")
    alir.add_argument(
        "--max", type=_bulat_positif, help="stop after this many records (default: no limit)"
    )
    alir.set_defaults(jalankan=_stream)
    return parser


def _opsi_bersama(parser, keluar_default):
    parser.add_argument(
        "--business",
        default="fastfood",
        help="built-in business name or path to a .toml file (default: fastfood)",
    )
    parser.add_argument("--seed", type=int, help="whole number that fixes the random result (default: random)")
    parser.add_argument(
        "--issues",
        type=_masalah,
        nargs="+",
        action="extend",
        default=[],
        metavar="TYPE=PERCENT",
        help=f"data problems to inject: {', '.join(JENIS)}. "
        f"The percent defaults to {PERSEN_DEFAULT}",
    )
    parser.add_argument(
        "--output", help=f"output file path, or - for stdout (default: {keluar_default})"
    )
    parser.add_argument("--overwrite", action="store_true", help="replace an existing file")


def _batch(opsi):
    if opsi.end < opsi.start:
        raise KesalahanOpsi("--end must not be before --start")
    bidang, masalah, seed = _siapkan(opsi)
    opsi.output = opsi.output or f"kibul_{bidang.nama}.csv"

    baris = bersih.buat_baris(bidang, opsi.rows, seed, opsi.start, opsi.end)
    baris, banyak_kena = suntik(baris, masalah, seed)
    for jenis, banyak in banyak_kena.items():
        if banyak == 0 and masalah[jenis] > 0:
            print(
                f"kibul: warning: {jenis}={masalah[jenis]:g} affected no rows "
                f"because there are only {opsi.rows}",
                file=sys.stderr,
            )

    try:
        with keluaran.buka(opsi.output, opsi.overwrite) as tulis:
            tulis(keluaran.ke_csv(baris, bidang.kolom, PEMISAH[opsi.delimiter]))
    except keluaran.PipaTertutup:
        pass

    ringkasan = f"business={bidang.nama} seed={seed} clean_rows={opsi.rows}"
    if banyak_kena:
        ringkasan += " issues=" + ",".join(f"{j}:{n}" for j, n in banyak_kena.items())
    tujuan = "stdout" if opsi.output == "-" else opsi.output
    print(f"{ringkasan} final_rows={len(baris)} output={tujuan}", file=sys.stderr)
    return 0


def _stream(opsi):
    bidang, masalah, seed = _siapkan(opsi)
    opsi.output = opsi.output or "-"
    record = stream.buat_record(bidang, masalah, seed)
    banyak = 0

    with keluaran.buka(opsi.output, opsi.overwrite) as tulis:
        berhenti = stream.PermintaanBerhenti()
        print(
            f"business={bidang.nama} seed={seed} rate={opsi.rate:g} (press Ctrl+C to stop)",
            file=sys.stderr,
        )

        def tulis_record(r):
            nonlocal banyak
            tulis(keluaran.ke_json(r))
            banyak += 1

        try:
            stream.jalankan(record, tulis_record, opsi.rate, opsi.max, berhenti)
        except keluaran.PipaTertutup:
            pass
    print(f"done records={banyak}", file=sys.stderr)
    return 0


def _siapkan(opsi):
    masalah = dict(opsi.issues)
    if len(masalah) != len(opsi.issues):
        raise KesalahanOpsi("--issues lists the same type more than once")
    seed = secrets.randbelow(2**32) if opsi.seed is None else opsi.seed
    return muat_bidang(opsi.business), masalah, seed


def _gagal(pesan):
    print(f"kibul: {pesan}", file=sys.stderr)
    return 2


def _bulat_positif(teks):
    try:
        nilai = int(teks)
    except ValueError:
        nilai = 0
    if nilai < 1:
        raise argparse.ArgumentTypeError(f"'{teks}' must be a whole number of at least 1")
    return nilai


def _angka(teks):
    try:
        return float(teks)
    except ValueError:
        return math.nan


def _laju(teks):
    nilai = _angka(teks)
    if not 0 < nilai < math.inf:
        raise argparse.ArgumentTypeError(f"'{teks}' must be a number greater than 0")
    return nilai


def _masalah(teks):
    jenis, ada_persen, persen = teks.partition("=")
    if jenis not in JENIS:
        raise argparse.ArgumentTypeError(
            f"unknown issue '{jenis}'. Choose from {', '.join(JENIS)}"
        )
    nilai = _angka(persen) if ada_persen else PERSEN_DEFAULT
    if not 0 <= nilai <= 100:
        raise argparse.ArgumentTypeError(f"the percent in '{teks}' must be a number from 0 to 100")
    return jenis, nilai


def _tanggal(teks):
    try:
        return date.fromisoformat(teks)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{teks}' is not a date in YYYY-MM-DD format") from None
