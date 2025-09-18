import os
from flask import Flask, render_template, request, redirect, url_for, send_from_directory, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.secret_key = "super_secret_key"

# Upload klasörü
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Database ayarları
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///db.sqlite3'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Veritabanı modeli
class File(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(300))
    downloads = db.Column(db.Integer, default=0)
    latest = db.Column(db.Boolean, default=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.now)

# Context içinde veritabanını oluştur
with app.app_context():
    db.create_all()

# Ana sayfa CSS'li
@app.route("/")
def home():
    return """
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="UTF-8">
        <title>Setup Center</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body {
                background: #f0f2f5;
                font-family: Arial, sans-serif;
            }
            .card {
                max-width: 400px;
                margin: 100px auto;
                padding: 30px;
                box-shadow: 0 6px 12px rgba(0,0,0,0.1);
                border-radius: 15px;
                background: white;
                text-align: center;
            }
            h2 {
                margin-bottom: 25px;
            }
            a.btn {
                display: block;
                width: 100%;
                margin: 10px 0;
                padding: 10px;
                font-size: 16px;
                text-decoration: none;
            }
        </style>
    </head>
    <body>
        <div class="card">
            <h2>Setup Center</h2>
            <a class="btn btn-primary" href='/login'>Admin Paneli</a>
            <a class="btn btn-success" href='/files'>Dosya İndir</a>
            <a class="btn btn-warning" href='/latest'>Latest Dosya</a>
        </div>
    </body>
    </html>
    """

# Admin login
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        if request.form.get("password") == "1234":
            session["logged_in"] = True
            return redirect(url_for("upload_file"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# Dosya yükleme paneli
@app.route("/upload", methods=["GET","POST"])
def upload_file():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    if request.method == "POST":
        file = request.files.get("file")
        desc = request.form.get("description", "")
        if file:
            filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            file.save(filepath)
            # Eğer "latest" seçildiyse önceki latest kaldır
            if request.form.get("latest") == "on":
                File.query.update({File.latest: False})
            new_file = File(filename=filename, description=desc, latest=bool(request.form.get("latest")))
            db.session.add(new_file)
            db.session.commit()
            return redirect(url_for("upload_file"))

    files = File.query.order_by(File.uploaded_at.desc()).all()
    return render_template("upload.html", files=files)

# Dosya silme
@app.route("/delete/<int:file_id>")
def delete_file(file_id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    f = File.query.get_or_404(file_id)
    try:
        os.remove(os.path.join(UPLOAD_FOLDER, f.filename))
    except:
        pass
    db.session.delete(f)
    db.session.commit()
    return redirect(url_for("upload_file"))

# Dosya indirme
@app.route("/download/<filename>")
def download_file(filename):
    f = File.query.filter_by(filename=filename).first()
    if f:
        f.downloads += 1
        db.session.commit()
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=True)

# Genel dosya listesi
@app.route("/files")
def list_files():
    files = File.query.order_by(File.uploaded_at.desc()).all()
    return render_template("file_list.html", files=files)

# Latest link
@app.route("/latest")
def latest():
    f = File.query.filter_by(latest=True).first()
    if f:
        f.downloads += 1
        db.session.commit()
        return send_from_directory(UPLOAD_FOLDER, f.filename, as_attachment=True)
    return "Henüz latest seçilmiş dosya yok!"

# Railway / Heroku uyumlu PORT ayarı
if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)