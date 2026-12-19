# Rancangan kibul

Status: menunggu review. Belum ada implementasi. Semua sintaks, nama kolom, dan nama berkas di dokumen ini adalah usulan.

## 1. Pengalaman pengguna

### Batch fast food (default)

```powershell
kibul batch --jumlah 1000 --seed 42
```

Perintah ini menulis `kibul_fastfood.csv` di folder aktif. Contoh isinya:

```csv
id_pesanan,no_item,waktu_pesanan,id_pelanggan,nama_pelanggan,kota,kanal,metode_bayar,id_produk,nama_produk,kategori_produk,harga_satuan,jumlah,diskon_persen,total_item,status_pesanan,level_pedas,layanan
FF-000001,1,2025-01-01 11:24:07,PLG-0017,Siti Wulandari,Bandung,WhatsApp,QRIS,FF-P01,Ayam Goreng,Ayam,18000,2,0,36000,Selesai,Pedas,Antar
FF-000001,2,2025-01-01 11:24:07,PLG-0017,Siti Wulandari,Bandung,WhatsApp,QRIS,FF-P09,Es Teh Manis,Minuman,5000,2,0,10000,Selesai,Tidak Pedas,Antar
FF-000002,1,2025-01-01 12:03:41,PLG-0052,Bagus Saputra,Cimahi,GoFood,GoPay,FF-P04,Paket Ayam Bakar,Paket,32000,1,10,28800,Selesai,Sedang,Antar
```

Ringkasan dicetak ke stderr supaya tidak tercampur dengan data:

```text
bidang=fastfood seed=42 baris_bersih=1000 baris_akhir=1000 berkas=kibul_fastfood.csv
```

### Batch elektronik dengan duplikat dan nilai kosong

```powershell
kibul batch --bidang elektronik --jumlah 500 --seed 42 --masalah duplikat=5 kosong=10
```

Hasilnya 525 baris: 500 baris bersih ditambah 25 salinan. Pada potongan berikut, `metode_bayar` di pesanan kedua kosong dan baris pesanan pertama muncul dua kali.

```csv
id_pesanan,no_item,waktu_pesanan,id_pelanggan,nama_pelanggan,kota,kanal,metode_bayar,id_produk,nama_produk,kategori_produk,harga_satuan,jumlah,diskon_persen,total_item,status_pesanan,merek,garansi_bulan
EL-000001,1,2025-01-01 09:15:22,PLG-0008,Budi Santoso,Surabaya,Tokopedia,Transfer BRI,EL-P03,Kabel USB-C 1 Meter,Aksesori,35000,2,0,70000,Selesai,Nusatek,6
EL-000002,1,2025-01-01 20:47:55,PLG-0031,Dewi Lestari,Makassar,Website,,EL-P07,Earbuds Bluetooth,Audio,249000,1,10,224100,Selesai,Suaraku,12
EL-000001,1,2025-01-01 09:15:22,PLG-0008,Budi Santoso,Surabaya,Tokopedia,Transfer BRI,EL-P03,Kabel USB-C 1 Meter,Aksesori,35000,2,0,70000,Selesai,Nusatek,6
```

### Stream

```powershell
kibul stream --laju 2
```

Dua record per detik keluar ke stdout, satu objek JSON per baris, sampai Ctrl+C ditekan:

```json
{"id_pesanan":"FF-000001","no_item":1,"waktu_pesanan":"2026-12-19 13:20:01","id_pelanggan":"PLG-0110","nama_pelanggan":"Rina Hartati","kota":"Bandung","kanal":"WhatsApp","metode_bayar":"Tunai","id_produk":"FF-P01","nama_produk":"Ayam Goreng","kategori_produk":"Ayam","harga_satuan":18000,"jumlah":1,"diskon_persen":0,"total_item":18000,"status_pesanan":"Selesai","level_pedas":"Sedang","layanan":"Ambil Sendiri"}
```

### Daftar opsi

