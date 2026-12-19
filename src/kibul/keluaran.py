"""Menulis baris ke CSV."""

import csv
import io
import sys


def ke_csv(baris, kolom, pemisah=","):
    """Mengubah baris menjadi bytes CSV: UTF-8 dengan akhir baris \\n di semua sistem."""
    teks = io.StringIO()
    penulis = csv.DictWriter(teks, kolom, delimiter=pemisah, lineterminator="\n")
    penulis.writeheader()
    penulis.writerows(baris)
    return teks.getvalue().encode("utf-8")


def tulis(isi, tujuan, timpa=False):
    """Menulis bytes ke path, atau ke stdout kalau tujuannya '-'."""
    if tujuan == "-":
        sys.stdout.buffer.write(isi)
        sys.stdout.buffer.flush()
        return
    with open(tujuan, "wb" if timpa else "xb") as berkas:
        berkas.write(isi)
