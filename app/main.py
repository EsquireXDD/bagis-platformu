"""Ana sayfa, profil, bağış geçmişi ve kampanya sahibi paneli."""
import os
import re
import secrets
from datetime import datetime

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from .auth import _validate_password
from .decorators import role_required
from .extensions import db
from .models import Campaign, Category, Donation, User
from .payments import refund_payment

TURKISH_BANKS = [
    "Ziraat Bankası",
    "Türkiye İş Bankası",
    "Garanti BBVA",
    "Yapı Kredi",
    "Akbank",
    "VakıfBank",
    "Halkbank",
    "QNB Finansbank",
    "DenizBank",
    "TEB",
    "ING Türkiye",
    "Enpara.com",
    "Kuveyt Türk",
    "Türkiye Finans",
    "Albaraka Türk",
    "Diğer",
]


def _normalize_tr_iban(raw: str):
    cleaned = re.sub(r"\s+", "", (raw or "").upper())
    if not re.fullmatch(r"TR\d{24}", cleaned):
        return None
    return " ".join(cleaned[i:i + 4] for i in range(0, 26, 4))

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    featured = (
        Campaign.query.filter(Campaign.status == "approved")
        .order_by((Campaign.current_amount / Campaign.goal_amount).desc())
        .limit(3)
        .all()
    )
    completed = Campaign.query.filter_by(status="completed").order_by(Campaign.created_at.desc()).limit(3).all()

    stats = {
        "total_raised": db.session.query(func.coalesce(func.sum(Donation.amount), 0))
        .filter(Donation.payment_status == "completed").scalar(),
        "donation_count": Donation.query.filter_by(payment_status="completed").count(),
        "donor_count": db.session.query(func.count(func.distinct(Donation.user_id)))
        .filter(Donation.payment_status == "completed").scalar(),
        "live_count": Campaign.query.filter_by(status="approved").count(),
        "completed_count": Campaign.query.filter_by(status="completed").count(),
        "user_count": User.query.count(),
    }

    category_stats = [
        (cat, sum(1 for c in cat.campaigns if c.status in ("approved", "completed")))
        for cat in Category.query.order_by(Category.name).all()
    ]

    recent_donations = (
        Donation.query.filter_by(payment_status="completed").order_by(Donation.created_at.desc()).limit(6).all()
    )

    return render_template(
        "index.html", featured=featured, completed=completed, stats=stats,
        category_stats=category_stats, recent_donations=recent_donations,
    )


@bp.route("/bagislarim")
@login_required
def my_donations():
    donations = Donation.query.filter_by(user_id=current_user.id).order_by(Donation.created_at.desc()).all()
    total = sum(d.amount for d in donations if d.payment_status == "completed")
    supported = len({d.campaign_id for d in donations if d.payment_status == "completed"})
    return render_template("main/my_donations.html", donations=donations, total=total, supported=supported)


@bp.route("/bagislarim/<int:donation_id>/iade", methods=["POST"])
@login_required
def refund_my_donation(donation_id):
    donation = db.session.get(Donation, donation_id) or abort(404)
    if donation.user_id != current_user.id:
        abort(403)
    if donation.payment_status != "completed":
        flash("Sadece tamamlanmış bağışlar iade edilebilir.", "warning")
        return redirect(url_for("main.my_donations"))
    if donation.campaign.status != "approved":
        flash("Tamamlanmış veya sonlanmış kampanyalardan doğrudan iade alınamaz. İade talebi için yönetici onayı gerekir.", "warning")
        return redirect(url_for("main.my_donations"))

    ok, err = refund_payment(donation, request.remote_addr)
    if not ok:
        flash(f"İade başarısız: {err}", "danger")
        return redirect(url_for("main.my_donations"))

    donation.payment_status = "refunded"
    campaign = donation.campaign
    campaign.recalculate_amount()
    if campaign.status == "completed" and campaign.current_amount < campaign.goal_amount:
        if not campaign.end_date or campaign.end_date > datetime.now():
            campaign.status = "approved"
    db.session.commit()

    flash("Bağışın iade edildi ve adın kampanyanın destekçiler listesinden kaldırıldı.", "info")
    return redirect(url_for("main.my_donations"))


@bp.route("/panelim")
@login_required
def my_campaigns():
    campaigns = Campaign.query.filter_by(creator_id=current_user.id).order_by(Campaign.created_at.desc()).all()
    total = sum(c.current_amount for c in campaigns)
    donors = len({d.user_id for c in campaigns for d in c.completed_donations})
    return render_template("main/my_campaigns.html", campaigns=campaigns, total=total, donors=donors)


