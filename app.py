import sqlite3
import uuid
from datetime import datetime, timezone, timedelta
from flask import Flask, render_template, request, redirect, url_for, make_response

app = Flask(__name__)


# =====================================================================
# 1. DASAR APP
# =====================================================================

WIB = timezone(timedelta(hours=7))
DURASI_SESI = timedelta(hours=2)   # batas sesi sebelum otomatis dianggap keluar

def klasifikasi_keramaian(jumlah):
    # Mengubah jumlah pengguna aktif menjadi label "Sepi/Sedang/Ramai".
    if jumlah < 1:
        return "Sepi"
    elif jumlah < 2:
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
# 2. STATUS KERAMAIAN (Nara)
#    Halaman utama. Saat ini baru menampilkan daftar lokasi.
#    TODO Nara: hitung pengguna aktif per lantai, ubah jadi Sepi/Sedang/Ramai.
#    Catatan: panggil tutup_kadaluarsa(con) sebelum menghitung, supaya
#    sesi yang sudah lewat 2 jam tidak ikut terhitung.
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
    con.close()

    lokasi = []
    for r in rows:
        jumlah = r["jumlah_aktif"]
        lokasi.append({
            "id": r["id"],
            "nama": r["nama"],
            "jumlah_checkin": jumlah,
            "status": klasifikasi_keramaian(jumlah),
        }) #dalam dictionary agar lebih ringkas di index.html

    rekomendasi = buat_rekomendasi(lokasi)
    return render_template("index.html", lokasi=lokasi, rekomendasi=rekomendasi)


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