| Opsi | Berlaku di | Default | Arti |
|---|---|---|---|
| `--bidang` | keduanya | `fastfood` | `fastfood`, `elektronik`, atau path ke berkas TOML sendiri |
| `--seed` | keduanya | acak, lalu dicetak | Bilangan bulat penentu hasil acak |
| `--masalah` | keduanya | tidak ada | Satu atau beberapa `jenis=persen`. Tanpa persen berarti 5 |
| `--jumlah` | batch | 1000 | Jumlah baris bersih |
| `--mulai`, `--sampai` | batch | `2025-01-01`, `2025-12-31` | Rentang tanggal pesanan |
| `--pemisah` | batch | `koma` | `koma` atau `titik-koma`. Excel dengan regional Indonesia biasanya mengharapkan titik koma |
| `--timpa` | batch | mati | Izinkan menimpa berkas yang sudah ada |
| `--laju` | stream | 1 | Record per detik |
| `--maks` | stream | tanpa batas | Berhenti setelah sekian record |
| `--keluar` | keduanya | berkas CSV (batch), stdout (stream) | Path berkas keluaran. `-` berarti stdout |

## 2. Arsitektur MVP

Satu paket Python dengan fungsi-fungsi biasa, tanpa server, database, atau sistem plugin.

```text
CLI ──> konfigurasi bidang (TOML) ──> generator data bersih ──> penyuntik masalah ──> keluaran
                                                                (opsional)           CSV / JSON Lines
```

Batch dan stream memakai generator, skema, dan penyuntik yang sama. Batch mengumpulkan semua baris dulu, sedangkan stream memproses satu per satu.

### Struktur folder

```text
kibul/
├── pyproject.toml
├── README.md
├── LICENSE
├── docs/rancangan.md
├── src/kibul/
│   ├── __main__.py        # agar `python -m kibul` bisa dipakai
│   ├── cli.py             # membaca argumen, memanggil modul lain, mencetak ringkasan
│   ├── konfigurasi.py     # memuat dan memvalidasi TOML
│   ├── bersih.py          # membuat pelanggan, pesanan, dan baris item yang konsisten
│   ├── masalah.py         # lima fungsi penyuntik dan urutannya
│   ├── keluaran.py        # menulis CSV dan JSON Lines
│   ├── stream.py          # mengatur laju, batas, dan cara berhenti
│   └── bidang/
│       ├── fastfood.toml
│       └── elektronik.toml
├── tests/
└── .github/workflows/tes.yml
```

### Pilihan teknologi

| Kebutuhan | Pilihan | Alasan |
|---|---|---|
| Python | 3.11 ke atas | 3.10 sudah berakhir dukungannya, dan `tomllib` tersedia bawaan sejak 3.11 |
| CLI | `argparse` | Bawaan Python dan cukup untuk dua subperintah |
| Konfigurasi | TOML lewat `tomllib` | Mudah dibaca dan mendukung komentar |
| CSV, JSON | `csv`, `json` | Bawaan Python. Pandas tidak diperlukan untuk menulis baris |
| Nama orang | Faker `id_ID` | Satu-satunya dependensi langsung saat dijalankan |
| Tes | `pytest` | Dependensi pengembangan saja |

Faker dipakai untuk nama pelanggan. Produk, harga, kota, kanal, dan metode bayar berasal dari TOML karena nilainya harus bisa diprediksi dan saling cocok.

### Risiko teknologi: Faker dan janji seed

Faker bisa tidak cocok karena hasil untuk seed yang sama tidak dijamin tetap antarversi, termasuk versi patch. Rilisnya juga sering: PyPI mencatat empat rilis pada 17 Desember 2026 saja. Kalau versinya dibiarkan longgar, dua orang dengan seed yang sama bisa mendapat nama berbeda.

Karena itu versi Faker dikunci persis (`faker==X.Y.Z`) di `pyproject.toml`. Menaikkannya dianggap perubahan yang dicatat di catatan rilis.

### fakedpy sebagai alternatif

