"""Memuat dan memvalidasi konfigurasi bidang usaha dari berkas TOML."""

import tomllib
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

KOLOM_UMUM = (
    "id_pesanan",
    "no_item",
    "waktu_pesanan",
    "id_pelanggan",
    "nama_pelanggan",
    "kota",
    "kanal",
    "metode_bayar",
    "id_produk",
    "nama_produk",
    "kategori_produk",
    "harga_satuan",
    "jumlah",
    "diskon_persen",
    "total_item",
    "status_pesanan",
)


class KesalahanKonfigurasi(ValueError):
    """Konfigurasi bidang tidak ditemukan atau isinya salah."""


@dataclass(frozen=True)
class Pilihan:
    """Daftar nilai beserta bobot peluangnya."""

    nilai: tuple
    bobot: tuple

    def ambil(self, rng):
        return rng.choices(self.nilai, self.bobot)[0]


@dataclass(frozen=True)
class Produk:
    id: str
    nama: str
    kategori: str
    harga: int
    bobot: float
    maks_jumlah: int
    atribut: dict


@dataclass(frozen=True)
class KolomKhusus:
    nama: str
    tingkat: str  # "item" atau "pesanan"
    pilihan: Pilihan | None
    dari_produk: str | None  # nama atribut produk yang disalin, pengganti pilihan
    hanya_jika_produk: str | None
    selain_itu: str | None


@dataclass(frozen=True)
class Bidang:
    nama: str
    awalan_id: str
    jam: Pilihan
    peluang_batal: float
    item_per_pesanan: Pilihan
    diskon_persen: Pilihan
    kota: Pilihan
    kanal: Pilihan
    metode_bayar: dict[str, Pilihan]
    produk: tuple[Produk, ...]
    kolom_khusus: tuple[KolomKhusus, ...]

    @property
    def kolom(self):
        return KOLOM_UMUM + tuple(k.nama for k in self.kolom_khusus)


def bidang_bawaan():
    folder = resources.files("kibul") / "bidang"
    return sorted(
        f.name.removesuffix(".toml") for f in folder.iterdir() if f.name.endswith(".toml")
    )


def muat_bidang(nama_atau_path):
    """Memuat bidang bawaan berdasarkan nama, atau berkas .toml milik pengguna."""
    if nama_atau_path in bidang_bawaan():
        sumber = resources.files("kibul") / "bidang" / f"{nama_atau_path}.toml"
    elif nama_atau_path.endswith(".toml"):
        sumber = Path(nama_atau_path)
    else:
        raise KesalahanKonfigurasi(
            f"unknown business '{nama_atau_path}'. "
            f"Choose from {', '.join(bidang_bawaan())}, or give a path to a .toml file"
        )
    try:
        data = tomllib.loads(sumber.read_text(encoding="utf-8"))
    except OSError as e:
        raise KesalahanKonfigurasi(
            f"cannot read '{nama_atau_path}': {e.strerror}"
        ) from e
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        raise KesalahanKonfigurasi(f"'{nama_atau_path}' is not valid TOML: {e}") from e
    return baca_bidang(data)


def baca_bidang(data):
    """Mengubah isi TOML menjadi Bidang, atau menjelaskan bagian yang salah."""
    buka, tutup = _jam_buka(data)
    jam_ramai = _ambil(data, "jam_ramai", list)
    produk = tuple(_produk(p, i) for i, p in enumerate(_ambil(data, "produk", list), 1))
    _wajib(produk, "'produk' needs at least one product")
    _wajib(len({p.id for p in produk}) == len(produk), "product ids must be unique")

    kanal = _ambil(data, "kanal", dict)
    for nama, isi in kanal.items():
        _wajib(isinstance(isi, dict), f"'kanal.{nama}' must be a table")

    peluang_batal = _ambil(data, "peluang_batal", (int, float))
    _wajib(0 <= peluang_batal <= 1, "'peluang_batal' must be between 0 and 1")

    kolom_khusus = tuple(_kolom_khusus(k, produk) for k in data.get("kolom_khusus", []))
    nama_kolom = KOLOM_UMUM + tuple(k.nama for k in kolom_khusus)
    _wajib(len(set(nama_kolom)) == len(nama_kolom), "'kolom_khusus' uses a column name that is already taken")

    return Bidang(
        nama=_ambil(data, "nama", str),
        awalan_id=_ambil(data, "awalan_id", str),
        jam=Pilihan(
            tuple(range(buka, tutup)),
            tuple(3 if j in jam_ramai else 1 for j in range(buka, tutup)),
        ),
        peluang_batal=peluang_batal,
        item_per_pesanan=_pilihan_bulat(data, "item_per_pesanan", 1, None),
        diskon_persen=_pilihan_bulat(data, "diskon_persen", 0, 100),
        kota=_pilihan(data, "kota"),
        kanal=_buat_pilihan(
            {nama: _ambil(isi, "bobot", (int, float), f"kanal.{nama}.") for nama, isi in kanal.items()},
            "kanal",
        ),
        metode_bayar={
            nama: _pilihan(isi, "metode_bayar", f"kanal.{nama}.") for nama, isi in kanal.items()
        },
        produk=produk,
        kolom_khusus=kolom_khusus,
    )


