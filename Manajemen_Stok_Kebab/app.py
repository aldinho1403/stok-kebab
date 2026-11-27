from functools import wraps
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, session, flash
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)
app.secret_key = "ganti-dengan-kunci-rahasia-acak"

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "stok_kebab",
}


def get_db():
    return mysql.connector.connect(**DB_CONFIG)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("login"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
def index():
    return redirect(url_for("dashboard" if session.get("login") else "login"))



@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        db = None
        cursor = None

        try:
            db = get_db()
            cursor = db.cursor(dictionary=True)

            cursor.execute(
                "SELECT * FROM admin WHERE username = %s AND password = %s",
                (username, password)
            )

            admin = cursor.fetchone()

            if admin:
                session["login"] = True
                session["username"] = admin["username"]

                return redirect(url_for("dashboard"))

            flash("Username atau password salah!")

        except Error as e:
            flash("Koneksi database gagal: " + str(e))

        finally:
            if cursor:
                cursor.close()
            if db and db.is_connected():
                db.close()

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():
    if not session.get("login"):
        return redirect(url_for("login"))

    db = get_db()
    cursor = db.cursor(dictionary=True)

    # Menghitung jumlah barang
    cursor.execute("SELECT COUNT(*) AS total FROM barang")
    total_barang = cursor.fetchone()["total"]

    # Menghitung stok menipis
    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM barang
        WHERE stok <= stok_minimum
    """)
    total_stok_menipis = cursor.fetchone()["total"]

    # Menghitung barang hampir expired
    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM pemasukan
        WHERE tgl_expired BETWEEN CURDATE()
        AND DATE_ADD(CURDATE(), INTERVAL 30 DAY)
    """)
    total_hampir_expired = cursor.fetchone()["total"]

    # Mengambil daftar stok menipis
    cursor.execute("""
        SELECT nama_barang, stok, satuan_barang, stok_minimum
        FROM barang
        WHERE stok <= stok_minimum
    """)
    daftar_stok_menipis = cursor.fetchall()

    # Mengambil daftar barang hampir expired
    cursor.execute("""
        SELECT barang.nama_barang, pemasukan.tgl_expired
        FROM pemasukan
        JOIN barang ON pemasukan.id_barang = barang.id_barang
        WHERE pemasukan.tgl_expired BETWEEN CURDATE()
        AND DATE_ADD(CURDATE(), INTERVAL 30 DAY)
        ORDER BY pemasukan.tgl_expired
    """)
    daftar_hampir_expired = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "dashboard.html",
        total_barang=total_barang,
        total_stok_menipis=total_stok_menipis,
        total_hampir_expired=total_hampir_expired,
        daftar_stok_menipis=daftar_stok_menipis,
        daftar_hampir_expired=daftar_hampir_expired
    )


