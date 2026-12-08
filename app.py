import sqlite3
import uuid
from datetime import datetime, timezone, timedelta
from flask import Flask, render_template, request, redirect, url_for, make_response
import matplotlib
matplotlib.use("Agg")   # grafik disimpan sebagai gambar, tanpa membuka jendela
import matplotlib.pyplot as plt

app = Flask(__name__)


# =====================================================================
# 1. DASAR APP
# =====================================================================

WIB = timezone(timedelta(hours=7))
DURASI_SESI = timedelta(hours=2)   # batas sesi sebelum otomatis dianggap keluar

def klasifikasi_keramaian(jumlah):
    # Mengubah jumlah pengguna aktif menjadi label "Sepi/Sedang/Ramai".
    if jumlah < 15:
        return "Sepi"
    elif jumlah < 30:
        return "Sedang"
    else:
        return "Ramai"

# =====================================================================
# Fitur Tambahan: REKOMENDASI
# =====================================================================

def buat_rekomendasi(lokasi):
    # lokasi: daftar dictionary berisi nama, jumlah_checkin, dan status.
    penuh = [l for l in lokasi if l["status"] == "Ramai"]
    if not penuh:
        return None   # tidak ada yang ramai, tidak perlu saran

    kandidat = [l for l in lokasi if l["status"] != "Ramai"]
    if not kandidat:
        return {
            "jenis": "semua_ramai",
            "pesan": "Semua lantai sedang ramai. Coba cek lagi beberapa saat lagi.",
        }

    terbaik = min(kandidat, key=lambda l: l["jumlah_checkin"])
    nama_penuh = " dan ".join(l["nama"] for l in penuh)
    return {
        "jenis": "saran",
        "pesan": f"{nama_penuh} sedang ramai. {terbaik['nama']} lebih sepi "
                 f"({terbaik['jumlah_checkin']} orang aktif).",
    }

def get_db():
    # Membuka koneksi ke database. Dipanggil di awal setiap route.
    con = sqlite3.connect("cekstulo.db")
    con.row_factory = sqlite3.Row            # hasil query bisa dibaca per nama kolom
    con.execute("PRAGMA foreign_keys = ON")  # lokasi_id harus merujuk lokasi yang ada
    return con

def sekarang():
    # Waktu saat ini, format YYYY-MM-DD HH:MM:SS dalam WIB.
    # Semua waktu di database WAJIB memakai format ini.
    return datetime.now(WIB).strftime("%Y-%m-%d %H:%M:%S")

# =====================================================================
# 2. STATUS KERAMAIAN
# =====================================================================

@app.route("/")
def home():
    con = get_db()
    tutup_kadaluarsa(con) #sesi lewat 2 jam tidak terhitung

    rows = con.execute(
        """SELECT l.id, l.nama, COUNT(c.id) AS jumlah_aktif
           FROM lokasi l
           LEFT JOIN checkin c
             ON c.lokasi_id = l.id AND c.waktu_keluar IS NULL
           GROUP BY l.id, l.nama
           ORDER BY l.id"""
    ).fetchall()

    lokasi = []
    for r in rows:
        jumlah = r["jumlah_aktif"]
        lokasi.append({
            "id": r["id"],
            "nama": r["nama"],
            "jumlah_checkin": jumlah,
            "status": klasifikasi_keramaian(jumlah),
        }) #dalam dictionary agar lebih ringkas di index.html

    # =====================================================================
    # Fitur Tambahan: ANALITIK
    # Diletakkan dalam route home() agar grafik diperbarui setiap kali halaman utama dibuka
    # =====================================================================

    def checkin_data(lokasi_nama):
        return con.execute(
        """SELECT
               l.nama AS nama_lokasi,
               per_jam.jam,
               ROUND(AVG(per_jam.jumlah_checkin), 2) AS rata_rata_checkin
           FROM (
               SELECT
                   lokasi_id,
                   strftime('%H', waktu_masuk) AS jam,
                   COUNT(*) AS jumlah_checkin
               FROM checkin
               GROUP BY lokasi_id, jam
           ) AS per_jam
           JOIN lokasi AS l ON l.id = per_jam.lokasi_id
           WHERE l.nama = ?
           GROUP BY l.nama, per_jam.jam
           ORDER BY l.nama, per_jam.jam""",
        (lokasi_nama,),
    ).fetchall() #ambil data check-in per jam setiap stulo

    def plot_checkin_data(data, title, color): #buat grafik check-in per jam untuk stulo
        fig, ax = plt.subplots(figsize=(6, 3.5))
        ax.plot([r['jam'] for r in data], [r['rata_rata_checkin'] for r in data], marker="o", color=color)
        ax.set_title(title, fontfamily="Trebuchet MS", fontweight="bold")
        ax.set_xlabel("Jam", fontfamily="Trebuchet MS")
        ax.set_ylabel("Jumlah Check-in", fontfamily="Trebuchet MS")
        fig.tight_layout()
        fig.set_linewidth(6)
        fig.subplots_adjust(top=0.85, bottom=0.15, left=0.2, right=0.8, hspace=0.8)
        fig.patch.set_edgecolor("#212529")
        fig.savefig(f'static/{title.replace(" ", "_").lower()}.png', format='png', edgecolor=fig.get_edgecolor())
        plt.close(fig)

    grafik_lantai1 = plot_checkin_data(checkin_data("Stulo Lantai 1"), "Rata-rata Check-in Stulo Lantai 1", "blue")
    grafik_lantai5 = plot_checkin_data(checkin_data("Stulo Lantai 5"), "Rata-rata Check-in Stulo Lantai 5", "red")

    token = request.cookies.get("user_token")
    def durasi_data(lokasi_nama): #ambil data durasi check-in per jam untuk stulo berdasarkan pengguna
        return con.execute(
        """SELECT
               l.nama AS nama_lokasi,
               per_jam.jam,
               ROUND(AVG(per_jam.durasi), 2) AS rata_rata_durasi
           FROM (
               SELECT
                   lokasi_id,
                   strftime('%H', waktu_masuk) AS jam,
                   (julianday(waktu_keluar) - julianday(waktu_masuk)) * 24 * 60 AS durasi 
               FROM checkin
               WHERE user_token = ? AND waktu_keluar IS NOT NULL AND tipe_checkout = 'manual'
               GROUP BY lokasi_id, jam
           ) AS per_jam
           JOIN lokasi AS l ON l.id = per_jam.lokasi_id
           WHERE l.nama = ?
           GROUP BY l.nama, per_jam.jam
           ORDER BY l.nama, per_jam.jam""",
        (token, lokasi_nama,),
    ).fetchall()

    durasi = durasi_data("Stulo Lantai 1") + durasi_data("Stulo Lantai 5")
    rekomendasi = buat_rekomendasi(lokasi)
    con.close()
    return render_template("index.html", lokasi=lokasi, rekomendasi=rekomendasi, durasi=durasi,
)

