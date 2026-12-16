"""Uygulama fabrikası (application factory)."""
import os
import secrets
from datetime import date, datetime

from flask import Flask, abort, render_template, request, session
from werkzeug.middleware.proxy_fix import ProxyFix

from config import Config

from .extensions import db, login_manager


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)

    # Blueprint kayıtları (modüller)
    from .auth import bp as auth_bp
    from .main import bp as main_bp
    from .campaigns import bp as campaigns_bp
    from .admin import bp as admin_bp
    from .api import bp as api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(campaigns_bp, url_prefix="/kampanyalar")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(api_bp, url_prefix="/api")

    _register_security(app)
    _register_template_helpers(app)
    _register_error_handlers(app)
    _register_cli(app)

    with app.app_context():
        from . import models  # noqa: F401
        db.create_all()
        _ensure_bootstrap_data()

    return app


def _ensure_bootstrap_data():
    """İlk açılışta (örn. Render.com'da boş veritabanında) 17 kategori ve yönetici hesabını hazırlar."""
    from .models import Category, User

    default_categories = [
        ("Eğitim", "Eğitim bursları, kırtasiye destekleri ve köy okullarına malzeme yardımları"),
        ("Sağlık", "Medikal cihaz, tedavi masrafları ve ameliyat destek kampanyaları"),
        ("Afet Yardımı", "Deprem, yangın ve sel gibi doğal afetlerde acil insani yardım faaliyetleri"),
        ("Çevre", "Ağaçlandırma, fidan dikimi, çevre koruma ve geri dönüşüm projeleri"),
        ("Hayvan Hakları", "Sokak hayvanları için beslenme, kısırlaştırma, barınak ve tıbbi bakım destekleri"),
        ("Kişisel İhtiyaç", "Barınma, fatura, temel yaşam giderleri ve acil bireysel destekler"),
        ("Eğlence", "Etkinlik, festival, oyun, hobi ve topluluk organizasyonları"),
        ("Teknoloji ve İnovasyon", "Yazılım, donanım, açık kaynak ve yenilikçi teknoloji projeleri"),
        ("Kültür ve Sanat", "Müzik, sinema, tiyatro, sergi ve bağımsız sanat üretimleri"),
        ("Spor", "Amatör sporcular, gençlik kulüpleri ve spor ekipmanı destekleri"),
        ("Girişimcilik", "Yeni iş fikirleri, küçük işletme ve sosyal girişim projeleri"),
        ("Çocuk ve Gençlik", "Çocuk gelişimi, atölyeler, oyuncak ve gençlik merkezleri"),
        ("Engelli Desteği", "Erişilebilirlik, medikal ekipman ve bağımsız yaşam destekleri"),
        ("Gıda ve Beslenme", "Aşevleri, gıda kolisi ve sıcak yemek yardımları"),
        ("Kadın ve Eşitlik", "Kadın girişimciliği, mesleki eğitim ve dayanışma projeleri"),
        ("Bilim ve Araştırma", "Akademik araştırmalar, laboratuvar ve öğrenci bilimsel çalışmaları"),
        ("Topluluk ve Mahalle", "Yerel projeler, park yenileme, kütüphane ve mahalle dayanışması"),
    ]
    if Category.query.count() == 0:
        for name, desc in default_categories:
            db.session.add(Category(name=name, description=desc))
        db.session.commit()

    if not User.query.filter_by(email="sedattaha5455@gmail.com").first():
        admin = User(
            name="Sedat Taha",
            email="sedattaha5455@gmail.com",
            role="admin",
            phone_verified=True,
        )
        admin.set_password("19071907")
        db.session.add(admin)
        db.session.commit()


# --------------------------------------------------------------------
# Güvenlik: basit CSRF koruması + süresi dolan kampanyaların kapanması
# --------------------------------------------------------------------
def _register_security(app):
    def csrf_token():
        if "_csrf_token" not in session:
            session["_csrf_token"] = secrets.token_hex(32)
        return session["_csrf_token"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def csrf_protect():
        if request.method == "POST" and not request.path.startswith("/api/") and request.path != "/kampanyalar/odeme/sonuc":
            token = session.get("_csrf_token")
            form_token = request.form.get("csrf_token")
            if not token or not form_token or not secrets.compare_digest(token, form_token):
                abort(400, description="Geçersiz veya süresi dolmuş form. Lütfen sayfayı yenileyip tekrar deneyin.")

    @app.before_request
    def close_expired_campaigns():
        """İş kuralı: bitiş tarihi ve saati geçen onaylı kampanyalar otomatik kapanır."""
        if request.endpoint == "static":
            return
        from .models import Campaign

        expired = Campaign.query.filter(Campaign.status == "approved", Campaign.end_date <= datetime.now()).all()
        if expired:
            for c in expired:
                c.status = "completed"
            db.session.commit()


# --------------------------------------------------------------------
# Jinja yardımcıları
# --------------------------------------------------------------------
def _register_template_helpers(app):
    @app.template_filter("tl")
    def format_tl(value):
        try:
            value = float(value or 0)
        except (TypeError, ValueError):
            return value
        formatted = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        if formatted.endswith(",00"):
            formatted = formatted[:-3]
        return f"₺{formatted}"

    @app.template_filter("tarih")
    def format_date(value, with_time=False):
        if not value:
            return "-"
        months = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
                  "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
        text = f"{value.day} {months[value.month - 1]} {value.year}"
        if with_time and hasattr(value, "hour"):
            text += f" {value.hour:02d}:{value.minute:02d}"
        return text

    @app.context_processor
    def inject_globals():
        from .models import Category

        return {
            "nav_categories": Category.query.order_by(Category.name).all(),
            "today": date.today(),
            "now_local": datetime.now().strftime("%Y-%m-%dT%H:%M"),
        }


def _register_error_handlers(app):
    @app.errorhandler(400)
    def bad_request(e):
        return render_template("errors/error.html", code=400, title="Hatalı İstek", message=e.description), 400

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/error.html", code=403, title="Erişim Engellendi",
                               message="Bu işlem için yetkiniz bulunmuyor."), 403

    @app.errorhandler(404)
    def not_found(e):
        if request.path.startswith("/api/"):
            return {"error": "Kaynak bulunamadı"}, 404
        return render_template("errors/error.html", code=404, title="Sayfa Bulunamadı",
                               message="Aradığınız sayfa mevcut değil veya taşınmış olabilir."), 404


def _register_cli(app):
    @app.cli.command("seed")
    def seed_command():
        """Veritabanını sıfırlar ve örnek verileri yükler."""
        from .seed import seed_database

        seed_database()
        print("Örnek veriler yüklendi.")
