"""Menulis baris ke CSV atau JSON Lines."""

import csv
import errno
import io
import json
import os
import sys
from contextlib import contextmanager


class PipaTertutup(Exception):
    """Penerima stdout sudah berhenti membaca."""


def ke_csv(baris, kolom, pemisah=","):
    """Mengubah baris menjadi bytes CSV: UTF-8 dengan akhir baris \\n di semua sistem."""
    teks = io.StringIO()
    penulis = csv.DictWriter(teks, kolom, delimiter=pemisah, lineterminator="\n")
    penulis.writeheader()
    penulis.writerows(baris)
    return teks.getvalue().encode("utf-8")


def ke_json(record):
    """Mengubah satu record menjadi satu baris JSON. Tanggal ditulis seperti di CSV."""
    return json.dumps(record, ensure_ascii=False, default=str).encode("utf-8") + b"\n"


@contextmanager
def buka(tujuan, timpa=False):
    """Memberi fungsi tulis(bytes) untuk path, atau untuk stdout kalau tujuannya '-'."""
    if tujuan == "-":
        yield _tulis_stdout
        return
    with open(tujuan, "wb" if timpa else "xb") as berkas:

        def tulis(isi):
            berkas.write(isi)
            berkas.flush()

        yield tulis


def _tulis_stdout(isi):
    try:
        sys.stdout.buffer.write(isi)
        sys.stdout.buffer.flush()
    except OSError as e:
        # Windows melaporkan pipa tertutup sebagai EINVAL.
        if e.errno not in (errno.EPIPE, errno.EINVAL):
            raise
        # Buang sisa buffer, supaya Python tidak mencoba menulisnya lagi saat keluar.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        raise PipaTertutup from e
