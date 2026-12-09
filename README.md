# CekStulo

Web berbasis Python untuk mengecek keramaian Student Lounge (Stulo) Fasilkom UI
secara real-time, supaya mahasiswa tahu lantai mana yang masih lega.

## Latar Belakang
Jeda kuliah 1-2 jam membuat banyak mahasiswa menunggu dan mengerjakan tugas
di Stulo (lantai 5 dan lantai 1), yang sering penuh. Mahasiswa tidak tahu
kondisi Stulo sebelum tiba di lokasi, sehingga waktu luang habis untuk
berpindah lantai dan mencari tempat.

## Fitur
* **Check-in** per lantai. Pengguna dikenali lewat cookie (tanpa login),
  dan satu perangkat hanya boleh punya satu sesi aktif.
* **Check-out** manual, atau otomatis setelah 2 jam jika lupa.
* **Status keramaian** per lantai: Sepi (kurang dari 15 orang), Sedang
  (15-29 orang), Ramai (30 orang atau lebih).
* **Rekomendasi lokasi**: saat ada lantai Ramai, aplikasi menyarankan
  lantai yang lebih sepi.
* **Analitik**: grafik garis rata-rata check-in per jam untuk tiap lantai,
  dan rata-rata durasi sesi pengguna (dari check-out manual).

## Teknologi dan Dependensi
Python 3.10 atau lebih baru, Flask, SQLite (modul `sqlite3` bawaan Python),
Jinja2, Bootstrap dan Google Fonts (lewat CDN, jadi tampilan butuh koneksi
internet), serta matplotlib untuk grafik. Daftar lengkap ada di
`requirements.txt`.

## Cara Menjalankan
1. Clone repo dan masuk ke foldernya:
   ```
   git clone https://github.com/nabilaeka-create/project-cekstulo.git
   cd project-cekstulo
   ```
2. Buat dan aktifkan virtual environment:
   ```
   python -m venv venv
   venv\Scripts\activate
   ```
   Jika PowerShell memblokir script, jalankan sekali:
   `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`
3. Install dependensi:
   ```
   pip install -r requirements.txt
   ```
4. Buat database lokal:
   ```
   python init_db.py
   ```
5. Jalankan aplikasi, lalu buka http://127.0.0.1:5000
   ```
   python app.py
   ```

## Cara Mencoba
* Halaman **Keramaian** (`/`) menampilkan status, rekomendasi, dan grafik.
* Halaman **Check-in** (`/checkin`) untuk check-in dan check-out.
* Tiap browser dianggap pengguna berbeda. Untuk mensimulasikan banyak
  pengguna, buka beberapa browser atau jendela incognito.
* Batas status Sepi, Sedang, dan Ramai ada di fungsi `klasifikasi_keramaian`
  di `app.py` dan bisa dikecilkan untuk keperluan demo.
* Grafik dibuat otomatis dari riwayat check-in saat halaman utama dibuka,
  sehingga kosong sampai ada data check-in.

## Struktur Folder
```
app.py             route Flask dan logika (status, check-in, check-out,
                   rekomendasi, analitik)
schema.sql         rancangan tabel lokasi dan checkin
init_db.py         membuat cekstulo.db dari schema.sql
templates/         halaman HTML (base, index, checkin)
static/            logo, gambar tiket, dan grafik hasil generate
requirements.txt   daftar dependensi
```

## Arsitektur Singkat
Browser mengirim permintaan ke route Flask di `app.py`. Route membaca atau
menulis data di SQLite (`cekstulo.db`), lalu hasilnya dirender oleh template
HTML dan dikirim kembali ke browser. Sesi yang lewat 2 jam ditutup otomatis
oleh `tutup_kadaluarsa()` setiap kali halaman dibuka.

## Perubahan Rencana
Berdasarkan arahan asisten dosen pembimbing, aplikasi tidak dipublikasikan
dan dijalankan secara lokal. Data tersimpan di `cekstulo.db` masing-masing
laptop. Check-in lewat QR code tidak dikerjakan karena keterbatasan waktu;
  check-in dilakukan lewat
tombol di halaman web.

## Pengembangan Lanjutan
Variasi jenis grafik (misalnya grafik batang), prediksi jam ramai dari
riwayat, pop-up lanjutkan sesi, check-in lewat QR code, dan publikasi
agar bisa dibuka dari HP.

## Anggota Kelompok (DDP1 Kelas A, Kelompok 2 - RAI)
* Nabila Eka Putri (nabilaeka-create): penetapan dasar file dan logika
  yang akan digunakan, check-out, penutupan sesi, rekomendasi lokasi
* Nara Kissya Guanda (narakissya-cell): status keramaian, analitik,
  aset desain, edit video
* Dieter Tobias Tondang (dietert21): check-in, video demonstrasi