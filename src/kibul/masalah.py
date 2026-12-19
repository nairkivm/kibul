"""Menyuntikkan masalah ke data bersih untuk latihan pembersihan data."""

import math
import random

PERSEN_DEFAULT = 5


def _negatif_atau_berlebih(kolom, nilai, rng):
    return -nilai if kolom == "jumlah" else 150


def _format_lain(kolom, nilai, rng):
    if kolom == "waktu_pesanan":
        return nilai.strftime("%d/%m/%Y %H:%M")
    return "Rp" + f"{nilai:,}".replace(",", ".")


def _penulisan_lain(kolom, nilai, rng):
    return rng.choice([v for v in (nilai.lower(), nilai.upper(), nilai + " ") if v != nilai])


def _kosong(kolom, nilai, rng):
    return None


# Masalah yang mengubah isi sel: kolom yang boleh terkena dan cara mengubahnya.
# Urutan di sini adalah urutan penyuntikan. Tiap jenis selalu punya minimal satu
# kolom yang belum disentuh jenis sebelumnya, jadi semuanya bisa kena satu baris.
MASALAH_SEL = {
    "invalid": (("jumlah", "diskon_persen"), _negatif_atau_berlebih),
    "format": (("waktu_pesanan", "harga_satuan"), _format_lain),
    "category": (("kota", "kanal", "metode_bayar"), _penulisan_lain),
    "missing": (("nama_pelanggan", "kota", "kanal", "metode_bayar"), _kosong),
}
# Duplikat terakhir, supaya salinannya identik termasuk masalah di dalamnya.
JENIS = (*MASALAH_SEL, "duplicates")


def rusak_sel(baris, jenis, sudah_kena, rng):
    """Mengubah satu sel `baris` di tempat dan mencatat kolomnya di `sudah_kena`."""
    kolom_boleh, ubah = MASALAH_SEL[jenis]
    kolom = rng.choice([k for k in kolom_boleh if k not in sudah_kena])
    baris[kolom] = ubah(kolom, baris[kolom], rng)
    sudah_kena.add(kolom)


def hitung_kena(jumlah, persen):
    """Banyaknya baris yang terkena, dibulatkan ke terdekat dengan 0,5 ke atas."""
    return math.floor(jumlah * persen / 100 + 0.5)


def suntik(baris_bersih, persen_masalah, seed):
    """Mengembalikan (baris baru, banyak kena per jenis). `baris_bersih` tidak diubah."""
    baris = [dict(b) for b in baris_bersih]
    sudah_kena = [set() for _ in baris]
    banyak_kena = {}
    for jenis in JENIS:
        if jenis not in persen_masalah:
            continue
        # Sumber acak per jenis, jadi menambah satu jenis tidak mengacak pilihan
        # baris untuk jenis lain.
        rng = random.Random(f"{seed}:masalah:{jenis}")
        banyak = hitung_kena(len(baris_bersih), persen_masalah[jenis])
        terpilih = rng.sample(range(len(baris_bersih)), banyak)
        banyak_kena[jenis] = banyak
        if jenis == "duplicates":
            baris = _sisipkan_salinan(baris, terpilih, rng)
        else:
            for i in terpilih:
                rusak_sel(baris[i], jenis, sudah_kena[i], rng)
    return baris, banyak_kena


def _sisipkan_salinan(baris, terpilih, rng):
    """Menaruh satu salinan tiap baris terpilih di posisi acak setelah sumbernya."""
    salinan_setelah = [[] for _ in baris]
    for i in terpilih:
        salinan_setelah[rng.randrange(i, len(baris))].append(dict(baris[i]))
    hasil = []
    for b, salinan in zip(baris, salinan_setelah):
        hasil.append(b)
        hasil.extend(salinan)
    return hasil
