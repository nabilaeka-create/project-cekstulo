import sqlite3
import uuid
from datetime import datetime, timezone, timedelta
from flask import Flask, render_template, request, redirect, url_for, make_response

app = Flask(__name__)

WIB = timezone(timedelta(hours=7))

def get_db():
    con = sqlite3.connect("cekstulo.db")
    con.row_factory = sqlite3.Row
    return con

def sekarang():
    # Format sesuai usulan panduan: YYYY-MM-DD HH:MM:SS dalam WIB
    return datetime.now(WIB).strftime("%Y-%m-%d %H:%M:%S")

@app.route("/")
def home():
    con = get_db()
    lokasi = con.execute("SELECT * FROM lokasi").fetchall()
    con.close()
    return render_template("index.html", lokasi=lokasi)

@app.route("/checkin")
def halaman_checkin():
    con = get_db()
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
    token = request.cookies.get("user_token") or uuid.uuid4().hex
    con = get_db()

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

    resp = make_response(redirect(url_for("halaman_checkin")))
    resp.set_cookie("user_token", token, max_age=60 * 60 * 24 * 365)
    return resp

if __name__ == "__main__":
    app.run(debug=True)