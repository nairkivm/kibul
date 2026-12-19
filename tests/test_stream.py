import json
import signal
import subprocess
import sys
from datetime import datetime
from itertools import islice

import pytest

from kibul.konfigurasi import bidang_bawaan, muat_bidang
from kibul.masalah import JENIS
from kibul.stream import buat_record, jalankan

PERINTAH = [sys.executable, "-m", "kibul", "stream"]


def ambil(bidang, banyak, masalah=None, seed=42):
    def sekarang():
        return datetime(2026, 1, 1, 3)

    return list(islice(buat_record(muat_bidang(bidang), masalah or {}, seed, sekarang), banyak))


@pytest.mark.parametrize("nama", bidang_bawaan())
def test_record_bersih(nama):
    record = ambil(nama, 500)
    assert all(tuple(r) == muat_bidang(nama).kolom for r in record)
    assert len({(r["id_pesanan"], r["no_item"]) for r in record}) == 500
    assert all(r["jumlah"] > 0 and None not in r.values() for r in record)


def test_seed_stream():
    masalah = dict.fromkeys(JENIS, 20)
    assert ambil("fastfood", 200, masalah) == ambil("fastfood", 200, masalah)
    assert ambil("fastfood", 200) != ambil("fastfood", 200, seed=43)


def test_peluang_masalah():
    semua = ambil("fastfood", 200, {"duplikat": 100, "kosong": 100})
    assert all(None in r.values() for r in semua)
    assert len({(r["id_pesanan"], r["no_item"]) for r in semua}) == 100

    sebagian = ambil("fastfood", 5000, {"kosong": 10})
    assert 400 < sum(None in r.values() for r in sebagian) < 600


class JamTiruan:
    def __init__(self):
        self.kini = 0.0

    def __call__(self):
        return self.kini

    def tidur(self, detik):
        self.kini += detik


def test_laju():
    jam, waktu = JamTiruan(), []

    def tulis(_):
        waktu.append(jam.kini)
        jam.kini += 0.05  # menulis butuh waktu, tetapi jadwal tidak bergeser

    jalankan(iter(range(99)), tulis, 4, 9, lambda: False, jam, jam.tidur)
    assert waktu == pytest.approx([i / 4 for i in range(9)])


def test_tidak_mengejar_setelah_tertahan():
    jam, waktu = JamTiruan(), []

    def tulis(_):
        waktu.append(jam.kini)
        if len(waktu) == 1:
            jam.kini += 3600

    jalankan(iter(range(99)), tulis, 1, 4, lambda: False, jam, jam.tidur)
    assert waktu == pytest.approx([0, 3600, 3601, 3602])


def test_berhenti_saat_menunggu():
    jam = JamTiruan()
    tertulis = []
    jalankan(iter(range(99)), tertulis.append, 0.001, None, lambda: jam.kini > 1, jam, jam.tidur)
    assert tertulis == [0]
    assert jam.kini < 1.2


def test_maks_lewat_cli():
    argumen = [*PERINTAH, "--laju", "500", "--maks", "20"]
    hasil = subprocess.run(argumen, capture_output=True, timeout=60)
    assert hasil.returncode == 0
    baris = hasil.stdout.decode("utf-8").splitlines()
    assert len(baris) == 20
    datetime.strptime(json.loads(baris[0])["waktu_pesanan"], "%Y-%m-%d %H:%M:%S")
    assert b"selesai record=20" in hasil.stderr


def test_sinyal_berhenti_rapi():
    windows = sys.platform == "win32"
    proses = subprocess.Popen(
        [*PERINTAH, "--laju", "50"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if windows else 0,
    )
    pertama = proses.stdout.readline()
    proses.send_signal(signal.CTRL_BREAK_EVENT if windows else signal.SIGTERM)
    sisa, galat = proses.communicate(timeout=30)
    assert proses.returncode == 0
    assert b"selesai record=" in galat
    assert all(json.loads(b) for b in (pertama + sisa).splitlines())
    assert (pertama + sisa).endswith(b"\n")


def test_pipa_ditutup():
    argumen = [*PERINTAH, "--laju", "100"]
    proses = subprocess.Popen(argumen, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    proses.stdout.readline()
    proses.stdout.close()
    galat = proses.stderr.read()
    assert proses.wait(timeout=30) == 0
    assert b"selesai record=" in galat
    assert b"Traceback" not in galat and b"Exception" not in galat


def test_keluar_ke_berkas(tmp_path):
    berkas = tmp_path / "data.jsonl"
    argumen = [*PERINTAH, "--laju", "500", "--maks", "3", "--keluar", str(berkas)]
    assert subprocess.run(argumen, capture_output=True, timeout=60).returncode == 0
    assert len(berkas.read_text(encoding="utf-8").splitlines()) == 3
    assert subprocess.run(argumen, capture_output=True, timeout=60).returncode == 2