@bp.route("/profil", methods=["GET", "POST"])
@login_required
def profile():
    next_url = request.args.get("next") or request.form.get("next")
    if next_url and (not next_url.startswith("/") or next_url.startswith("//")):
        next_url = None

    if request.method == "POST":
        form_type = request.form.get("form_type", "bank")
        if form_type == "avatar":
            file = request.files.get("avatar")
            if not file or not file.filename:
                flash("Lütfen bir fotoğraf dosyası seçin.", "danger")
            else:
                ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
                if ext not in ("png", "jpg", "jpeg", "webp", "gif"):
                    flash("Sadece PNG, JPG, WEBP veya GIF dosyaları yüklenebilir.", "danger")
                else:
                    data = file.read()
                    if len(data) > 3 * 1024 * 1024:
                        flash("Profil fotoğrafı en fazla 3 MB olabilir.", "danger")
                    else:
                        upload_dir = os.path.join(current_app.static_folder, "uploads", "avatars")
                        os.makedirs(upload_dir, exist_ok=True)
                        # Eski yüklenen fotoğrafı temizle
                        if current_user.avatar_url and current_user.avatar_url.startswith("/static/uploads/avatars/"):
                            old_path = os.path.join(current_app.root_path, current_user.avatar_url.lstrip("/"))
                            if os.path.exists(old_path):
                                try:
                                    os.remove(old_path)
                                except OSError:
                                    pass
                        filename = f"u{current_user.id}_{secrets.token_hex(6)}.{ext}"
                        with open(os.path.join(upload_dir, filename), "wb") as f:
                            f.write(data)
                        current_user.avatar_url = f"/static/uploads/avatars/{filename}"
                        db.session.commit()
                        flash("Profil fotoğrafın güncellendi!", "success")
        elif form_type == "remove_avatar":
            if current_user.avatar_url and current_user.avatar_url.startswith("/static/uploads/avatars/"):
                old_path = os.path.join(current_app.root_path, current_user.avatar_url.lstrip("/"))
                if os.path.exists(old_path):
                    try:
                        os.remove(old_path)
                    except OSError:
                        pass
            current_user.avatar_url = None
            db.session.commit()
            flash("Profil fotoğrafın kaldırıldı.", "info")
        elif form_type == "profile":
            name = request.form.get("name", "").strip()
            if len(name) < 2:
                flash("Ad soyad en az 2 karakter olmalıdır.", "danger")
            else:
                current_user.name = name
                db.session.commit()
                flash("Profil bilgilerin güncellendi.", "success")
        elif form_type == "bank":
            bank_name = request.form.get("bank_name", "").strip()
            account_holder = request.form.get("account_holder", "").strip()
            iban = _normalize_tr_iban(request.form.get("iban", ""))
            errors = []
            if not bank_name:
                errors.append("Lütfen bankanızı seçin.")
            if len(account_holder) < 3:
                errors.append("Hesap sahibi ad soyadını eksiksiz girin.")
            if not iban:
                errors.append("Geçerli bir Türkiye IBAN'ı girin (TR ile başlayan 26 karakter).")
            if errors:
                for e in errors:
                    flash(e, "danger")
            else:
                current_user.bank_name = bank_name
                current_user.account_holder = account_holder
                current_user.iban = iban
                db.session.commit()
                flash("Banka ve IBAN bilgilerin kaydedildi.", "success")
                if next_url:
                    return redirect(next_url)
        elif form_type == "password":
            current_pw = request.form.get("current_password", "")
            new_pw = request.form.get("new_password", "")
            new_pw2 = request.form.get("new_password2", "")
            errors = []
            if not current_user.check_password(current_pw):
                errors.append("Mevcut şifren hatalı.")
            errors.extend(_validate_password(new_pw, current_user.email))
            if new_pw != new_pw2:
                errors.append("Yeni şifreler eşleşmiyor.")
            if errors:
                for e in errors:
                    flash(e, "danger")
            else:
                current_user.set_password(new_pw)
                db.session.commit()
                flash("Şifren başarıyla güncellendi.", "success")
        return redirect(url_for("main.profile", next=next_url) if next_url else url_for("main.profile"))

    donation_total = (
        db.session.query(func.coalesce(func.sum(Donation.amount), 0))
        .filter_by(user_id=current_user.id, payment_status="completed")
        .scalar()
    )
    campaign_count = Campaign.query.filter_by(creator_id=current_user.id).count()
    return render_template(
        "main/profile.html",
        banks=TURKISH_BANKS,
        donation_total=donation_total,
        campaign_count=campaign_count,
        next_url=next_url,
    )
