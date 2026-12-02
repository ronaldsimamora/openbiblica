🇮🇩 **Bahasa Indonesia** · 🇬🇧 [English](README.md)

# Openbiblica - Studi & Terjemahan Alkitab (Odoo 20)

Baca, pelajari, dan terjemahkan Alkitab di website Odoo Anda. Proyek Alkitab dengan kitab, pasal, dan ayat,
impor/ekspor USFM, teks sumber berdampingan, interlinear Ibrani dan Yunani dengan transliterasi dan frekuensi kata,
kamus Strong, pencarian, serta proyek tim untuk penerjemah.

Port Odoo 20 Community dari modul Odoo 14 **Openbiblica 1.4** ([openbiblica.com](https://www.openbiblica.com)),
dipublikasikan dengan izin penulisnya. Gratis, LGPL-3. English: [README.md](README.md).

Video tutorial: [Bahasa Indonesia](https://www.youtube.com/watch?v=9PK0p9n2ybM) · [English](https://www.youtube.com/watch?v=HEne-0YYgac)

**Panduan lengkap** instalasi sampai pemakaian, untuk Windows dan Ubuntu: [PANDUAN.md](PANDUAN.md)

[![Openbiblica untuk Odoo 20 - video tutorial](https://i.ytimg.com/vi/9PK0p9n2ybM/hqdefault.jpg)](https://www.youtube.com/watch?v=9PK0p9n2ybM)

## Fitur
- **Proyek Alkitab** di website (`/bibles`): kitab, pasal, dan ayat, dengan pemilik dan tim editor.
- **Impor / ekspor USFM**: unggah file `.usfm` / `.sfm` per kitab dan instal pasal demi pasal; ekspor proyek
  kembali ke USFM lalu unduh.
- **Sumber berdampingan**: hubungkan kitab dengan kitab sumber (misalnya Perjanjian Baru Yunani); halaman pasal dan
  ayat menampilkan keduanya, dan editor bisa menyalin teks sumber sebagai titik awal.
- **Interlinear Ibrani & Yunani**: setiap kata dengan transliterasi Latin, frekuensinya di Alkitab, dan arti dari
  kamus yang terhubung ke proyek.
- **Kamus**: kamus Strong Yunani dan Ibrani sudah termasuk; buat kamus dan arti Anda sendiri.
- **Pencarian**: ayat menurut kata kunci (per bahasa, Alkitab, kitab, atau pasal) dan kata kamus, dengan index trigram.
- **My Projects** (`/my/openbiblica`): proyek Alkitab dan kamus milik Anda atau tempat Anda menjadi anggota tim.
- **Back office**: aplikasi Openbiblica berisi Alkitab, kitab, pasal, ayat, kata, arti, bahasa, dan pengaturan user.

## Teks yang disertakan (openbiblica_odoo/data/)
| Teks | Kitab | Lisensi |
|---|---|---|
| unfoldingWord® Hebrew Bible | 39 (Perjanjian Lama) | CC BY-SA 4.0 |
| unfoldingWord® Greek New Testament | 27 (Perjanjian Baru) | CC BY-SA 4.0 |
| World English Bible (WEB) | 81 (termasuk deuterokanonika) | Public domain |
| Alkitab Indonesia | 66 (Perjanjian Lama & Baru) | Dari Openbiblica 1.4, dengan izin penulisnya |
| Alkitab Tanpa Ragi | 1 (Matius) | Dari Openbiblica 1.4, dengan izin penulisnya |
| Kamus Strong Yunani & Ibrani (Open Scriptures) | - | CC BY-SA |

Sumber dan atribusi: [openbiblica_odoo/data/README.md](openbiblica_odoo/data/README.md).

## Instalasi
1. Salin folder `openbiblica_odoo` ke addons path Odoo 20 Anda.
2. Pasang paket Python di Python milik Odoo: `pip install transliterate`.
   Untuk installer Windows, jalankan PowerShell sebagai administrator:
   `& "C:\Program Files\Odoo 20.0.xxxxxxxx\python\python.exe" -m pip install --no-user transliterate`
3. Restart Odoo, klik **Apps > Update Apps List**, cari "Openbiblica" (nama teknis `openbiblica_odoo`), lalu klik **Install**
   (Website dan Portal ikut terpasang).

## Memuat Alkitab dan kamus
**Dari website** (setiap user yang login, untuk proyeknya sendiri):
1. **My Projects > Create New** (Bible): isi nama dan bahasa, lalu **Add New** kitab dan unggah file USFM-nya.
2. Di halaman kitab klik **Install USFM**; halaman akan menginstal kitab pasal demi pasal.
3. **My Projects > Create New** (Dictionary): pilih bahasa sumber dan tujuan, unggah `openbiblica_odoo/data/greek.js.txt` atau
   `openbiblica_odoo/data/hebrew.js.txt`, lalu **Install Dictionary**.

**Semua sekaligus** (sekitar 3 menit untuk ~101.000 ayat dan kedua kamus), lewat Odoo shell:

```
python odoo-bin shell -c odoo.conf -d <database> --no-http < openbiblica_odoo/scripts/load_all_data.py
```

Untuk installer Windows, `openbiblica_odoo/scripts/create_ready_db.ps1` (PowerShell sebagai administrator) membuat database baru,
menginstal modul, dan memuat semua data sekaligus. Skrip ini menanyakan password admin database baru.

## Cara pakai
- **Membaca**: `/bibles` > Alkitab > kitab > pasal (10 ayat per halaman) > ayat. Ayat Ibrani dan Yunani menampilkan
  kata-kata interlinear; toolbar menampilkan atau menyembunyikan kolom sumber.
- **Menerjemahkan**: buat proyek Alkitab, lalu di halaman kitab pakai **Add New Source** untuk memilih kitab sumber
  (dan kamus). Ayat kosong dibuat di samping sumbernya; klik **Edit Mode** untuk menulis terjemahan, menyalin teks
  sumber, atau mengatur urutan dan menghapus ayat.
- **Tim**: pemilik menambahkan anggota tim lewat email di halaman proyek. Anggota tim bisa mengedit; hanya pemilik
  yang bisa menghapus proyek atau mengatur tim.
- **Frekuensi kata**: administrator mencentang *Allow Word Mapping* di **Openbiblica > Configuration > User
  Settings** lalu membuka `/wordmapping/` (loader massal sudah memetakan teks Ibrani dan Yunani).

## User dan hak akses
- Pengunjung dan user portal bisa membaca semuanya; membuka halaman tidak pernah menulis ke database.
- Perubahan di website (tambah, edit, hapus, instal, salin, ubah urutan) dicek terhadap pemilik dan tim proyek,
  dan berupa request POST yang dilindungi token CSRF Odoo.
- User portal tidak bisa mengubah data lewat API; user internal (back office) punya akses penuh ke menu Openbiblica.

## Perubahan dari Odoo 14
Dipindahkan ke API Odoo 20 (`ir.access`, `models.Constraint`, `BinaryBytes`, rute `jsonrpc`, `t-out`, Bootstrap 5,
view `<list>`, frontend JavaScript biasa). Port ini juga memperbaiki rute dan template yang hilang atau error di
versi 1.4, urutan ayat pada pasal yang punya judul, CSRF pada link yang mengubah data, akses tulis API untuk user
portal, dan pembuatan kata saat halaman dibuka; serta menambahkan index database (halaman pasal dan penghapusan
tetap cepat dengan 100.000+ ayat) dan loader massal.

## Dukungan
Pertanyaan dan laporan bug: mr.ronald.simamora@gmail.com atau issues di repository ini.

## Lisensi
Kode: LGPL-3 ([LICENSE](LICENSE)). Modul asli © Openbiblica; port Odoo 20 oleh Ronald Simamora.
Teks Alkitab dan kamus memakai lisensinya masing-masing: lihat [openbiblica_odoo/data/README.md](openbiblica_odoo/data/README.md).
