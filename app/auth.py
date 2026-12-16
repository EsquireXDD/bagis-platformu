"""Modül 1: Kimlik Doğrulama — kayıt, giriş, çıkış ve telefon doğrulama."""
import re
import secrets

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from .extensions import db
from .models import User
from .sms import check_sms_otp, is_twilio_configured, send_sms_otp

bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
EXEMPT_PASSWORD_EMAIL = "sedattaha5455@gmail.com"


def _safe_next(target):
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return None


def _validate_password(password: str, email: str) -> list[str]:
    errors = []
    if len(password) < 6:
        errors.append("Şifre en az 6 karakter olmalıdır.")
    if email.lower() == EXEMPT_PASSWORD_EMAIL:
        return errors
    if not any(ch.isupper() for ch in password):
        errors.append("Şifre en az bir büyük harf içermelidir.")
    if not any(ch.islower() for ch in password):
        errors.append("Şifre en az bir küçük harf içermelidir.")
    if not any(not ch.isalnum() and not ch.isspace() for ch in password):
        errors.append("Şifre en az bir sembol (örn. !@#$%._-*) içermelidir.")
    return errors


def _normalize_tr_phone(raw: str):
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("90") and len(digits) == 12:
        digits = "0" + digits[2:]
    elif digits.startswith("5") and len(digits) == 10:
        digits = "0" + digits
    if len(digits) == 11 and digits.startswith("05"):
        return f"{digits[:4]} {digits[4:7]} {digits[7:9]} {digits[9:]}"
    return None


@bp.route("/kayit", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = {"name": "", "email": ""}
    if request.method == "POST":
        form["name"] = request.form.get("name", "").strip()
        form["email"] = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        password2 = request.form.get("password2", "")

        errors = []
        if len(form["name"]) < 2:
            errors.append("Ad soyad en az 2 karakter olmalıdır.")
        if not EMAIL_RE.match(form["email"]):
            errors.append("Geçerli bir e-posta adresi girin.")
        errors.extend(_validate_password(password, form["email"]))
        if password != password2:
            errors.append("Şifreler eşleşmiyor.")
        if User.query.filter_by(email=form["email"]).first():
            errors.append("Bu e-posta adresiyle kayıtlı bir hesap zaten var.")

        if errors:
            for e in errors:
                flash(e, "danger")
        else:
            user = User(name=form["name"], email=form["email"], role="donor")
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash(f"Hoş geldin {user.name}! Hesabın oluşturuldu.", "success")
            return redirect(url_for("main.index"))

    return render_template("auth/register.html", form=form)


@bp.route("/giris", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    email = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()

        if not user or not user.check_password(password):
            flash("E-posta veya şifre hatalı.", "danger")
        elif not user.is_active:
            flash("Hesabın yönetici tarafından yasaklandı. Platforma giriş yapamazsın.", "danger")
        else:
            login_user(user, remember=bool(request.form.get("remember")))
            flash(f"Tekrar hoş geldin, {user.name}.", "success")
            return redirect(_safe_next(request.args.get("next")) or url_for("main.index"))

    return render_template("auth/login.html", email=email)


@bp.route("/cikis", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("Oturumunuz kapatıldı.", "info")
    return redirect(url_for("main.index"))


@bp.route("/telefon-dogrula", methods=["GET", "POST"])
@login_required
def verify_phone():
    next_url = _safe_next(request.args.get("next") or request.form.get("next"))

    if current_user.phone_verified:
        flash("Telefon numaranız zaten doğrulanmış.", "info")
        return redirect(next_url or url_for("main.my_campaigns"))

    twilio_mode = is_twilio_configured()

    if request.method == "POST":
        step = request.form.get("step", "send")
        if step == "send":
            formatted = _normalize_tr_phone(request.form.get("phone", ""))
            if not formatted:
                flash("Geçerli bir Türkiye cep telefonu numarası girin (örn. 05XX XXX XX XX).", "danger")
            elif User.query.filter(User.phone == formatted, User.phone_verified.is_(True), User.id != current_user.id).first():
                flash("Bu telefon numarası zaten kullanılıyor.", "danger")
            elif twilio_mode:
                ok, err = send_sms_otp(formatted)
                if not ok:
                    flash(err, "danger")
                else:
                    session["pending_phone"] = formatted
                    session.pop("phone_otp", None)
                    flash(f"{formatted} numarasına SMS doğrulama kodu gönderildi.", "info")
            else:
                code = f"{secrets.randbelow(900000) + 100000}"
                session["pending_phone"] = formatted
                session["phone_otp"] = code
                flash(f"SMS doğrulama kodunuz gönderildi: {code} (Yerel simülasyon)", "info")
        elif step == "verify":
            entered = re.sub(r"\D", "", request.form.get("code", ""))
            pending_phone = session.get("pending_phone")
            if not pending_phone:
                flash("Önce telefon numaranızı girip doğrulama kodu isteyin.", "warning")
            elif User.query.filter(User.phone == pending_phone, User.phone_verified.is_(True), User.id != current_user.id).first():
                session.pop("pending_phone", None)
                session.pop("phone_otp", None)
                flash("Bu telefon numarası zaten kullanılıyor.", "danger")
            elif twilio_mode:
                ok, err = check_sms_otp(pending_phone, entered)
                if not ok:
                    flash(err, "danger")
                else:
                    current_user.phone = pending_phone
                    current_user.phone_verified = True
                    db.session.commit()
                    session.pop("pending_phone", None)
                    flash("Telefon numaranız SMS ile doğrulandı! Artık kampanya başlatabilirsiniz.", "success")
                    return redirect(next_url or url_for("campaigns.create"))
            else:
                expected = session.get("phone_otp")
                if not expected or not secrets.compare_digest(entered, expected):
                    flash("Doğrulama kodu hatalı. Lütfen tekrar deneyin.", "danger")
                else:
                    current_user.phone = pending_phone
                    current_user.phone_verified = True
                    db.session.commit()
                    session.pop("phone_otp", None)
                    session.pop("pending_phone", None)
                    flash("Telefon numaranız doğrulandı! Artık kampanya başlatabilirsiniz.", "success")
                    return redirect(next_url or url_for("campaigns.create"))
        elif step == "reset":
            session.pop("phone_otp", None)
            session.pop("pending_phone", None)

    return render_template(
        "auth/verify_phone.html",
        pending_phone=session.get("pending_phone"),
        demo_code=None if twilio_mode else session.get("phone_otp"),
        twilio_mode=twilio_mode,
        next_url=next_url,
    )
