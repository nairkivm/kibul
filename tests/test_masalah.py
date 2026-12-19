from collections import Counter
from datetime import date

import pytest

from kibul.bersih import buat_baris
from kibul.cli import utama
from kibul.konfigurasi import bidang_bawaan, muat_bidang
from kibul.masalah import JENIS, MASALAH_SEL, hitung_kena, suntik

N = 400


@pytest.fixture(params=bidang_bawaan())
def baris(request):
    return buat_baris(muat_bidang(request.param), N, 42, date(2025, 1, 1), date(2025, 12, 31))


def sel_berubah(bersih, kotor):
    assert len(bersih) == len(kotor)
    return [
        (i, kolom)
        for i, (a, b) in enumerate(zip(bersih, kotor))
        for kolom in a
        if a[kolom] != b[kolom]
    ]


@pytest.mark.parametrize("jenis", MASALAH_SEL)
@pytest.mark.parametrize("persen", [0, 10, 100])
def test_masalah_sel(baris, jenis, persen):
    kotor, kena = suntik(baris, {jenis: persen}, 42)
    berubah = sel_berubah(baris, kotor)
    assert kena == {jenis: len(berubah)} == {jenis: N * persen // 100}
    assert len({i for i, _ in berubah}) == len(berubah)
    boleh = set(MASALAH_SEL[jenis][0])
    assert {k for _, k in berubah} == (boleh if persen else set())


def test_contoh_perubahan(baris):
    for jenis in MASALAH_SEL:
        kotor, _ = suntik(baris, {jenis: 100}, 42)
        for i, kolom in sel_berubah(baris, kotor):
            lama, baru = baris[i][kolom], kotor[i][kolom]
            if jenis == "missing":
                assert baru is None
            elif jenis == "category":
                assert baru.strip().lower() == lama.lower()
            elif kolom == "jumlah":
                assert baru == -lama
            elif kolom == "diskon_persen":
                assert baru == 150
            elif kolom == "harga_satuan":
                assert baru.startswith("Rp") and int(baru[2:].replace(".", "")) == lama
            else:
                assert baru == lama.strftime("%d/%m/%Y %H:%M")


@pytest.mark.parametrize("persen", [5, 100])
def test_duplikat(baris, persen):
    kotor, kena = suntik(baris, {"duplicates": persen}, 42)
    k = N * persen // 100
    assert kena == {"duplicates": k}
    assert len(kotor) == N + k
    hitung = Counter(tuple(b.values()) for b in kotor)
    assert sorted(hitung.values()) == [1] * (N - k) + [2] * k
    # Baris pertama dari tiap pasangan tetap dalam urutan aslinya.
    assert list(hitung) == [tuple(b.values()) for b in baris]


def test_gabungan_tidak_menumpuk_di_satu_sel(baris):
    asli = [dict(b) for b in baris]
    kotor, kena = suntik(baris, dict.fromkeys(MASALAH_SEL, 100), 42)
    berubah = sel_berubah(baris, kotor)
    assert len(berubah) == sum(kena.values()) == N * len(MASALAH_SEL)
    assert baris == asli


def test_menambah_duplikat_tidak_mengubah_masalah_lain(baris):
    tanpa, _ = suntik(baris, {"missing": 10}, 42)
    dengan, _ = suntik(baris, {"missing": 10, "duplicates": 10}, 42)
    assert list(dict.fromkeys(tuple(b.values()) for b in dengan)) == [
        tuple(b.values()) for b in tanpa
    ]


def test_pembulatan():
    assert [hitung_kena(n, p) for n, p in [(10, 5), (10, 4), (30, 5), (1000, 2.5)]] == [1, 0, 2, 25]


def test_urutan_opsi_tidak_berpengaruh(tmp_path, capsys):
    hasil = []
    for nama, urutan in [("a", JENIS), ("b", JENIS[::-1])]:
        berkas = tmp_path / nama
        argumen = ["batch", "--rows", "200", "--seed", "1", "--output", str(berkas), "--issues"]
        assert utama([*argumen, *(f"{j}=10" for j in urutan)]) == 0
        hasil.append(berkas.read_bytes())
    assert hasil[0] == hasil[1]
    assert hasil[0].count(b"\n") == 1 + 220
    assert "duplicates:20 final_rows=220" in capsys.readouterr().err


def test_peringatan_kalau_tidak_kena(tmp_path, capsys):
    argumen = ["batch", "--rows", "3", "--output", str(tmp_path / "a"), "--issues", "missing"]
    assert utama(argumen) == 0
    assert "warning: missing=5" in capsys.readouterr().err


@pytest.mark.parametrize("nilai", ["typo=5", "missing=101", "missing=-1", "missing=abc", "missing="])
def test_masalah_salah(nilai, capsys):
    with pytest.raises(SystemExit):
        utama(["batch", "--issues", nilai])
    assert "--issues" in capsys.readouterr().err


def test_masalah_ganda_ditolak(capsys):
    assert utama(["batch", "--issues", "missing=5", "missing=10"]) == 2
    assert "more than once" in capsys.readouterr().err
