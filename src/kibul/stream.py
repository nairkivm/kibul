"""Menghasilkan record satu per satu dengan laju tertentu sampai diminta berhenti."""

import random
import signal
import time
from collections import deque
from datetime import datetime, timedelta, timezone

from kibul import bersih
from kibul.masalah import MASALAH_SEL, rusak_sel

WIB = timezone(timedelta(hours=7))
BANYAK_PELANGGAN = 200
INGATAN_DUPLIKAT = 20
TIDUR_MAKS = 0.1  # detik; batas tunggu sebelum permintaan berhenti diperiksa lagi


def _sekarang_wib():
    return datetime.now(WIB).replace(microsecond=0, tzinfo=None)


def buat_record(bidang, persen_masalah, seed, sekarang=_sekarang_wib):
    """Menghasilkan record tanpa henti. Persen masalah menjadi peluang per record."""
    rng = random.Random(f"{seed}:bersih")
    rng_masalah = random.Random(f"{seed}:masalah")
    pelanggan = bersih.buat_pelanggan(bidang, BANYAK_PELANGGAN, seed, rng)
    terakhir = deque(maxlen=INGATAN_DUPLIKAT)

    def kena(jenis):
        return rng_masalah.random() * 100 < persen_masalah.get(jenis, 0)

    nomor = 0
    while True:
        nomor += 1
        banyak_item = min(bidang.item_per_pesanan.ambil(rng), len(bidang.produk))
        pesanan = bersih.buat_pesanan(bidang, banyak_item, pelanggan, sekarang(), rng)
        for record in bersih.jadi_baris(bidang, nomor, *pesanan):
            sudah_kena = set()
            for jenis in MASALAH_SEL:
                if kena(jenis):
                    rusak_sel(record, jenis, sudah_kena, rng_masalah)
            yield record
            terakhir.append(record)
            if kena("duplicates"):
                yield rng_masalah.choice(terakhir)


def jalankan(record, tulis, laju, maks, berhenti, jam=time.monotonic, tidur=time.sleep):
    """Menulis `record` sesuai laju, sampai `maks` tercapai atau berhenti() bernilai True."""
    banyak = 0
    jadwal = jam()
    while maks is None or banyak < maks:
        while not berhenti() and (tunggu := jadwal - jam()) > 0:
            tidur(min(tunggu, TIDUR_MAKS))
        if berhenti():
            break
        tulis(next(record))
        banyak += 1
        jadwal += 1 / laju
        # Setelah tertahan lama (misalnya laptop tidur), jangan mengejar sekaligus.
        if jam() - jadwal > 1:
            jadwal = jam()


class PermintaanBerhenti:
    """Mencatat Ctrl+C atau SIGTERM, supaya baris yang sedang ditulis selesai dulu.

    Sinyal kedua memakai perilaku bawaan sistem, sehingga proses yang tertahan
    tetap bisa dihentikan.
    """

    def __init__(self):
        self.diminta = False
        for nama in ("SIGINT", "SIGTERM", "SIGBREAK"):  # SIGBREAK hanya ada di Windows
            if hasattr(signal, nama):
                signal.signal(getattr(signal, nama), self._terima)

    def _terima(self, nomor, _frame):
        self.diminta = True
        signal.signal(nomor, signal.SIG_DFL)

    def __call__(self):
        return self.diminta
