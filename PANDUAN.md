# Panduan Openbiblica untuk Odoo 20

Diperbarui 2 Desember 2026 · modul `openbiblica_odoo` versi 20.0.1.4.3 · [README](README.id.md)

## Daftar isi

- [Pengantar](#pengantar)
- [Kebutuhan sistem](#kebutuhan-sistem)
- [Langkah 1: Mendapatkan modul](#langkah-1-mendapatkan-modul)
- [Langkah 2: Memasang paket Python transliterate](#langkah-2-memasang-paket-python-transliterate)
- [Langkah 3: Menginstal modul di Odoo](#langkah-3-menginstal-modul-di-odoo)
- [Langkah 4: Memuat Alkitab dan kamus](#langkah-4-memuat-alkitab-dan-kamus)
- [Instalasi di Ubuntu](#instalasi-di-ubuntu)
- [Langkah 5: Mengatur user dan hak akses](#langkah-5-mengatur-user-dan-hak-akses)
- [Cara pakai](#cara-pakai)
- [Pemecahan masalah](#pemecahan-masalah)
- [Upgrade, backup, lisensi, dan dukungan](#upgrade-backup-lisensi-dan-dukungan)

## Pengantar

Panduan ini membawa Anda dari Odoo 20 yang masih kosong sampai Openbiblica siap dipakai: modul terpasang, Alkitab dan kamus termuat, dan user bisa membaca serta menerjemahkan. Seluruh prosesnya sekitar 15 menit, ditambah ±3 menit untuk memuat semua data.

Openbiblica adalah aplikasi gratis (LGPL-3) untuk membaca, mempelajari, dan menerjemahkan Alkitab di website Odoo. Nama teknis modulnya `openbiblica_odoo`; ini port Odoo 20 dari modul Openbiblica 1.4 untuk Odoo 14.

Yang bisa dilakukan:

- Proyek Alkitab di website (`/bibles`): kitab, pasal, dan ayat, dengan pemilik dan tim editor.
- Interlinear Ibrani dan Yunani: setiap kata dengan transliterasi Latin, frekuensi, dan artinya.
- Kamus Strong Yunani dan Ibrani, plus kamus buatan sendiri.
- Menerjemahkan ayat demi ayat di samping teks sumber.
- Impor dan ekspor file USFM, format standar teks Alkitab.
- Pencarian ayat dan kata kamus.

Panduan ini ditulis untuk administrator yang memasang Odoo di Windows dengan installer resmi. Pengguna Ubuntu bisa langsung ke bagian [Instalasi di Ubuntu](#instalasi-di-ubuntu); untuk Docker langkahnya sama, hanya perintah `pip` dan lokasi foldernya yang berbeda.

Video tutorial singkat: [Bahasa Indonesia](https://www.youtube.com/watch?v=9PK0p9n2ybM) · [English](https://www.youtube.com/watch?v=HEne-0YYgac).

## Kebutuhan sistem

Anda butuh Odoo 20 Community yang sudah berjalan dan akses administrator ke komputernya.

| Kebutuhan | Keterangan |
| --- | --- |
| Odoo | 20 Community (installer Windows, Linux, atau Docker) |
| Modul Odoo | Website dan Portal (ikut terpasang otomatis) |
| Paket Python | `transliterate` (untuk transliterasi Ibrani dan Yunani) |
| Hak akses | Administrator Windows (untuk `pip` dan restart service) dan admin Odoo |
| Ruang disk | ±30 MB untuk modul + ±150 MB database bila semua data dimuat |
| Browser | Chrome, Edge, atau Firefox versi terbaru |

Semua contoh perintah di panduan ini memakai lokasi installer `C:\Program Files\Odoo 20.0.20261026`. Ganti angka versinya sesuai folder Odoo di komputer Anda.

## Langkah 1: Mendapatkan modul

Unduh folder `openbiblica_odoo`, lalu taruh di folder addons yang dibaca Odoo.

**Pilihan A: dari Odoo Apps Store**

1. Buka [apps.odoo.com/apps/modules/20.0/openbiblica_odoo](https://apps.odoo.com/apps/modules/20.0/openbiblica_odoo).
2. Klik **Download** (gratis), lalu ekstrak file ZIP-nya. Hasilnya folder `openbiblica_odoo`.

**Pilihan B: dari GitHub**

1. Buka [github.com/ronaldsimamora/openbiblica](https://github.com/ronaldsimamora/openbiblica) (branch `20.0`).
2. Klik **Code → Download ZIP** dan ekstrak, atau jalankan `git clone -b 20.0 https://github.com/ronaldsimamora/openbiblica.git`.
3. Yang dipakai hanya folder `openbiblica_odoo` di dalamnya.

**Menaruh di addons path**

1. Buat folder untuk modul tambahan, misalnya `C:\odoo-addons`, lalu salin folder `openbiblica_odoo` ke dalamnya.
2. Buka `C:\Program Files\Odoo 20.0.20261026\server\odoo.conf` dengan Notepad yang dijalankan sebagai administrator.
3. Tambahkan folder itu di baris `addons_path`, dipisah koma, lalu simpan:

```
addons_path = C:\Program Files\Odoo 20.0.20261026\server\odoo\addons,C:\odoo-addons
```

Pastikan isinya langsung `C:\odoo-addons\openbiblica_odoo\__manifest__.py`, bukan folder yang bertingkat dua.

## Langkah 2: Memasang paket Python transliterate

Paket `transliterate` harus dipasang ke Python milik Odoo, bukan Python lain di komputer. Tanpa paket ini Odoo menolak instalasi dengan pesan *external dependency is not met: transliterate*.

**Installer Windows**

1. Buka PowerShell dengan klik kanan → **Run as administrator**. Ini wajib: tanpa hak admin, pip diam-diam memasang paket ke folder user Anda, yang tidak terbaca oleh service Odoo.
2. Jalankan:

```
& "C:\Program Files\Odoo 20.0.20261026\python\python.exe" -m pip install --no-user transliterate
```

3. Cek hasilnya. Baris `Location` harus diawali `C:\Program Files\Odoo 20.0...`, bukan `AppData`:

```
& "C:\Program Files\Odoo 20.0.20261026\python\python.exe" -m pip show transliterate
```

**Docker**: jalankan `pip install transliterate` di environment Python yang menjalankan Odoo (di Docker: di dalam container Odoo, lalu buat ulang image agar tidak hilang).

**Ubuntu 24.04**: perintahnya berbeda (perlu opsi `--break-system-packages`), lihat bagian [Instalasi di Ubuntu](#instalasi-di-ubuntu).

## Langkah 3: Menginstal modul di Odoo

Setelah Odoo di-restart, modul muncul di menu Apps dan bisa diinstal dengan satu klik.

1. Restart service Odoo di PowerShell administrator, supaya Odoo membaca `addons_path` dan paket Python yang baru:

```
Restart-Service odoo-server-20.0
```

2. Buka Odoo di browser dan login sebagai admin. Kalau server punya beberapa database, sertakan nama database-nya, misalnya `http://localhost:8069/web/login?db=nama_database`.
3. Aktifkan **Developer Mode**: **Settings →** gulir ke bawah → **Activate the developer mode**.
4. Buka **Apps → Update Apps List → Update**.
5. Hapus filter *Apps* di kolom pencarian, ketik **Openbiblica**, lalu klik **Activate** (atau **Install**) pada kartu *Openbiblica - Bible Study & Translation*.

Instalasi memakan 1–3 menit, karena modul Website dan Portal ikut terpasang. Setelah selesai, muncul aplikasi **Openbiblica** di menu utama, dan menu **Biblicas**, **Dictionaries**, serta **My Projects** di website.

## Langkah 4: Memuat Alkitab dan kamus

Modul baru masih kosong. Cara tercepat adalah loader massal, yang memuat kelima Alkitab (±101.000 ayat) dan dua kamus Strong dalam ±3 menit.

| Cara | Cocok untuk | Waktu |
| --- | --- | --- |
| A. Loader massal | Admin yang ingin semua data sekaligus | ±3 menit |
| B. Database siap pakai (Windows) | Instalasi baru dari nol, database terpisah | ±5 menit |
| C. Lewat website | User yang hanya butuh satu kitab atau Alkitab sendiri | beberapa menit per kitab |

**A. Loader massal (database yang sudah ada)**

Jalankan di PowerShell administrator, ganti `nama_database`:

```
cd "C:\Program Files\Odoo 20.0.20261026\server"
Get-Content -Raw C:\odoo-addons\openbiblica_odoo\scripts\load_all_data.py | ..\python\python.exe odoo-bin shell -c odoo.conf -d nama_database --no-http
```

Di akhir muncul daftar Alkitab beserta jumlah ayatnya dan tulisan `OPENBIBLICA DATA LOADED`. Loader aman dijalankan ulang: data yang sudah ada dilewati.

**B. Database baru siap pakai (installer Windows)**

```
powershell -ExecutionPolicy Bypass -File C:\odoo-addons\openbiblica_odoo\scripts\create_ready_db.ps1
```

Skrip ini menanyakan password admin, lalu membuat database `openbiblica` (bahasa Indonesia), menginstal modul, dan memuat semua data. Opsi tambahan: `-DbName nama_lain`, `-Language en_US`. Skrip ini mengasumsikan modul terpasang dengan nama `openbiblica_odoo`.

**C. Lewat website**

1. Buka **My Projects → Create New** (bagian Bible), isi nama dan bahasa, lalu **Save**.
2. Di halaman Alkitab, isi nama kitab dan klik **Add New**; unggah file `.usfm` dari folder `openbiblica_odoo\data\...`, lalu **Save**.
3. Di halaman kitab klik **Install USFM**. Halaman akan berjalan sendiri pasal demi pasal sampai kembali ke halaman kitab.
4. Kamus: **My Projects → Create New** (bagian Dictionary), pilih bahasa sumber dan tujuan, unggah `data\greek.js.txt` atau `data\hebrew.js.txt`, lalu klik **Install Dictionary** (±1 menit).

## Instalasi di Ubuntu

Di Ubuntu, langkah 1–4 di atas dikerjakan lewat terminal dengan paket resmi Odoo 20. Paket `.deb` Odoo 20 hanya mendukung **Ubuntu 24.04 (Noble)** ([dokumentasi Odoo](https://www.odoo.com/documentation/20.0/administration/on_premise/packages.html)). Setelah bagian ini, lanjutkan ke Langkah 5.

**1. Pasang PostgreSQL dan Odoo 20** (lewati bila Odoo sudah terpasang)

```
sudo apt update
sudo apt install -y postgresql python3-pip git
wget -q -O - https://nightly.odoo.com/odoo.key | sudo gpg --dearmor -o /usr/share/keyrings/odoo-archive-keyring.gpg
echo 'deb [signed-by=/usr/share/keyrings/odoo-archive-keyring.gpg] https://nightly.odoo.com/20.0/nightly/deb/ ./' | sudo tee /etc/apt/sources.list.d/odoo.list
sudo apt update
sudo apt install -y odoo
```

Paket ini membuat service `odoo`, user sistem `odoo`, konfigurasi `/etc/odoo/odoo.conf`, dan log `/var/log/odoo/odoo-server.log`. Odoo langsung berjalan di port 8069.

**2. Pasang paket Python transliterate**

Ubuntu 24.04 melindungi Python sistem (aturan PEP 668), jadi pip butuh opsi `--break-system-packages`:

```
sudo pip3 install --break-system-packages transliterate
python3 -c "import transliterate; print('ok')"
```

Kalau Odoo Anda dipasang dari source di virtualenv, cukup jalankan `pip install transliterate` di virtualenv itu.

**3. Taruh modul di addons path**

```
sudo mkdir -p /opt/odoo-addons
cd /tmp && git clone -b 20.0 --depth 1 https://github.com/ronaldsimamora/openbiblica.git
sudo cp -r /tmp/openbiblica/openbiblica_odoo /opt/odoo-addons/
sudo chown -R odoo:odoo /opt/odoo-addons
```

Buka `/etc/odoo/odoo.conf` (`sudo nano /etc/odoo/odoo.conf`) dan ubah baris `addons_path` menjadi:

```
addons_path = /usr/lib/python3/dist-packages/odoo/addons,/opt/odoo-addons
```

**4. Restart dan instal modul**

```
sudo systemctl restart odoo
sudo systemctl status odoo --no-pager
```

Lalu instal **Openbiblica** dari browser persis seperti Langkah 3 (mulai dari butir 2): `http://alamat-server:8069`, aktifkan Developer Mode, **Update Apps List**, cari Openbiblica, klik **Activate**.

**5. Muat Alkitab dan kamus**

Jalankan loader sebagai user `odoo`, supaya file tersimpan di filestore yang sama dengan service (`/var/lib/odoo`). Ganti `nama_database`:

```
sudo -u odoo odoo shell -c /etc/odoo/odoo.conf -d nama_database --no-http < /opt/odoo-addons/openbiblica_odoo/scripts/load_all_data.py
```

Untuk membuat database baru yang siap pakai sekaligus (pengganti skrip PowerShell di Windows):

```
sudo -u odoo odoo db -c /etc/odoo/odoo.conf init --language id_ID --country ID openbiblica
sudo -u odoo odoo -c /etc/odoo/odoo.conf -d openbiblica -i openbiblica_odoo --stop-after-init
sudo -u odoo odoo shell -c /etc/odoo/odoo.conf -d openbiblica --no-http < /opt/odoo-addons/openbiblica_odoo/scripts/load_all_data.py
```

Database baru ini memakai login `admin` dengan password `admin`. **Segera ganti password-nya** setelah login (avatar kanan atas → *My Preferences* → *Change Password*).

**Pemecahan masalah khusus Ubuntu**

- Log: `sudo tail -f /var/log/odoo/odoo-server.log` atau `sudo journalctl -u odoo -f`.
- Modul tidak muncul: pastikan `/opt/odoo-addons/openbiblica_odoo/__manifest__.py` ada, pemiliknya user `odoo`, lalu restart service.
- Port 8069 tidak bisa diakses dari komputer lain: buka firewall dengan `sudo ufw allow 8069/tcp`.

## Langkah 5: Mengatur user dan hak akses

Pengunjung tanpa login sudah bisa membaca semuanya. Untuk membuat proyek atau menerjemahkan, seseorang perlu akun user.

| Jenis user | Bisa | Cara membuat |
| --- | --- | --- |
| Pengunjung (tanpa login) | Membaca Alkitab, kamus, dan mencari | - |
| User portal (penerjemah) | Membaca, membuat proyek sendiri, menerjemahkan di proyek miliknya atau timnya | Settings → Users → New, *User Type* = Portal; atau aktifkan pendaftaran mandiri di Website → Configuration → Settings |
| User internal (staf) | Semua yang di atas, plus menu Openbiblica di back office | Settings → Users → New, *User Type* = Internal User |
| Administrator | Semua, termasuk izin word mapping | User dengan hak Settings |

**Izin word mapping** (menghitung frekuensi kata untuk teks baru):

1. Buka **Openbiblica → Configuration → User Settings**.
2. Buka user yang diberi izin, centang **Allow Word Mapping**, lalu simpan.
3. User itu membuka `/wordmapping/` di website; halaman menghitung ayat yang belum dipetakan sampai selesai.

Loader massal sudah memetakan teks Ibrani dan Yunani, jadi langkah ini hanya perlu untuk Alkitab yang ditambahkan belakangan.

## Cara pakai

Semua pekerjaan sehari-hari dilakukan di website Odoo; back office hanya untuk administrasi data.

**Membaca**

1. Buka menu **Biblicas** (`/bibles`), pilih Alkitab, lalu kitab, pasal, dan ayat. Satu halaman pasal berisi 10 ayat.
2. Pada ayat Ibrani dan Yunani tampil kata-kata interlinear: transliterasi (biru), kata asli, frekuensi (merah, klik untuk mencari ayat lain yang memakainya), dan arti dari kamus.
3. Tombol **Show Source / Hide Source** di toolbar menampilkan atau menyembunyikan kolom sumber.

**Mencari**

- **Search Bible**: pilih bahasa, Alkitab, kitab, atau pasal (opsional), ketik kata kunci, lalu **Search**. Memilih ayat di dropdown langsung membuka ayat itu.
- **Search Dictionary**: pilih bahasa sumber, bahasa tujuan, dan kamus, lalu ketik kata.

**Membuat proyek terjemahan**

1. **My Projects → Create New**: isi nama proyek dan bahasa terjemahan (klik *My language is not in the list* untuk bahasa baru).
2. Di halaman proyek, isi nama kitab dan klik **Add New**, lalu **Save**.
3. Di halaman kitab klik **Add New Source**, pilih bahasa, Alkitab, dan kitab sumber (misalnya Titus dari Greek New Testament), dan bila perlu kamusnya, lalu **Add**. Semua pasal dan ayat kosong dibuat otomatis di samping sumbernya.

**Menerjemahkan**

1. Buka pasal di proyek Anda, lalu klik **Edit Mode** di toolbar.
2. Tulis terjemahan di kotak tiap ayat dan klik **Edit** untuk menyimpan. **Up** / **Down** mengubah urutan, **Remove** menghapus ayat.
3. Tombol **Copy** di kolom sumber menyalin teks sumber sebagai titik awal.
4. Klik **View Mode** untuk melihat hasilnya seperti pembaca.

**Tim**

Pemilik proyek menambahkan anggota tim lewat email mereka di halaman proyek (*Add New Team*). Anggota tim bisa mengedit; hanya pemilik yang bisa menghapus proyek atau mengatur tim.

**Impor dan ekspor USFM**

- Impor: unggah file USFM per kitab lewat **Edit** kitab, lalu klik **Install USFM**.
- Ekspor: di halaman kitab klik **Save to … USFM**, lalu **Download … USFM** untuk mengunduh filenya.

## Pemecahan masalah

Hampir semua masalah instalasi berasal dari paket Python yang terpasang di tempat yang salah, atau Odoo yang belum di-restart.

| Gejala | Penyebab | Solusi |
| --- | --- | --- |
| *External dependency is not met: transliterate* | Paket belum terpasang, atau terpasang di folder user (`AppData`) yang tidak dibaca service | Ulangi Langkah 2 di PowerShell **Run as administrator** dengan `--no-user`, lalu restart service |
| `pip` error *Fatal error in launcher* | `pip` yang terpanggil milik Python lain | Pakai `python.exe -m pip` dari folder Python Odoo, seperti di Langkah 2 |
| Modul tidak muncul di Apps | `addons_path` salah, Odoo belum di-restart, atau daftar Apps belum di-update | Cek `addons_path` (Langkah 1), restart service, lalu **Update Apps List**; hapus filter *Apps* saat mencari |
| Error *No such file or directory* saat install, padahal file sudah ada | Odoo masih memakai isi manifest lama di memori | Restart service Odoo lalu coba lagi |
| Halaman *Not Found: No database is selected* | Server punya beberapa database dan browser belum memilih | Buka `http://localhost:8069/web/login?db=nama_database` sekali; setelah itu `/bibles` dan `/my/openbiblica` terbuka normal |
| Tombol hapus/edit tidak bereaksi atau error 400 | Sesi kedaluwarsa (token keamanan CSRF tidak cocok) | Muat ulang halaman, login lagi, lalu ulangi |
| Install USFM berhenti di tengah | Koneksi atau tab browser tertutup | Buka halaman kitab dan klik **Continue Install … USFM** |
| `/wordmapping/` lama sekali | Halaman memetakan satu ayat per langkah untuk semua Alkitab yang belum dipetakan | Biarkan tab tetap terbuka; untuk banyak data, pakai loader massal yang memetakan sekaligus |
| Arti kamus hanya muncul di sebagian kata | Kata di ayat berbentuk berimbuhan (dan bertanda kantilasi untuk Ibrani), sedangkan kamus Strong memakai bentuk dasar | Bukan error: pencocokan memang per bentuk kata, sama seperti di Openbiblica 1.4 |

Masalah lain: lihat log di `C:\Program Files\Odoo 20.0.20261026\server\odoo-server.log` dan cari baris `ERROR` atau `Traceback`.

## Upgrade, backup, lisensi, dan dukungan

Selalu backup database sebelum meng-upgrade modul.

**Backup**

1. Buka `http://localhost:8069/web/database/manager`.
2. Klik **Backup** di database Anda, pilih format **zip (includes filestore)**, lalu simpan filenya.

**Upgrade ke versi baru**

1. Ganti isi folder `openbiblica_odoo` dengan versi baru (dari Apps Store atau `git pull` di branch `20.0`).
2. Restart service: `Restart-Service odoo-server-20.0`.
3. Buka **Apps**, cari **Openbiblica**, buka menu ⋮ pada kartunya, lalu klik **Upgrade**.

Data Alkitab, kamus, dan proyek tetap aman saat upgrade. Jangan memasang `openbiblica_odoo` di database yang sudah berisi modul lama bernama `openbiblica`, karena keduanya memakai tabel yang sama.

**Lisensi**

- Kode modul: LGPL-3. Modul asli © Openbiblica; port Odoo 20 oleh Ronald Simamora, dipublikasikan dengan izin penulis aslinya.
- Teks Alkitab dan kamus memakai lisensinya masing-masing: unfoldingWord® Hebrew Bible dan Greek New Testament (CC BY-SA 4.0), World English Bible (public domain), kamus Strong dari Open Scriptures (CC BY-SA), serta Alkitab Indonesia dan Alkitab Tanpa Ragi dari data Openbiblica 1.4 dengan izin penulisnya. Rincian ada di [`openbiblica_odoo/data/README.md`](openbiblica_odoo/data/README.md).

**Dukungan**

- Email: mr.ronald.simamora@gmail.com
- Kode dan laporan bug: [github.com/ronaldsimamora/openbiblica](https://github.com/ronaldsimamora/openbiblica)
- Halaman aplikasi: [apps.odoo.com/apps/modules/20.0/openbiblica_odoo](https://apps.odoo.com/apps/modules/20.0/openbiblica_odoo)