@app.route("/barang")
def data_barang():
    if not session.get("login"):
        return redirect(url_for("login"))

    db = None
    cursor = None

    try:
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM barang
            ORDER BY id_barang DESC
        """)

        daftar_barang = cursor.fetchall()

        return render_template(
            "data_barang.html",
            daftar_barang=daftar_barang
        )

    except Error as e:
        return "Gagal mengambil data barang: " + str(e)

    finally:
        if cursor:
            cursor.close()
        if db and db.is_connected():
            db.close()

@app.route("/barang/detail/<int:id_barang>")
@login_required
def detail_barang(id_barang):
    db = get_db()
    cursor = db.cursor(dictionary=True)

    # Ambil informasi barang utama
    cursor.execute("""
        SELECT *
        FROM barang
        WHERE id_barang = %s
    """, (id_barang,))

    barang = cursor.fetchone()

    # Jika barang tidak ditemukan
    if not barang:
        cursor.close()
        db.close()
        flash("Barang tidak ditemukan.", "danger")
        return redirect(url_for("data_barang"))

    # Ambil seluruh catatan pemasukan barang tersebut
    cursor.execute("""
        SELECT *
        FROM pemasukan
        WHERE id_barang = %s
        ORDER BY tanggal_pemasukan DESC, id_pemasukan DESC
    """, (id_barang,))

    daftar_pemasukan = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "detail_barang.html",
        barang=barang,
        daftar_pemasukan=daftar_pemasukan
    )

@app.route("/barang-masuk/edit/<int:id_pemasukan>", methods=["GET", "POST"])
@login_required
def edit_barang(id_pemasukan):
    db = get_db()
    cursor = db.cursor(dictionary=True)

    # Ambil data pemasukan yang akan diedit
    cursor.execute("""
        SELECT p.*, b.nama_barang, b.satuan_barang
        FROM pemasukan p
        JOIN barang b ON p.id_barang = b.id_barang
        WHERE p.id_pemasukan = %s
    """, (id_pemasukan,))

    pemasukan = cursor.fetchone()

    if not pemasukan:
        cursor.close()
        db.close()
        flash("Data pemasukan tidak ditemukan.", "danger")
        return redirect(url_for("data_barang"))

    if request.method == "POST":
        try:
            tanggal = request.form.get("tanggal_pemasukan")
            jumlah_baru = float(request.form.get("jumlah_pemasukan"))
            harga_satuan_baru = float(request.form.get("harga_satuan", 0))
            tgl_expired = request.form.get("tgl_expired") or None

            if jumlah_baru <= 0:
                raise ValueError("Jumlah pemasukan harus lebih dari 0.")

            if harga_satuan_baru < 0:
                raise ValueError("Harga satuan tidak boleh negatif.")

            jumlah_lama = int(pemasukan["jumlah_pemasukan"])
            selisih_stok = jumlah_baru - jumlah_lama
            harga_total_baru = jumlah_baru * harga_satuan_baru

            

            # Update satu catatan pemasukan
            cursor.execute("""
                UPDATE pemasukan
                SET tanggal_pemasukan = %s,
                    jumlah_pemasukan = %s,
                    harga_satuan = %s,
                    harga_total = %s,
                    tgl_expired = %s
                WHERE id_pemasukan = %s
            """, (
                tanggal,
                jumlah_baru,
                harga_satuan_baru,
                harga_total_baru,
                tgl_expired,
                id_pemasukan
            ))

            # Sesuaikan stok berdasarkan selisih
            cursor.execute("""
                UPDATE barang
                SET stok = stok + %s
                WHERE id_barang = %s
            """, (
                selisih_stok,
                pemasukan["id_barang"]
            ))

            db.commit()

            cursor.close()
            db.close()

            flash("Catatan pemasukan berhasil diperbarui.", "success")
            return redirect(url_for(
                "detail_barang",
                id_barang=pemasukan["id_barang"]
            ))

        except (ValueError, TypeError) as e:
            db.rollback()
            flash(str(e), "danger")

        except Exception as e:
            db.rollback()
            print("ERROR EDIT BARANG:", e)
            flash("Terjadi kesalahan saat mengedit pemasukan.", "danger")

    cursor.close()
    db.close()

    return render_template(
        "edit_barang.html",
        pemasukan=pemasukan
    )

@app.route("/barang-masuk/hapus/<int:id_pemasukan>", methods=["POST"])
@login_required
def hapus_pemasukan(id_pemasukan):
    db = get_db()
    cursor = db.cursor(dictionary=True)

    try:
        # Ambil catatan pemasukan yang ingin dihapus
        cursor.execute("""
            SELECT id_pemasukan, id_barang, jumlah_pemasukan
            FROM pemasukan
            WHERE id_pemasukan = %s
        """, (id_pemasukan,))

        pemasukan = cursor.fetchone()

        if not pemasukan:
            flash("Data pemasukan tidak ditemukan.", "danger")
            return redirect(url_for("data_barang"))

        jumlah = pemasukan["jumlah_pemasukan"]
        id_barang = pemasukan["id_barang"]

        # Periksa stok barang saat ini
        cursor.execute("""
            SELECT stok
            FROM barang
            WHERE id_barang = %s
        """, (id_barang,))

        barang = cursor.fetchone()

        if not barang:
            flash("Barang tidak ditemukan.", "danger")
            return redirect(url_for("data_barang"))

        # Cegah stok menjadi negatif
        if barang["stok"] < jumlah:
            flash(
                "Catatan tidak dapat dihapus karena sebagian stok sudah digunakan.",
                "danger"
            )
            return redirect(url_for("detail_barang", id_barang=id_barang))

        db.start_transaction()

        # Kurangi stok sesuai jumlah pemasukan yang dihapus
        cursor.execute("""
            UPDATE barang
            SET stok = stok - %s
            WHERE id_barang = %s
        """, (jumlah, id_barang))

        # Hapus hanya satu catatan pemasukan
        cursor.execute("""
            DELETE FROM pemasukan
            WHERE id_pemasukan = %s
        """, (id_pemasukan,))

        db.commit()

        flash("Catatan pemasukan berhasil dihapus dan stok diperbarui.", "success")

        return redirect(url_for("detail_barang", id_barang=id_barang))

    except Exception as e:
        db.rollback()
        flash("Terjadi kesalahan saat menghapus pemasukan.", "danger")
        return redirect(url_for("data_barang"))

    finally:
        cursor.close()
        db.close()

# Menambahkan barang baru
@app.route("/barang/tambah", methods=["GET", "POST"])
def tambah_barang():
    if not session.get("login"):
        return redirect(url_for("login"))

    if request.method == "POST":
        nama_barang = request.form["nama_barang"]
        satuan_barang = request.form["satuan_barang"]
        stok_minimum = request.form["stok_minimum"]

        db = None
        cursor = None

        try:
            db = get_db()
            cursor = db.cursor()

            cursor.execute("""
                INSERT INTO barang
                (nama_barang, satuan_barang, stok, stok_minimum)
                VALUES (%s, %s, 0, %s)
            """, (nama_barang, satuan_barang, stok_minimum))

            db.commit()

            flash("Barang berhasil ditambahkan!")
            return redirect(url_for("data_barang"))

        except Error as e:
            if db:
                db.rollback()
            flash("Gagal menambahkan barang: " + str(e))

        finally:
            if cursor:
                cursor.close()
            if db and db.is_connected():
                db.close()

    return render_template("form_barang.html", barang=None)





@app.route("/barang-masuk", methods=["GET", "POST"])
def barang_masuk():
    if not session.get("login"):
        return redirect(url_for("login"))

    db = None
    cursor = None

    try:
        db = get_db()
        cursor = db.cursor(dictionary=True)

        if request.method == "POST":
            from decimal import Decimal, InvalidOperation

            try:
                id_barang = int(request.form.get("id_barang"))
                jumlah = Decimal(request.form.get("jumlah_pemasukan"))
                harga = Decimal(request.form.get("harga_satuan"))
                
                if jumlah <= 0 or harga < 0:
                    raise ValueError

            except (ValueError, TypeError, InvalidOperation):
                flash("Jumlah atau harga tidak valid!", "danger")
                return redirect(url_for("barang_masuk"))

            tgl_expired = request.form.get("tgl_expired") or None
            harga_total = jumlah * harga

            # Memeriksa barang yang dipilih
            cursor.execute("""
                SELECT id_barang
                FROM barang
                WHERE id_barang = %s
                FOR UPDATE
            """, (id_barang,))

            barang = cursor.fetchone()

            if not barang:
                db.rollback()
                flash("Barang tidak ditemukan!", "danger")
                return redirect(url_for("barang_masuk"))

            # Menyimpan barang masuk
            cursor.execute("""
                INSERT INTO pemasukan
                (
                    id_barang,
                    tanggal_pemasukan,
                    jumlah_pemasukan,
                    harga_satuan,
                    harga_total,
                    tgl_expired
                )
                VALUES (%s, CURDATE(), %s, %s, %s, %s)
            """, (
                id_barang,
                jumlah,
                harga,
                harga_total,
                tgl_expired
            ))

            # Menambahkan stok barang
            cursor.execute("""
                UPDATE barang
                SET stok = stok + %s
                WHERE id_barang = %s
            """, (jumlah, id_barang))

            db.commit()

            flash("Barang masuk berhasil disimpan!", "success")
            return redirect(url_for("barang_masuk"))

        # Mengambil daftar barang
        cursor.execute("""
            SELECT id_barang, nama_barang, satuan_barang, stok
            FROM barang
            ORDER BY nama_barang ASC
        """)

        daftar_barang = cursor.fetchall()

        return render_template(
            "barang_masuk.html",
            daftar_barang=daftar_barang
        )

    except Error as e:
        if db:
            db.rollback()

        flash("Gagal menyimpan barang masuk: " + str(e), "danger")
        return redirect(url_for("barang_masuk"))

    finally:
        if cursor:
            cursor.close()

        if db and db.is_connected():
            db.close()





@app.route('/barang-keluar', methods=['GET', 'POST'])
@login_required
def barang_keluar():

    db = get_db()
    cursor = db.cursor(dictionary=True)

    if request.method == 'POST':
        try:
            id_barang = request.form.get('id_barang')
            jumlah = request.form.get('jumlah_keluar')
            tanggal = request.form.get('tanggal_transaksi')

            if not id_barang or not jumlah or not tanggal:
                flash('Semua data harus diisi.', 'danger')
                return redirect(url_for('barang_keluar'))

            jumlah = int(jumlah)

            if jumlah <= 0:
                flash('Jumlah barang harus lebih dari 0.', 'danger')
                return redirect(url_for('barang_keluar'))

            db.start_transaction()

            # Mengambil data barang
            cursor.execute("""
                SELECT id_barang, nama_barang, stok
                FROM barang
                WHERE id_barang = %s
                FOR UPDATE
            """, (id_barang,))

            barang = cursor.fetchone()

            if barang is None:
                db.rollback()
                flash('Barang tidak ditemukan.', 'danger')
                return redirect(url_for('barang_keluar'))

            # Memeriksa stok
            if jumlah > barang['stok']:
                db.rollback()
                flash(
                    f"Stok {barang['nama_barang']} hanya tersedia {barang['stok']}.",
                    'danger'
                )
                return redirect(url_for('barang_keluar'))

            # Menyimpan transaksi barang keluar
            cursor.execute("""
                INSERT INTO transaksi
                (id_barang, jenis, jumlah_transaksi, tanggal_transaksi)
                VALUES (%s, 'keluar', %s, %s)
            """, (id_barang, jumlah, tanggal))

            # Mengurangi stok barang
            cursor.execute("""
                UPDATE barang
                SET stok = stok - %s
                WHERE id_barang = %s
            """, (jumlah, id_barang))

            db.commit()

            flash('Barang keluar berhasil disimpan dan stok diperbarui.', 'success')

            return redirect(url_for('barang_keluar'))

        except ValueError:
            db.rollback()
            flash('Jumlah barang harus berupa angka yang valid.', 'danger')

        except Exception as e:
            db.rollback()
            flash(f'Terjadi kesalahan: {e}', 'danger')

        return redirect(url_for('barang_keluar'))

    # Mengambil daftar barang dari database
    cursor.execute("""
        SELECT id_barang, nama_barang, stok, satuan_barang
        FROM barang
        ORDER BY nama_barang ASC
    """)

    daftar_barang = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        'barang_keluar.html',
        daftar_barang=daftar_barang,
        tanggal_hari_ini=date.today().isoformat()
    )



# Barang Dibuang
@app.route("/barang-dibuang", methods=["GET", "POST"])
@login_required
def barang_dibuang():
    db = get_db()
    cursor = db.cursor(dictionary=True)

    try:
        if request.method == "POST":
            id_barang = request.form.get("id_barang")
            jumlah = request.form.get("jumlah")
            tanggal = request.form.get("tanggal_transaksi")
            alasan = request.form.get("alasan", "").strip()

            if not id_barang or not jumlah or not tanggal or not alasan:
                flash("Semua data harus diisi.", "danger")
                return redirect(url_for("barang_dibuang"))

            jumlah = int(jumlah)

            if jumlah <= 0:
                flash("Jumlah barang harus lebih dari 0.", "danger")
                return redirect(url_for("barang_dibuang"))

            db.start_transaction()

            # Mengambil data barang dan mengunci stok
            cursor.execute("""
                SELECT id_barang, nama_barang, stok
                FROM barang
                WHERE id_barang = %s
                FOR UPDATE
            """, (id_barang,))

            barang = cursor.fetchone()

            if barang is None:
                db.rollback()
                flash("Barang tidak ditemukan.", "danger")
                return redirect(url_for("barang_dibuang"))

            # Memeriksa stok
            if jumlah > barang["stok"]:
                db.rollback()
                flash(
                    f"Stok {barang['nama_barang']} hanya tersedia {barang['stok']}.",
                    "danger"
                )
                return redirect(url_for("barang_dibuang"))

            # Menyimpan transaksi barang dibuang
            cursor.execute("""
                INSERT INTO transaksi
                (id_barang, jenis, jumlah_transaksi, alasan, tanggal_transaksi)
                VALUES (%s, 'buang', %s, %s, %s)
            """, (id_barang, jumlah, alasan, tanggal))

            # Mengurangi stok barang
            cursor.execute("""
                UPDATE barang
                SET stok = stok - %s
                WHERE id_barang = %s
            """, (jumlah, id_barang))

            db.commit()

            flash("Barang berhasil dibuang dan stok diperbarui.", "success")
            return redirect(url_for("barang_dibuang"))

        # Mengambil daftar barang dari database
        cursor.execute("""
            SELECT id_barang, nama_barang, stok, satuan_barang
            FROM barang
            ORDER BY nama_barang ASC
        """)

        daftar_barang = cursor.fetchall()

        return render_template(
            "barang_dibuang.html",
            daftar_barang=daftar_barang,
            tanggal_hari_ini=date.today().isoformat()
        )

    except ValueError:
        db.rollback()
        flash("Jumlah barang harus berupa angka yang valid.", "danger")
        return redirect(url_for("barang_dibuang"))

    except Exception as e:
        db.rollback()
        flash(f"Terjadi kesalahan: {e}", "danger")
        return redirect(url_for("barang_dibuang"))

    finally:
        cursor.close()
        db.close()



@app.route("/riwayat")
@login_required
def riwayat():
    id_barang = request.args.get("id_barang", "")
    jenis = request.args.get("jenis", "")
    dari = request.args.get("dari", "")
    sampai = request.args.get("sampai", "")

    db = get_db()
    cur = db.cursor(dictionary=True)

    try:
        # Ambil daftar barang untuk filter
        cur.execute("""
            SELECT id_barang, nama_barang
            FROM barang
            ORDER BY nama_barang
        """)
        daftar_barang = cur.fetchall()

        # Gabungkan data barang masuk, keluar, dan dibuang
        sql = """
            SELECT
                p.tanggal_pemasukan AS tanggal,
                b.nama_barang,
                b.satuan_barang,
                'masuk' AS jenis,
                p.jumlah_pemasukan AS jumlah,
                p.harga_total,
                p.tgl_expired,
                NULL AS catatan,
                p.id_barang,
                p.id_pemasukan AS nomor
            FROM pemasukan p
            JOIN barang b ON b.id_barang = p.id_barang

            UNION ALL

            SELECT
                t.tanggal_transaksi AS tanggal,
                b.nama_barang,
                b.satuan_barang,
                t.jenis,
                t.jumlah_transaksi AS jumlah,
                NULL AS harga_total,
                NULL AS tgl_expired,
                t.alasan AS catatan,
                t.id_barang,
                t.id_transaksi AS nomor
            FROM transaksi t
            JOIN barang b ON b.id_barang = t.id_barang
        """

        # Filter riwayat
        kondisi = []
        params = []

        if id_barang:
            kondisi.append("id_barang = %s")
            params.append(id_barang)

        if jenis:
            kondisi.append("jenis = %s")
            params.append(jenis)

        if dari:
            kondisi.append("tanggal >= %s")
            params.append(dari)

        if sampai:
            kondisi.append("tanggal <= %s")
            params.append(sampai)

        # Tambahkan filter jika dipilih
        if kondisi:
            sql = "SELECT * FROM (" + sql + ") AS gabungan WHERE " + " AND ".join(kondisi)
        else:
            sql = "SELECT * FROM (" + sql + ") AS gabungan"

        sql += " ORDER BY tanggal DESC, nomor DESC"

        cur.execute(sql, params)
        data = cur.fetchall()

        return render_template(
            "riwayat.html",
            data=data,
            barang=daftar_barang,
            f_barang=id_barang,
            f_jenis=jenis,
            f_dari=dari,
            f_sampai=sampai
        )

    finally:
        cur.close()
        db.close()




@app.route("/laporan")
def laporan():
    if not session.get("login"):
        return redirect(url_for("login"))

    return render_template("laporan.html")



@app.route("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
