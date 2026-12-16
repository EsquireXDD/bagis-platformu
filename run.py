"""Uygulamayı başlatır. İlk çalıştırmada veritabanı boşsa örnek verileri yükler."""
import sys

from app import create_app
from app.extensions import db
from app.models import User

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

app = create_app()

if __name__ == "__main__":
    with app.app_context():
        if db.session.query(User).count() == 0:
            from app.seed import seed_database

            seed_database()
            print("[BİLGİ] Boş veritabanına örnek veriler yüklendi (şifre: Sifre123).")
    app.run(debug=True, port=5000)
