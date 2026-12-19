import csv
import io
import subprocess
import sys

import pytest

from kibul.cli import utama


def jalankan(*argumen):
    return subprocess.run([sys.executable, "-m", "kibul", *argumen], capture_output=True)


def test_batch_default(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert utama(["batch", "--seed", "42"]) == 0
    isi = (tmp_path / "kibul_fastfood.csv").read_bytes()
    assert b"\r" not in isi
    assert len(list(csv.DictReader(io.StringIO(isi.decode("utf-8"))))) == 1000
    tangkap = capsys.readouterr()
    assert tangkap.out == ""
    assert "seed=42 clean_rows=1000 final_rows=1000" in tangkap.err


def test_seed_menentukan_byte():
    # Proses terpisah, supaya pengacakan hash Python ikut teruji.
    perintah = ("batch", "--rows", "300", "--output", "-", "--seed")
    pertama = jalankan(*perintah, "42")
    assert pertama.returncode == 0
    assert pertama.stdout.count(b"\n") == 301
    assert b"\r" not in pertama.stdout
    assert pertama.stdout == jalankan(*perintah, "42").stdout
    assert pertama.stdout != jalankan(*perintah, "43").stdout


def test_seed_acak_dicetak_dan_bisa_dipakai_ulang(tmp_path, capsys):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    assert utama(["batch", "--output", str(a)]) == 0
    seed = capsys.readouterr().err.split("seed=")[1].split()[0]
    assert utama(["batch", "--output", str(b), "--seed", seed]) == 0
    assert a.read_bytes() == b.read_bytes()


def test_tidak_menimpa_tanpa_izin(tmp_path, capsys):
    berkas = tmp_path / "data.csv"
    berkas.write_text("penting")
    assert utama(["batch", "--output", str(berkas)]) == 2
    assert berkas.read_text() == "penting"
    assert "--overwrite" in capsys.readouterr().err
    assert utama(["batch", "--output", str(berkas), "--overwrite"]) == 0
    assert berkas.read_text().startswith("id_pesanan")


def test_pemisah_titik_koma(tmp_path):
    berkas = tmp_path / "data.csv"
    assert utama(["batch", "--rows", "5", "--delimiter", "semicolon", "--output", str(berkas)]) == 0
    assert berkas.read_text().startswith("id_pesanan;no_item;")


@pytest.mark.parametrize(
    "opsi",
    [
        ["--rows", "0"],
        ["--rows", "banyak"],
        ["--start", "01/02/2025"],
    ],
)
def test_opsi_salah(opsi, capsys):
    with pytest.raises(SystemExit) as e:
        utama(["batch", *opsi])
    assert e.value.code == 2
    assert opsi[1] in capsys.readouterr().err


def test_rentang_tanggal_terbalik(capsys):
    assert utama(["batch", "--start", "2025-02-01", "--end", "2025-01-01"]) == 2
    assert "--end" in capsys.readouterr().err


def test_folder_tujuan_tidak_ada(tmp_path, capsys):
    assert utama(["batch", "--output", str(tmp_path / "tidak_ada" / "a.csv")]) == 2
    assert "cannot write" in capsys.readouterr().err
