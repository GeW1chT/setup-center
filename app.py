import os
from flask import Flask, render_template, request, redirect, url_for, send_from_directory, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)

# Güvenlik için secret key
app.secret_key = os.environ.get("FLASK_SECRET", "super_secret_key")

# Database ayarları
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///db.sqlite3'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Upload klasörü
UPLOAD_FOLDER = os.path.join(os.getcwd(), "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Model
class File(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(300), nullable=False)
    description = db.Column(db.String(300))
    downloads = db.Column(db.Integer, default=0)
    latest = db.Column(db.Boolean, default=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.now)

with app.app_context():
    db.create_all()

# ---------------- ROUTES ---------------- #

@app.route("/")
def home():
    return render_template("index.html")

# --- Admin giriş ---
@app.route("/admin", methods=["GET","POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if username == "admin" and password == "1234":
            session["admin"] = True
            return redirect(url_for("upload"))
        else:
            return render_template("admin_login.html", error="Hatalı giriş!")

    return render_template("admin_login.html")

@app.route("/logout")
def logout():
    session.pop("admin", None)
    return redirect(url_for("home"))

# --- Upload (sadece admin) ---
@app.route("/upload", methods=["GET","POST"])
def upload():
    if not session.get("admin"):
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        f = request.files.get("file")
        desc = request.form.get("description", "")
        if f:
            filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{f.filename}"
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            f.save(save_path)

            if request.form.get("latest") == "on":
                File.query.update({File.latest: False})

            newf = File(filename=filename, description=desc, latest=bool(request.form.get("latest")))
            db.session.add(newf)
            db.session.commit()
            return redirect(url_for("upload"))

    files = File.query.order_by(File.uploaded_at.desc()).all()
    return render_template("upload.html", files=files)

# --- Tüm dosyalar ---
@app.route("/files")
def list_files():
    files = File.query.order_by(File.uploaded_at.desc()).all()
    return render_template("file_list.html", files=files)

# --- Latest dosya ---
@app.route("/latest")
def latest():
    f = File.query.filter_by(latest=True).first()
    if f:
        f.downloads += 1
        db.session.commit()
        return redirect(url_for("download_file", file_id=f.id))
    return "Henüz latest seçilmiş dosya yok!", 404

# --- İndirme ---
@app.route("/download/<int:file_id>")
def download_file(file_id):
    f = File.query.get(file_id)
    if f:
        f.downloads += 1
        db.session.commit()
        return send_from_directory(app.config["UPLOAD_FOLDER"], f.filename, as_attachment=True)
    return "Dosya bulunamadı", 404

# --- Render uyumlu run ---
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)