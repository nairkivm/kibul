import tomllib
from importlib import resources

import pytest

from kibul.cli import utama
from kibul.konfigurasi import KesalahanKonfigurasi, baca_bidang, muat_bidang

WARUNG = """
nama = "warung"
awalan_id = "WR"
jam_buka = [0, 24]
jam_ramai = []
peluang_batal = 0
item_per_pesanan = { "1" = 1, "3" = 1 }
diskon_persen = { "0" = 1 }
kota = { "Garut" = 1 }

[kanal.WhatsApp]
bobot = 1
metode_bayar = { "Tunai" = 1 }

[[produk]]
id = "WR-1"
nama = "Kopi"
kategori = "Minuman"
harga = 3500
bobot = 1
maks_jumlah = 2
"""


@pytest.fixture
def data():
    berkas = resources.files("kibul") / "bidang" / "fastfood.toml"
    return tomllib.loads(berkas.read_text(encoding="utf-8"))


def test_bidang_buatan_pengguna(tmp_path):
    konfigurasi, hasil = tmp_path / "warung.toml", tmp_path / "hasil.csv"
    konfigurasi.write_text(WARUNG, encoding="utf-8")
    argumen = ["batch", "--business", str(konfigurasi), "--rows", "10", "--output", str(hasil)]
    assert utama(argumen) == 0
    baris = hasil.read_text(encoding="utf-8").splitlines()
    assert len(baris) == 11
    assert all("Kopi" in b and "Garut" in b for b in baris[1:])


@pytest.mark.parametrize(
    ("ubah", "pesan"),
    [
        (lambda d: d.pop("kota"), "kota"),
        (lambda d: d["kota"].update(Bandung=0), "kota.Bandung"),
        (lambda d: d["produk"][0].update(harga=18050), r"produk\[1\]\.harga"),
        (lambda d: d["produk"][1].update(id="FF-P01"), "product ids"),
        (lambda d: d.update(jam_buka=[22, 10]), "jam_buka"),
        (lambda d: d["diskon_persen"].update({"120": 1}), "diskon_persen"),
        (lambda d: d["kanal"]["GoFood"].pop("metode_bayar"), "kanal.GoFood.metode_bayar"),
        (lambda d: d["kolom_khusus"][1].update(nama="kota"), "kolom_khusus"),
        (lambda d: d["kolom_khusus"][0].pop("selain_itu"), "selain_itu"),
        (
            lambda d: d["kolom_khusus"].append(
                {"nama": "merek", "tingkat": "item", "dari_produk": "merek"}
            ),
            "product 'FF-P01' has no 'merek'",
        ),
    ],
)
def test_konfigurasi_salah_dijelaskan(data, ubah, pesan):
    ubah(data)
    with pytest.raises(KesalahanKonfigurasi, match=pesan):
        baca_bidang(data)


def test_bidang_tidak_dikenal():
    with pytest.raises(KesalahanKonfigurasi, match="fastfood"):
        muat_bidang("salon")


def test_toml_rusak(tmp_path):
    berkas = tmp_path / "rusak.toml"
    berkas.write_text("nama = ")
    with pytest.raises(KesalahanKonfigurasi, match="not valid TOML"):
        muat_bidang(str(berkas))