Saya memeriksa [fakedpy](https://github.com/AryaWiratama26/fakedpy) dari kode sumber dan metadata PyPI, tanpa memasangnya. Paket ini dibangun di atas Faker, jadi lebih tepat disebut pembungkus daripada pengganti.

| Aspek | Faker | fakedpy 1.5 |
|---|---|---|
| Dukungan `id_ID` | Punya penyedia khusus, antara lain untuk nama, alamat, telepon, dan perusahaan | Ada, diteruskan ke Faker |
| Seed | Ada, per objek | Tidak ada parameternya. Seed global Faker mungkin bisa dipakai dari luar |
| Relasi antarkolom | Harus dibuat sendiri | `related_fields` hanya berisi penghitung dan pilihan acak, belum menghubungkan nilai antarkolom |
| Keluaran | Nilai per nilai, cocok untuk stream | DataFrame utuh yang selalu ditulis ke berkas |
| Dependensi | Ringan | Faker, pandas, openpyxl, dan pyarrow |
| Kematangan | 550 rilis di PyPI, rilis terakhir 17 Desember 2026 | 6 rilis, rilis terakhir 6 Juli 2025, 1 bintang di GitHub |

Rekomendasi: tetap pakai Faker langsung. fakedpy praktis untuk membuat tabel acak sekali jalan dan bisa menulis Excel atau Parquet. Untuk kibul, aturan bisnis dan seed tetap harus dibuat sendiri, sementara pandas dan pyarrow menambah beban pemasangan.

### Yang bisa ditambah lewat konfigurasi

- Produk, harga, kategori, kota, kanal, dan metode bayar, beserta bobot peluangnya.
- Metode bayar yang boleh dipakai di tiap kanal.
- Jam buka, jam ramai, pilihan diskon, peluang pembatalan, dan batas jumlah per produk.
- Kolom khusus dari atribut produk (seperti `merek`) atau dari pilihan berbobot (seperti `layanan`).
- Bidang baru yang cocok dengan bentuk "pelanggan memesan produk".

Contoh potongan `fastfood.toml`:

```toml
nama = "fastfood"
awalan_id = "FF"
jam_buka = [10, 22]
jam_ramai = [11, 12, 18, 19]
diskon_persen = { "0" = 80, "10" = 15, "20" = 5 }

[kota]
Bandung = 70
Cimahi = 30

[kanal.WhatsApp]
bobot = 40
metode_bayar = { "QRIS" = 45, "Transfer BRI" = 25, "Tunai" = 30 }

[kanal.GoFood]
bobot = 60
metode_bayar = { "GoPay" = 80, "Tunai" = 20 }

[[produk]]
id = "FF-P01"
nama = "Ayam Goreng"
kategori = "Ayam"
harga = 18000
maks_jumlah = 5
bisa_pedas = true

[[kolom_khusus]]
nama = "level_pedas"
tingkat = "item"
pilihan = { "Tidak Pedas" = 30, "Sedang" = 40, "Pedas" = 30 }
hanya_jika_produk = "bisa_pedas"
selain_itu = "Tidak Pedas"

[[kolom_khusus]]
nama = "layanan"
tingkat = "pesanan"
pilihan = { "Antar" = 75, "Ambil Sendiri" = 25 }
```

### Yang perlu kode

- Jenis masalah baru.
- Aturan yang menghubungkan kolom dengan cara baru, misalnya harga yang berubah per musim.
- Format keluaran baru, API, dan Kafka.
- Skenario dengan bentuk data yang berbeda.

Konfigurasi sengaja tidak menyediakan bahasa rumus. Kalau aturan butuh logika, tempatnya di Python supaya bisa dites.

## 3. Skema minimum

### Grain

Satu baris mewakili satu produk dalam satu pesanan. Pesanan dengan tiga produk menjadi tiga baris. Kunci uniknya gabungan `id_pesanan` dan `no_item`. Record stream memakai grain yang sama.

### Kolom yang sama untuk kedua bidang

| Kolom | Tipe | Contoh | Keterangan |
|---|---|---|---|
| `id_pesanan` | teks | `FF-000123` | Kunci pesanan |
| `no_item` | bilangan bulat | `1` | Urutan item dalam pesanan, mulai dari 1 |
| `waktu_pesanan` | tanggal dan jam | `2025-03-14 18:42:10` | Waktu WIB |
| `id_pelanggan` | teks | `PLG-0042` | Kunci pelanggan |
| `nama_pelanggan` | teks | `Siti Wulandari` | Dari Faker |
| `kota` | teks | `Bandung` | Kota pelanggan |
| `kanal` | teks | `WhatsApp` | Tempat pesanan dibuat |
| `metode_bayar` | teks | `QRIS` | Bergantung pada kanal |
| `id_produk` | teks | `FF-P01` | Kunci produk |
| `nama_produk` | teks | `Ayam Goreng` | Dari katalog |
| `kategori_produk` | teks | `Ayam` | Dari katalog |
| `harga_satuan` | bilangan bulat | `18000` | Rupiah |
| `jumlah` | bilangan bulat | `2` | Unit yang dibeli |
| `diskon_persen` | bilangan bulat | `10` | Diskon per item |
| `total_item` | bilangan bulat | `32400` | Rupiah setelah diskon |
| `status_pesanan` | teks | `Selesai` | `Selesai` atau `Dibatalkan` |

### Kolom khusus

| Bidang | Kolom | Tipe | Contoh | Berguna untuk |
|---|---|---|---|---|
| Fast food | `level_pedas` | teks | `Pedas` | Preferensi rasa per produk |
| Fast food | `layanan` | teks | `Antar` | Perbandingan antar dan ambil sendiri |
| Elektronik | `merek` | teks | `Nusatek` | Penjualan per merek. Semua merek fiktif |
| Elektronik | `garansi_bulan` | bilangan bulat | `12` | Hubungan garansi dan harga |

### Isi katalog awal

| | Fast food | Elektronik |
|---|---|---|
| Produk | Ayam Goreng, Paket Ayam Bakar, Burger Ayam, Kentang Goreng, Es Teh Manis | Kabel USB-C, Power Bank, Earbuds Bluetooth, Keyboard, Monitor 24 Inci |
| Kategori | Ayam, Paket, Burger, Camilan, Minuman | Aksesori, Audio, Komputer, Daya |
| Kanal | WhatsApp, GoFood, GrabFood | Website, Tokopedia, Shopee |
| Kota | Bandung dan Cimahi, karena pengantaran lokal | Jakarta, Surabaya, Makassar, dan kota lain, karena dikirim |
| Jam pesanan | 10.00 sampai 21.59, ramai saat makan siang dan malam | Sepanjang hari, ramai malam |

Targetnya sekitar 12 produk per bidang. Harga adalah asumsi, bukan hasil riset pasar.

### Aturan konsistensi data bersih

1. `total_item = harga_satuan × jumlah × (100 − diskon_persen) / 100`. Harga katalog wajib kelipatan 100, jadi hasilnya selalu bulat.
2. Semua baris dengan `id_pesanan` yang sama memiliki waktu, pelanggan, kota, kanal, metode bayar, status, dan layanan yang sama.
3. Satu `id_pelanggan` selalu punya satu nama dan satu kota.
4. Satu `id_produk` selalu punya satu nama, kategori, dan harga, serta atribut produk yang sama.
5. Satu produk muncul paling banyak sekali dalam satu pesanan.
6. Metode bayar harus diizinkan untuk kanalnya. Contohnya, GoPay tidak muncul di WhatsApp.
7. Produk yang tidak bisa pedas selalu bernilai `Tidak Pedas`.
8. Data bersih tidak punya nilai kosong. Setiap nilai kosong pasti hasil suntikan.

`total_item` pada pesanan `Dibatalkan` tetap terisi sebagai nilai pesanan. Analisis omzet perlu menyaring status `Selesai`.

### CSV datar atau beberapa CSV berelasi

| | Satu CSV datar | Beberapa CSV berelasi |
|---|---|---|
| Mulai belajar | Langsung dibuka di Excel atau pandas | Perlu memahami join dulu |
| Arti `--jumlah` | Jelas, yaitu jumlah baris | Harus memilih tabel mana yang dihitung |
| Penyuntikan masalah | Satu aturan untuk satu tabel | Perlu aturan per tabel dan risiko relasi rusak |
| Kekurangan | Data pelanggan dan produk berulang | Lebih banyak berkas dan aturan |
| Cocok untuk | Pembersihan, agregasi, visualisasi | SQL join dan pemodelan data |

Default yang dipilih adalah satu CSV datar, karena sasaran awalnya analisis dasar. Bentuk berelasi (`pelanggan`, `produk`, `pesanan`, `item_pesanan`) masuk versi 0.2. Generator sudah membuat pelanggan, produk, dan pesanan secara terpisah di memori, jadi penambahannya tidak mengubah aturan bisnis.

Ongkir tidak dimasukkan. Nilainya milik pesanan, sehingga akan terhitung ganda kalau diulang di tiap baris item.

## 4. Jenis masalah

| Jenis | Kolom yang boleh terkena | Sebelum | Sesudah | Latihan |
|---|---|---|---|---|
| `duplikat` | Seluruh baris | 1 baris `FF-000001`, item 1 | 2 baris identik | Deteksi dan hapus duplikat |
| `kosong` | `nama_pelanggan`, `kota`, `kanal`, `metode_bayar` | `QRIS` | kosong di CSV, `null` di JSON | Menangani nilai hilang |
| `format` | `waktu_pesanan`, `harga_satuan` | `2025-03-14 18:42:10`, `18000` | `14/03/2025 18:42`, `Rp18.000` | Parsing tanggal dan angka |
| `kategori` | `kota`, `kanal`, `metode_bayar` | `Transfer BRI` | `transfer bri`, `TRANSFER BRI`, `Transfer BRI ` (spasi di akhir) | Standardisasi teks |
| `tidak_valid` | `jumlah`, `diskon_persen` | `2`, `10` | `-2`, `150` | Validasi aturan bisnis |

Kolom kunci dan `total_item` tidak pernah diubah. Karena `total_item` tetap benar, nilai `jumlah` atau `diskon_persen` yang rusak bisa dihitung kembali.

## 5. Perilaku yang bisa dites

### Seed

- Seed, konfigurasi, opsi, dan versi kibul yang sama menghasilkan CSV yang identik sampai tingkat byte di Windows dan Linux pada versi Python yang sama. Berkas selalu memakai UTF-8 dan akhir baris `\n`.
- Kesamaan antarversi Python diperiksa di CI, tetapi tidak dijanjikan.
- Rentang tanggal default tetap, bukan "setahun terakhir", supaya hasilnya tidak berubah besok.
- Data bersih dan masalah memakai sumber acak terpisah. Perintah yang sama tanpa `--masalah` menghasilkan versi bersih dari data yang sama, sehingga bisa dipakai sebagai pembanding.
- `--jumlah 100` tidak dijanjikan sama dengan 100 baris pertama dari `--jumlah 1000`.

### Jumlah data

`--jumlah N` berarti tepat N baris bersih, bukan N pesanan. Kalau pesanan terakhir melewati batas, jumlah itemnya dikurangi sebelum pesanan itu dibuat, jadi isinya tetap konsisten.

Hanya `duplikat` yang mengubah jumlah baris akhir. Masalah lain mengubah isi sel.

### Persentase

- Persen dihitung dari N baris bersih: `k = floor(N × persen / 100 + 0,5)`.
- Untuk `duplikat`, dipilih k baris sumber yang berbeda dan masing-masing disalin sekali. Jumlah akhirnya N + k. Contohnya 1.000 baris dengan 5% menjadi 1.050. Porsi salinan terhadap hasil akhir adalah 50/1.050, sekitar 4,8%.
- Untuk masalah lain, dipilih k baris dan tepat satu sel per baris diubah.
- Rentang yang diterima 0 sampai 100. Kalau k menjadi 0 karena datanya sedikit, CLI memberi peringatan.

### Urutan

Urutan selalu `tidak_valid`, `format`, `kategori`, `kosong`, lalu `duplikat`, apa pun urutan penulisan di CLI.

- Satu sel hanya boleh terkena satu masalah. Satu baris boleh terkena beberapa masalah di kolom berbeda. Selalu ada kolom yang tersisa, jadi jumlah k selalu tercapai.
- `duplikat` terakhir supaya salinannya benar-benar identik, termasuk masalah di dalamnya. Akibatnya, jumlah sel bermasalah di hasil akhir bisa sedikit di atas k.
- Salinan diletakkan di posisi acak setelah baris sumbernya.

### Stream

- **Bentuk:** satu objek JSON per baris, dengan kolom yang sama seperti CSV dan tanpa pembungkus tambahan. Item dari pesanan yang sama keluar berurutan.
- **Waktu:** `waktu_pesanan` memakai jam saat pesanan dibuat dalam WIB, walaupun VPS memakai UTC. Jam buka diabaikan supaya stream bisa dicoba kapan saja.
- **Status:** setiap record dianggap transaksi yang sudah final. Stream tidak mengirim perubahan status.
- **Laju:** record per detik, dihitung terhadap jadwal agar keterlambatan kecil tidak menumpuk. Ini target, bukan jaminan real-time.
- **Masalah:** persen menjadi peluang per record. Duplikat mengirim ulang salah satu dari 20 record terakhir dan ikut dihitung dalam `--laju` serta `--maks`.
- **Berhenti:** lewat Ctrl+C, SIGTERM di Linux, `--maks`, atau saat pipe penerima ditutup. Baris yang sedang ditulis diselesaikan dulu dan kode keluarnya 0.
- **Seed:** urutan isi sama untuk seed yang sama, kecuali `waktu_pesanan`.

Batch dan stream dengan seed yang sama tidak dijanjikan menghasilkan riwayat yang sama.

### stdout JSON Lines atau Kafka

| | stdout JSON Lines | Kafka |
|---|---|---|
| Persiapan | Tidak ada | Broker harus dipasang dan dijalankan |
| Beban laptop | Hanya proses Python | Ditambah proses broker |
| Melihat hasil | Langsung di terminal | Perlu alat pembaca |
| Keunggulan | Bisa di-pipe atau disimpan ke berkas | Banyak penerima, penyimpanan, dan baca ulang |

Rekomendasi: stdout JSON Lines untuk MVP. Kafka baru ditambahkan kalau ada kebutuhan nyata, misalnya materi yang memang mengajarkan Kafka atau beberapa penerima yang harus membaca ulang data yang sama. Sebelum itu, keluaran stdout sudah bisa di-pipe ke alat producer Kafka milik pengguna.

Di Windows PowerShell 5.1, pengalihan `>` bisa mengubah encoding. Untuk menyimpan stream, gunakan `--keluar berkas.jsonl`.

### API

API masuk fase berikutnya, bukan MVP. CLI sudah memenuhi kebutuhan lokal, sedangkan API menambah dependensi web dan urusan keamanan. Usulan kontrak minimalnya:

```text
kibul api --port 8000

GET /v1/data?bidang=elektronik&jumlah=100&seed=42&masalah=duplikat:5,kosong:10&format=json
200  {"meta": {"bidang": "elektronik", "seed": 42, "baris_bersih": 100, "baris_akhir": 105}, "data": [...]}
422  {"error": "jumlah harus antara 1 dan 10000"}
```

Parameter `format` menerima `json` atau `csv`. Server hanya mendengarkan di `127.0.0.1` secara default, tanpa UI, dan dipasang lewat `kibul[api]`. API memanggil fungsi yang sama dengan CLI.

## 6. Rencana implementasi

| Fase | Pekerjaan | Hasil yang bisa dicek |
|---|---|---|
| 1. Batch fast food | `pyproject.toml`, konfigurasi, generator bersih, CSV, CLI, dan CI Windows serta Linux | `kibul batch --jumlah 1000 --seed 42` menghasilkan 1.000 baris yang lolos semua aturan |
| 2. Elektronik | `elektronik.toml` dan kolom khusus dari produk | Bidang kedua berjalan tanpa percabangan nama bidang di mesin inti |
| 3. Data berantakan | Lima penyuntik, urutan, dan ringkasan | `duplikat=5` pada 1.000 baris menghasilkan tepat 1.050 baris |
| 4. Stream | JSON Lines, laju, batas, dan penghentian | `kibul stream --laju 5 --maks 20` selesai sekitar 4 detik dengan 20 baris JSON sah |
| 5. Rilis 0.1 | README lengkap, kamus kolom, lisensi, dan uji pasang dari nol | Orang lain bisa memasang dari GitHub di Windows dengan mengikuti README |
| 6. Versi 0.2 | CSV berelasi dan penerbitan ke PyPI | `pip install kibul` berjalan. Nama `kibul` belum terpakai di PyPI per 19 Desember 2026 |
| 7. Sesuai kebutuhan | API, lalu Kafka | Dikerjakan hanya kalau ada pemakai nyata |

### Tes minimum

| Area | Yang dites |
|---|---|
| Aturan bisnis | Delapan aturan konsistensi untuk beberapa seed dan ukuran, termasuk `--jumlah 1` |
| Seed | Dua kali jalan menghasilkan byte yang sama. Seed berbeda menghasilkan data berbeda |
| Kedua bidang | Tes aturan yang sama dijalankan untuk fast food dan elektronik, ditambah kolom khususnya |
| Konfigurasi | Bidang contoh dari TOML di folder tes berjalan. Konfigurasi salah memberi pesan yang jelas |
| Tiap masalah | Jumlah sel atau baris tepat k, hanya kolom yang diizinkan berubah, dan sisanya sama dengan versi bersih |
| Gabungan masalah | Urutan opsi CLI tidak mengubah hasil, dan satu sel tidak terkena dua masalah |
| Stream | Setiap baris JSON sah, `--maks` tepat, laju dites dengan jam tiruan, dan penghentian rapi |
| Smoke test Windows | CI memasang paket di `windows-latest`, menjalankan batch kedua bidang dan stream singkat, lalu membaca hasilnya |

CI memakai Python 3.11 dan 3.14 di Windows dan Linux.

### Pemasangan lokal yang direncanakan

Perintah berikut baru berfungsi setelah fase 1 selesai. Dengan `uv`:

```powershell
git clone https://github.com/nairkivm/kibul.git
cd kibul
uv tool install .
kibul batch --jumlah 100
```

Dengan `pip` bawaan:

```powershell
git clone https://github.com/nairkivm/kibul.git
cd kibul
python -m venv .venv
.venv\Scripts\python -m pip install .
.venv\Scripts\kibul batch --jumlah 100
```

Di Linux, bagian `.venv\Scripts\` diganti menjadi `.venv/bin/`.

### Batas versi 0.1

Termasuk: dua bidang, satu CSV datar, lima jenis masalah, stream JSON Lines, dan TOML buatan pengguna.

Tidak termasuk: UI, API, Kafka, CSV berelasi, Excel atau Parquet, consumer, ETL, dashboard, penilaian latihan, dan skenario selain UMKM.

Batch disusun di memori. Target awalnya sampai 100.000 baris di laptop biasa, dan angka ini baru akan diukur di fase 1.

## 7. Asumsi

- Pengguna bisa menjalankan perintah terminal dan sudah punya Python atau `uv`.
- Nama kolom, opsi CLI, dan pesan memakai bahasa Indonesia.
- Setiap data mewakili satu toko.
- Harga tetap sepanjang periode dan pajak tidak dimodelkan.
- Nama layanan seperti GoFood, Tokopedia, dan BRI hanya contoh pilihan. Datanya tidak menggambarkan kinerja perusahaan tersebut.
- Nama pelanggan dibuat acak. Kemiripan dengan orang nyata adalah kebetulan.

## 8. Keputusan sebelum implementasi

1. **Apakah CSV berelasi boleh menunggu versi 0.2?** Rekomendasi: ya. Kalau kurikulum awal sudah mencakup SQL join, bentuk ini perlu masuk versi 0.1.
2. **Apakah nama kolom dan opsi CLI memakai bahasa Indonesia?** Rekomendasi: ya, karena sasarannya pelajar Indonesia. Mengubahnya setelah rilis akan merusak materi yang sudah memakainya.
3. **Apakah lisensinya MIT?** Rekomendasi: ya, karena singkat dan longgar untuk dipakai di kelas maupun proyek lain.

## Sumber

Diperiksa pada 19 Desember 2026.

- [Faker di PyPI](https://pypi.org/project/Faker/) dan [kode penyedia `id_ID`](https://github.com/joke2k/faker/tree/master/faker/providers)
- [fakedpy di PyPI](https://pypi.org/project/fakedpy/) dan [kode sumbernya](https://github.com/AryaWiratama26/fakedpy/blob/HEAD/fakedpy/generate.py)
- [Catatan seed Faker](https://fakepy.readthedocs.io/en/dev/seed.html) (salinan dokumentasi, bukan situs utamanya)
- [Versi Python yang didukung](https://www.python.org/downloads/)