def _wajib(syarat, pesan):
    if not syarat:
        raise KesalahanKonfigurasi(pesan)


def _ambil(data, kunci, tipe, letak=""):
    _wajib(kunci in data, f"'{letak}{kunci}' is missing")
    nilai = data[kunci]
    # bool adalah turunan int di Python, jadi perlu ditolak terpisah.
    _wajib(
        isinstance(nilai, tipe) and not isinstance(nilai, bool),
        f"'{letak}{kunci}' has the wrong type",
    )
    return nilai


def _buat_pilihan(tabel, letak):
    _wajib(tabel, f"'{letak}' needs at least one choice")
    for nilai, bobot in tabel.items():
        _wajib(
            isinstance(bobot, (int, float)) and not isinstance(bobot, bool) and bobot > 0,
            f"the weight of '{letak}.{nilai}' must be a number greater than 0",
        )
    return Pilihan(tuple(tabel), tuple(tabel.values()))


def _pilihan(data, kunci, letak=""):
    return _buat_pilihan(_ambil(data, kunci, dict, letak), letak + kunci)


def _pilihan_bulat(data, kunci, minimum, maksimum):
    pilihan = _pilihan(data, kunci)
    try:
        nilai = tuple(int(n) for n in pilihan.nilai)
    except ValueError:
        raise KesalahanKonfigurasi(f"choices in '{kunci}' must be whole numbers") from None
    _wajib(
        all(n >= minimum and (maksimum is None or n <= maksimum) for n in nilai),
        f"a choice in '{kunci}' is out of range",
    )
    return Pilihan(nilai, pilihan.bobot)


def _jam_buka(data):
    jam = _ambil(data, "jam_buka", list)
    _wajib(
        len(jam) == 2 and all(type(j) is int for j in jam) and 0 <= jam[0] < jam[1] <= 24,
        "'jam_buka' must be [opening hour, closing hour] between 0 and 24",
    )
    return jam


def _produk(data, urutan):
    letak = f"produk[{urutan}]."
    _wajib(isinstance(data, dict), f"'produk[{urutan}]' must be a table")
    harga = _ambil(data, "harga", int, letak)
    # Kelipatan 100 menjamin total setelah diskon persen selalu bulat.
    _wajib(harga > 0 and harga % 100 == 0, f"'{letak}harga' must be a multiple of 100 greater than 0")
    maks_jumlah = _ambil(data, "maks_jumlah", int, letak)
    _wajib(maks_jumlah >= 1, f"'{letak}maks_jumlah' must be at least 1")
    bobot = _ambil(data, "bobot", (int, float), letak)
    _wajib(bobot > 0, f"'{letak}bobot' must be greater than 0")
    wajib = ("id", "nama", "kategori", "harga", "maks_jumlah", "bobot")
    return Produk(
        id=_ambil(data, "id", str, letak),
        nama=_ambil(data, "nama", str, letak),
        kategori=_ambil(data, "kategori", str, letak),
        harga=harga,
        bobot=bobot,
        maks_jumlah=maks_jumlah,
        atribut={k: v for k, v in data.items() if k not in wajib},
    )


def _kolom_khusus(data, produk):
    nama = _ambil(data, "nama", str, "kolom_khusus.")
    letak = f"kolom_khusus.{nama}."
    tingkat = _ambil(data, "tingkat", str, letak)
    _wajib(tingkat in ("item", "pesanan"), f"'{letak}tingkat' must be 'item' or 'pesanan'")
    if "dari_produk" in data:
        atribut = _ambil(data, "dari_produk", str, letak)
        _wajib(tingkat == "item", f"'{letak}dari_produk' only works with tingkat 'item'")
        _wajib("pilihan" not in data, f"'{letak}pilihan' cannot be combined with dari_produk")
        for p in produk:
            _wajib(atribut in p.atribut, f"product '{p.id}' has no '{atribut}'")
        return KolomKhusus(nama, tingkat, None, atribut, None, None)
    syarat = data.get("hanya_jika_produk")
    if syarat is not None:
        _wajib(tingkat == "item", f"'{letak}hanya_jika_produk' only works with tingkat 'item'")
        _ambil(data, "selain_itu", str, letak)
    return KolomKhusus(
        nama=nama,
        tingkat=tingkat,
        pilihan=_pilihan(data, "pilihan", letak),
        dari_produk=None,
        hanya_jika_produk=syarat,
        selain_itu=data.get("selain_itu"),
    )
