"""Membuat data bersih: pelanggan, pesanan, lalu satu baris per item pesanan.

Batch memakai `buat_baris`. Stream memakai fungsi lain yang sama dengan batch.
"""

import random
from datetime import datetime, time, timedelta

from faker import Faker


def buat_baris(bidang, jumlah, seed, mulai, sampai):
    """Mengembalikan tepat `jumlah` baris, urut menurut waktu pesanan.

    `mulai` dan `sampai` adalah tanggal, dan keduanya ikut dihitung.
    """
    # Sumber acak diberi nama supaya penyuntik masalah bisa memakai sumber lain
    # tanpa mengubah data bersihnya.
    rng = random.Random(f"{seed}:bersih")
    pelanggan = buat_pelanggan(bidang, max(20, jumlah // 5), seed, rng)

    pesanan = []
    sisa = jumlah
    while sisa > 0:
        banyak_item = min(bidang.item_per_pesanan.ambil(rng), len(bidang.produk), sisa)
        waktu = _waktu_acak(bidang, mulai, sampai, rng)
        pesanan.append(buat_pesanan(bidang, banyak_item, pelanggan, waktu, rng))
        sisa -= banyak_item

    pesanan.sort(key=lambda p: p[0]["waktu_pesanan"])
    baris = []
    for nomor, (kepala, daftar_item) in enumerate(pesanan, 1):
        baris.extend(jadi_baris(bidang, nomor, kepala, daftar_item))
    return baris


def jadi_baris(bidang, nomor, kepala, daftar_item):
    """Meratakan satu pesanan menjadi satu baris per item, sesuai urutan kolom bidang."""
    id_pesanan = f"{bidang.awalan_id}-{nomor:06d}"
    baris = []
    for no_item, item in enumerate(daftar_item, 1):
        lengkap = {**kepala, **item, "id_pesanan": id_pesanan, "no_item": no_item}
        baris.append({kolom: lengkap[kolom] for kolom in bidang.kolom})
    return baris


def buat_pelanggan(bidang, banyak, seed, rng):
    fake = Faker("id_ID")
    fake.seed_instance(seed)
    return [
        {
            "id_pelanggan": f"PLG-{nomor:04d}",
            "nama_pelanggan": f"{fake.first_name()} {fake.last_name()}",
            "kota": bidang.kota.ambil(rng),
        }
        for nomor in range(1, banyak + 1)
    ]


def buat_pesanan(bidang, banyak_item, pelanggan, waktu, rng):
    """Mengembalikan nilai tingkat pesanan dan daftar itemnya."""
    kanal = bidang.kanal.ambil(rng)
    kepala = {
        "waktu_pesanan": waktu,
        **rng.choice(pelanggan),
        "kanal": kanal,
        "metode_bayar": bidang.metode_bayar[kanal].ambil(rng),
        "status_pesanan": "Dibatalkan" if rng.random() < bidang.peluang_batal else "Selesai",
    }
    for kolom in bidang.kolom_khusus:
        if kolom.tingkat == "pesanan":
            kepala[kolom.nama] = kolom.pilihan.ambil(rng)
    return kepala, [_buat_item(bidang, p, rng) for p in _pilih_produk(bidang, banyak_item, rng)]


def _waktu_acak(bidang, mulai, sampai, rng):
    hari = mulai + timedelta(days=rng.randrange((sampai - mulai).days + 1))
    jam = time(bidang.jam.ambil(rng), rng.randrange(60), rng.randrange(60))
    return datetime.combine(hari, jam)


def _pilih_produk(bidang, banyak, rng):
    """Memilih produk berbobot tanpa pengulangan."""
    tersisa = list(bidang.produk)
    terpilih = []
    for _ in range(banyak):
        posisi = rng.choices(range(len(tersisa)), [p.bobot for p in tersisa])[0]
        terpilih.append(tersisa.pop(posisi))
    return terpilih


def _buat_item(bidang, produk, rng):
    # Pembelian sedikit lebih umum: 1 unit paling sering, lalu makin jarang.
    unit = range(1, produk.maks_jumlah + 1)
    jumlah = rng.choices(unit, [1 / n for n in unit])[0]
    diskon = bidang.diskon_persen.ambil(rng)
    item = {
        "id_produk": produk.id,
        "nama_produk": produk.nama,
        "kategori_produk": produk.kategori,
        "harga_satuan": produk.harga,
        "jumlah": jumlah,
        "diskon_persen": diskon,
        "total_item": produk.harga * jumlah * (100 - diskon) // 100,
    }
    for kolom in bidang.kolom_khusus:
        if kolom.dari_produk:
            item[kolom.nama] = produk.atribut[kolom.dari_produk]
        elif kolom.tingkat == "item":
            berlaku = kolom.hanya_jika_produk is None or produk.atribut.get(kolom.hanya_jika_produk)
            item[kolom.nama] = kolom.pilihan.ambil(rng) if berlaku else kolom.selain_itu
    return item
