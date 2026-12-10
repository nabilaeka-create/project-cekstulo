# CekStulo

Web berbasis Python untuk mengecek keramaian Student Lounge (Stulo) Fasilkom UI
secara real-time, supaya mahasiswa tahu lantai mana yang masih lega.

## Latar Belakang
Jeda kuliah 1-2 jam membuat banyak mahasiswa menunggu dan mengerjakan tugas
di Stulo (lantai 5 dan lantai 1), yang sering penuh. Mahasiswa tidak tahu
kondisi Stulo sebelum tiba di lokasi, sehingga waktu luang habis untuk
berpindah lantai dan mencari tempat.

## Validasi Awal (Survei Singkat)
Untuk melihat apakah masalah ini dirasakan mahasiswa, kami menyebarkan
survei singkat lewat Google Form pada 9-10 Desember 2026. Survei diisi oleh
5 responden, seluruhnya mahasiswa angkatan 2026.

* 4 dari 5 responden pernah tidak kebagian tempat duduk di Stulo dalam
  sebulan terakhir (satu di antaranya lebih dari 5 kali).
* 4 dari 5 menilai hal itu mengganggu (skor 4-5 dari 5, rata-rata 4,2).
* 4 dari 5 biasanya baru mengetahui kondisi Stulo setelah melihat
  langsung ke lokasi.
* Saat Stulo penuh, 3 responden mencari tempat lain di kampus, 1 pindah ke
  lantai lain, dan 1 pulang.
* Waktu yang terbuang per kejadian umumnya singkat: 4 dari 5 menjawab
  kurang dari 5 menit, 1 responden menjawab 11-20 menit.
* 5 dari 5 menilai aplikasi seperti CekStulo berguna (skor 5 dari 5).
* Kesediaan check-in dan check-out: 2 menjawab ya, 3 menjawab mungkin,
  dan tidak ada yang menjawab tidak. Alasan keraguan: sering lupa (2) dan
  merepotkan (1).
* Fitur yang paling dibutuhkan: status keramaian per lantai (4), saran
  lantai yang lebih lega (4), grafik jam ramai (4), dan prediksi jam
  ramai (2).
* Masukan responden: pantau juga kantin dan ruang kelas yang sedang tidak
  terpakai.

Hasil survei memengaruhi keputusan desain: check-out otomatis setelah 2
jam (karena sebagian responden sering lupa), check-in lewat satu tombol,
dan rekomendasi lantai yang lebih lega.

Catatan: jumlah responden sedikit dan berasal dari satu angkatan, sehingga
hasil ini hanya gambaran awal.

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
check-in dilakukan lewat tombol di halaman web.

## Pengembangan Lanjutan
Variasi jenis grafik (misalnya grafik batang), prediksi jam ramai dari
riwayat, pop-up lanjutkan sesi, check-in lewat QR code, perluasan ke lokasi
lain seperti kantin dan ruang kelas kosong (sesuai masukan responden survei),
dan publikasi agar bisa dibuka dari HP.

## Anggota Kelompok (DDP1 Kelas A, Kelompok 2 - RAI)
* Nabila Eka Putri (nabilaeka-create): penetapan dasar file dan logika
  yang akan digunakan, check-out, penutupan sesi, rekomendasi lokasi,
  pembuatan Google Form survei
* Nara Kissya Guanda (narakissya-cell): status keramaian, analitik,
  aset desain, edit video
* Dieter Tobias Tondang (dietert21): check-in, video demonstrasi