# =====================================================================
# 3. CHECK-IN
# =====================================================================

@app.route("/checkin")
def halaman_checkin():
    # GET: menampilkan halaman check-in.
    # Kalau pengguna masih punya sesi aktif, tampilkan sesi itu
    # (variabel "aktif" dipakai di checkin.html).
    con = get_db()
    tutup_kadaluarsa(con)   # bersihkan sesi lewat 2 jam dulu
    lokasi = con.execute("SELECT id, nama FROM lokasi").fetchall()
    token = request.cookies.get("user_token")
    aktif = None
    if token:
        aktif = con.execute(
            """SELECT c.waktu_masuk, l.nama
               FROM checkin c JOIN lokasi l ON l.id = c.lokasi_id
               WHERE c.user_token = ? AND c.waktu_keluar IS NULL""",
            (token,),
        ).fetchone()
    con.close()
    return render_template("checkin.html", lokasi=lokasi, aktif=aktif)


@app.route("/checkin/<int:lokasi_id>", methods=["POST"])
def proses_checkin(lokasi_id):
    # POST: dipanggil saat tombol "Check-in di Stulo Lantai X" ditekan.
    token = request.cookies.get("user_token") or uuid.uuid4().hex
    con = get_db()
    tutup_kadaluarsa(con)   # sesi basi tidak boleh memblokir check-in

    # Satu perangkat hanya boleh punya satu sesi aktif.
    sudah_aktif = con.execute(
        "SELECT 1 FROM checkin WHERE user_token = ? AND waktu_keluar IS NULL",
        (token,),
    ).fetchone()

    if not sudah_aktif:
        con.execute(
            "INSERT INTO checkin (lokasi_id, user_token, waktu_masuk) VALUES (?, ?, ?)",
            (lokasi_id, token, sekarang()),
        )
        con.commit()
    con.close()

    # Simpan token di cookie supaya pengguna dikenali di kunjungan berikutnya.
    resp = make_response(redirect(url_for("halaman_checkin")))
    resp.set_cookie("user_token", token, max_age=60 * 60 * 24 * 365)
    return resp


# =====================================================================
# 4. CHECK-OUT & SESI
# =====================================================================

def tutup_kadaluarsa(con):
    # Menutup sesi yang sudah lewat 2 jam: waktu_keluar diisi
    # (waktu_masuk + 2 jam) dan tipe_checkout ditandai 'otomatis'.
    # Dipanggil di awal route yang membaca atau menulis data check-in.
    batas = (datetime.now(WIB) - DURASI_SESI).strftime("%Y-%m-%d %H:%M:%S")
    con.execute(
        """UPDATE checkin
           SET waktu_keluar = datetime(waktu_masuk, '+2 hours'),
               tipe_checkout = 'otomatis'
           WHERE waktu_keluar IS NULL AND waktu_masuk <= ?""",
        (batas,),
    )
    con.commit()


@app.route("/checkout", methods=["POST"])
def proses_checkout():
    # POST: dipanggil saat tombol "Check-out" ditekan.
    # Pengguna dikenali dari cookie, jadi hanya sesinya sendiri yang ditutup.
    token = request.cookies.get("user_token")
    con = get_db()
    tutup_kadaluarsa(con)
    if token:
        con.execute(
            "UPDATE checkin SET waktu_keluar = ?, tipe_checkout = 'manual' "
            "WHERE user_token = ? AND waktu_keluar IS NULL",
            (sekarang(), token),
        )
        con.commit()
    con.close()
    return redirect(url_for("halaman_checkin"))


# =====================================================================
# MENJALANKAN SERVER
# =====================================================================

if __name__ == "__main__":
    app.run(debug=True)