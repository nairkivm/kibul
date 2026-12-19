from collections import defaultdict
from datetime import date

import pytest

from kibul.bersih import buat_baris
from kibul.konfigurasi import bidang_bawaan, muat_bidang

MULAI, SAMPAI = date(2025, 1, 1), date(2025, 12, 31)


@pytest.fixture(params=bidang_bawaan())
def bidang(request):
    return muat_bidang(request.param)


def satu_nilai(baris, kunci, kolom):
    """Memastikan tiap nilai `kunci` selalu berpasangan dengan satu kombinasi `kolom`."""
    kombinasi = defaultdict(set)
    for b in baris:
        kombinasi[b[kunci]].add(tuple(b[k] for k in kolom))
    return all(len(k) == 1 for k in kombinasi.values())


@pytest.mark.parametrize("seed", [0, 42, 2026])
@pytest.mark.parametrize("jumlah", [1, 7, 2000])
def test_aturan_konsistensi(bidang, seed, jumlah):
    baris = buat_baris(bidang, jumlah, seed, MULAI, SAMPAI)
    assert len(baris) == jumlah

    khusus_pesanan = [k.nama for k in bidang.kolom_khusus if k.tingkat == "pesanan"]
    assert satu_nilai(
        baris,
        "id_pesanan",
        ["waktu_pesanan", "id_pelanggan", "kota", "kanal", "metode_bayar", "status_pesanan"]
        + khusus_pesanan,
    )
    assert satu_nilai(baris, "id_pelanggan", ["nama_pelanggan", "kota"])
    assert satu_nilai(baris, "id_produk", ["nama_produk", "kategori_produk", "harga_satuan"])

    assert len({(b["id_pesanan"], b["no_item"]) for b in baris}) == jumlah
    assert len({(b["id_pesanan"], b["id_produk"]) for b in baris}) == jumlah

    item = defaultdict(list)
    produk = {p.id: p for p in bidang.produk}
    for b in baris:
        item[b["id_pesanan"]].append(b["no_item"])
        assert tuple(b) == bidang.kolom
        assert all(nilai not in (None, "") for nilai in b.values())
        assert b["total_item"] * 100 == b["harga_satuan"] * b["jumlah"] * (100 - b["diskon_persen"])
        assert 1 <= b["jumlah"] <= produk[b["id_produk"]].maks_jumlah
        assert b["metode_bayar"] in bidang.metode_bayar[b["kanal"]].nilai
        assert b["waktu_pesanan"].hour in bidang.jam.nilai
        assert MULAI <= b["waktu_pesanan"].date() <= SAMPAI
        for kolom in bidang.kolom_khusus:
            if kolom.dari_produk:
                assert b[kolom.nama] == produk[b["id_produk"]].atribut[kolom.dari_produk]
            syarat = kolom.hanya_jika_produk
            if syarat and not produk[b["id_produk"]].atribut.get(syarat):
                assert b[kolom.nama] == kolom.selain_itu
    assert all(nomor == list(range(1, len(nomor) + 1)) for nomor in item.values())

    waktu = [b["waktu_pesanan"] for b in baris]
    assert waktu == sorted(waktu)


def test_semua_pilihan_muncul(bidang):
    baris = buat_baris(bidang, 5000, 1, MULAI, SAMPAI)
    assert {b["id_produk"] for b in baris} == {p.id for p in bidang.produk}
    assert {b["kanal"] for b in baris} == set(bidang.kanal.nilai)
    assert {b["status_pesanan"] for b in baris} == {"Selesai", "Dibatalkan"}


def test_rentang_satu_hari(bidang):
    baris = buat_baris(bidang, 50, 1, MULAI, MULAI)
    assert {b["waktu_pesanan"].date() for b in baris} == {MULAI}
