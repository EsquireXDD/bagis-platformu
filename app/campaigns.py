"""Modül 2, 3, 4, 5: Kampanya yönetimi, bağış, kategori, yorum ve güncellemeler."""
from datetime import date, datetime

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from .decorators import role_required
from .extensions import db
from .models import Campaign, CampaignUpdate, Category, Comment, Donation
from .payments import init_checkout_form, is_iyzico_configured, refund_payment, retrieve_checkout_result

bp = Blueprint("campaigns", __name__)

PUBLIC_STATUSES = ("approved", "completed")


def _get_campaign_or_404(campaign_id):
    campaign = db.session.get(Campaign, campaign_id)
    if not campaign:
        abort(404)
    return campaign


def _can_manage(campaign):
    return current_user.is_authenticated and (current_user.id == campaign.creator_id or current_user.is_admin)


def _parse_datetime(value, default_end=False):
    if not value:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    try:
        d = datetime.strptime(value, "%Y-%m-%d")
        return d.replace(hour=23, minute=59, second=59) if default_end else d
    except ValueError:
        return None


# --------------------------------------------------------------------
# Listeleme ve detay
# --------------------------------------------------------------------
@bp.route("/")
def list_campaigns():
    q = request.args.get("q", "").strip()
    category_id = request.args.get("kategori", type=int)
    status = request.args.get("durum", "all")
    sort = request.args.get("sirala", "yeni")
    page = request.args.get("sayfa", 1, type=int)

    query = Campaign.query
    if status == "approved":
        query = query.filter(Campaign.status == "approved")
    elif status == "completed":
        query = query.filter(Campaign.status == "completed", Campaign.current_amount >= Campaign.goal_amount)
    elif status == "expired":
        query = query.filter(Campaign.status == "completed", Campaign.current_amount < Campaign.goal_amount)
    else:
        status = "all"
        query = query.filter(Campaign.status.in_(PUBLIC_STATUSES))
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Campaign.title.ilike(like), Campaign.description.ilike(like)))
    if category_id:
        query = query.filter(Campaign.categories.any(Category.id == category_id))

    order = {
        "yeni": Campaign.created_at.desc(),
        "ilerleme": (Campaign.current_amount / Campaign.goal_amount).desc(),
        "hedef": Campaign.goal_amount.desc(),
        "bitis": Campaign.end_date.asc(),
    }.get(sort, Campaign.created_at.desc())

    pagination = query.order_by(order).paginate(
        page=page, per_page=current_app.config["CAMPAIGNS_PER_PAGE"], error_out=False
    )
    return render_template(
        "campaigns/list.html", pagination=pagination, campaigns=pagination.items,
        q=q, category_id=category_id, status=status, sort=sort,
    )


@bp.route("/<int:campaign_id>")
def detail(campaign_id):
    campaign = _get_campaign_or_404(campaign_id)
    # Taslak / onay bekleyen / iptal kampanyalar sadece sahibi ve admin tarafından görülebilir
    if campaign.status not in PUBLIC_STATUSES and not _can_manage(campaign):
        abort(404)
    return render_template("campaigns/detail.html", campaign=campaign, can_manage=_can_manage(campaign))


# --------------------------------------------------------------------
# CRUD
# --------------------------------------------------------------------
def _parse_money(raw: str) -> float:
    """'5.000.000' veya '1.250,50' gibi Türkçe tutar formatlarını sayıya çevirir."""
    s = (raw or "").strip().replace(" ", "")
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif s.count(".") > 1 or (s.count(".") == 1 and len(s.split(".")[1]) == 3):
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return 0.0


def _fill_from_form(campaign):
    """Formdan kampanyayı doldurur; hata listesi döndürür."""
    errors = []
    campaign.title = request.form.get("title", "").strip()
    campaign.description = request.form.get("description", "").strip()
    campaign.image_url = request.form.get("image_url", "").strip() or None
    campaign.start_date = _parse_datetime(request.form.get("start_date"))
    campaign.end_date = _parse_datetime(request.form.get("end_date"), default_end=True)

    campaign.goal_amount = _parse_money(request.form.get("goal_amount", "0"))

    category_ids = request.form.getlist("categories", type=int)
    campaign.categories = Category.query.filter(Category.id.in_(category_ids)).all() if category_ids else []

    if len(campaign.title) < 5:
        errors.append("Başlık en az 5 karakter olmalıdır.")
    if len(campaign.description or "") < 20:
        errors.append("Açıklama en az 20 karakter olmalıdır.")
    if campaign.goal_amount <= 0:
        errors.append("Hedef tutar sıfırdan büyük olmalıdır.")
    if not campaign.categories:
        errors.append("En az bir kategori seçmelisiniz.")
    if campaign.start_date and campaign.end_date and campaign.end_date <= campaign.start_date:
        errors.append("Bitiş tarihi ve saati başlangıçtan sonra olmalıdır.")
    if campaign.end_date and campaign.end_date <= datetime.now():
        errors.append("Bitiş tarihi ve saati geçmişte olamaz.")
    if campaign.image_url and not campaign.image_url.startswith(("http://", "https://")):
        errors.append("Görsel adresi http:// veya https:// ile başlamalıdır.")
    return errors


@bp.route("/yeni", methods=["GET", "POST"])
@login_required
def create():
    if not current_user.is_admin and not current_user.phone_verified:
        flash("Kampanya başlatabilmek için önce telefon numaranızı doğrulamalısınız.", "warning")
        return redirect(url_for("auth.verify_phone", next=url_for("campaigns.create")))
    if not current_user.is_admin and not current_user.has_bank_info:
        flash("Kampanya başlatabilmek için ödeme alacağınız banka (IBAN) bilgilerinizi eklemelisiniz.", "warning")
        return redirect(url_for("main.profile", next=url_for("campaigns.create")))

    campaign = Campaign(status="draft", current_amount=0.0, creator_id=current_user.id)
    if request.method == "POST":
        with db.session.no_autoflush:
            errors = _fill_from_form(campaign)
        if errors:
            for e in errors:
                flash(e, "danger")
            selected = [c.id for c in campaign.categories]
            db.session.rollback()
            if campaign in db.session:
                db.session.expunge(campaign)
            campaign.selected_ids = selected
        else:
            campaign.creator_id = current_user.id
            if current_user.role == "donor":
                current_user.role = "campaigner"
            if request.form.get("action") == "publish":
                campaign.status = "active"
            db.session.add(campaign)
            db.session.commit()
            msg = ("Kampanyan yayınlandı ve yönetici onayına gönderildi."
                   if campaign.status == "active" else "Kampanya taslak olarak kaydedildi.")
            flash(msg, "success")
            return redirect(url_for("campaigns.detail", campaign_id=campaign.id))
    return render_template("campaigns/form.html", campaign=campaign, is_new=True,
                           categories=Category.query.order_by(Category.name).all())


@bp.route("/<int:campaign_id>/duzenle", methods=["GET", "POST"])
@login_required
def edit(campaign_id):
    campaign = _get_campaign_or_404(campaign_id)
    if not _can_manage(campaign):
        abort(403)
    if not campaign.is_editable:
        flash("Onaylanmış, tamamlanmış veya iptal edilmiş kampanyalar düzenlenemez.", "warning")
        return redirect(url_for("campaigns.detail", campaign_id=campaign.id))

    if request.method == "POST":
        with db.session.no_autoflush:
            errors = _fill_from_form(campaign)
        if errors:
            db.session.rollback()
            for e in errors:
                flash(e, "danger")
            campaign = _get_campaign_or_404(campaign_id)
        else:
            if request.form.get("action") == "publish" and campaign.status == "draft":
                campaign.status = "active"
            db.session.commit()
            flash("Kampanya güncellendi.", "success")
            return redirect(url_for("campaigns.detail", campaign_id=campaign.id))
    return render_template("campaigns/form.html", campaign=campaign, is_new=False,
                           categories=Category.query.order_by(Category.name).all())


@bp.route("/<int:campaign_id>/yayinla", methods=["POST"])
@login_required
def publish(campaign_id):
    campaign = _get_campaign_or_404(campaign_id)
    if current_user.id != campaign.creator_id:
        abort(403)
    if campaign.status != "draft":
        flash("Sadece taslak kampanyalar yayınlanabilir.", "warning")
    else:
        campaign.status = "active"
        db.session.commit()
        flash("Kampanya yönetici onayına gönderildi.", "success")
    return redirect(url_for("campaigns.detail", campaign_id=campaign.id))


@bp.route("/<int:campaign_id>/iptal", methods=["POST"])
@login_required
def cancel(campaign_id):
    campaign = _get_campaign_or_404(campaign_id)
    if not _can_manage(campaign):
        abort(403)
    if campaign.status not in ("draft", "active", "approved"):
        flash("Bu kampanya mevcut durumunda iptal edilemez.", "warning")
    else:
        for d in campaign.donations:
            if d.payment_status == "completed":
                ok, err = refund_payment(d, request.remote_addr)
                if not ok:
                    flash(f"Bağış #{d.id} iyzico iadesi başarısız: {err}", "danger")
                    return redirect(request.referrer or url_for("main.my_campaigns"))
        refunded = campaign.cancel()
        db.session.commit()
        flash(f"Kampanya iptal edildi. {refunded} bağış iade edildi.", "info")
    return redirect(request.referrer or url_for("campaigns.detail", campaign_id=campaign.id))


@bp.route("/<int:campaign_id>/sil", methods=["POST"])
@login_required
def delete(campaign_id):
    campaign = _get_campaign_or_404(campaign_id)
    if not _can_manage(campaign):
        abort(403)
    if campaign.donations and not current_user.is_admin:
        flash("Bağış almış kampanyalar silinemez; bunun yerine iptal edebilirsiniz.", "warning")
        return redirect(url_for("campaigns.detail", campaign_id=campaign.id))
    db.session.delete(campaign)
    db.session.commit()
    flash("Kampanya silindi.", "info")
    return redirect(url_for("main.my_campaigns") if not current_user.is_admin else url_for("admin.campaigns"))


# --------------------------------------------------------------------
# Bağış
# --------------------------------------------------------------------
@bp.route("/<int:campaign_id>/bagis", methods=["POST"])
@login_required
def donate(campaign_id):
    campaign = _get_campaign_or_404(campaign_id)
    back = redirect(url_for("campaigns.detail", campaign_id=campaign.id) + "#bagis")

    if not campaign.can_receive_donations:
        flash("Bu kampanya şu anda bağış kabul etmiyor.", "warning")
        return back
    if campaign.creator_id == current_user.id:
        flash("Kendi kampanyanıza bağış yapamazsınız.", "warning")
        return back

    amount = round(_parse_money(request.form.get("amount", "0")), 2)
    if amount < 10:
        flash("Minimum bağış tutarı ₺10'dur.", "danger")
        return back

    if is_iyzico_configured():
        # iyzico Sandbox / 3D Secure akışı: önce 'pending' kayıt açılır, callback'te onaylanır
        donation = Donation(
            user_id=current_user.id,
            campaign_id=campaign.id,
            amount=amount,
            payment_status="pending",
            is_anonymous=bool(request.form.get("is_anonymous")),
            message=(request.form.get("message", "").strip()[:500] or None),
        )
        db.session.add(donation)
        db.session.flush()

        callback_url = url_for("campaigns.payment_callback", _external=True)
        form_html, token, error = init_checkout_form(
            donation, current_user, campaign, callback_url, request.remote_addr
        )
        if error or not form_html:
            db.session.rollback()
            flash(f"Ödeme başlatılamadı: {error}", "danger")
            return back

        donation.payment_token = token
        db.session.commit()
        return render_template(
            "campaigns/checkout.html",
            campaign=campaign,
            donation=donation,
            checkout_form=form_html,
        )

    # .env içinde iyzico anahtarları henüz girilmediyse yerel simülasyon çalışır
    donation = Donation(
        user_id=current_user.id,
        campaign_id=campaign.id,
        amount=amount,
        payment_status="completed",
        is_anonymous=bool(request.form.get("is_anonymous")),
        message=(request.form.get("message", "").strip()[:500] or None),
    )
    db.session.add(donation)
    campaign.current_amount = (campaign.current_amount or 0) + amount
    campaign.check_completion()
    db.session.commit()

    if campaign.status == "completed":
        flash("Bağışınla kampanya hedefine ulaştı! Teşekkürler 🎉", "success")
    else:
        flash(f"₺{amount:,.0f} bağışın için teşekkürler!".replace(",", "."), "success")
    return back


@bp.route("/odeme/sonuc", methods=["POST", "GET"])
def payment_callback():
    """iyzico 3D Secure tamamlandıktan sonra yönlendirilen callback uç noktası."""
    token = request.form.get("token") or request.args.get("token")
    if not token:
        flash("Ödeme doğrulama bilgisi eksik.", "danger")
        return redirect(url_for("campaigns.list_campaigns"))

    donation = Donation.query.filter_by(payment_token=token).first()
    if not donation:
        flash("Ödeme kaydı bulunamadı.", "danger")
        return redirect(url_for("campaigns.list_campaigns"))

    campaign = donation.campaign
    back = redirect(url_for("campaigns.detail", campaign_id=campaign.id) + "#bagis")

    # Idempotency: zaten tamamlandıysa tekrar işleme
    if donation.payment_status == "completed":
        flash("Bu bağış zaten onaylandı. Teşekkürler!", "info")
        return back

    result = retrieve_checkout_result(token)
    if result.get("status") == "success" and result.get("paymentStatus") == "SUCCESS":
        donation.payment_status = "completed"
        donation.provider_payment_id = str(result.get("paymentId") or "")
        items = result.get("itemTransactions") or []
        if items and isinstance(items, list):
            donation.payment_transaction_id = str(items[0].get("paymentTransactionId") or "")
        campaign.current_amount = (campaign.current_amount or 0) + donation.amount
        campaign.check_completion()
        db.session.commit()

        if campaign.status == "completed":
            flash("Ödemen onaylandı ve kampanya hedefine ulaştı! Teşekkürler 🎉", "success")
        else:
            flash(f"₺{donation.amount:,.0f} tutarındaki bağışın iyzico ile onaylandı. Teşekkürler!".replace(",", "."), "success")
    else:
        err = result.get("errorMessage") or "Ödeme onaylanmadı veya iptal edildi."
        flash(f"Ödeme başarısız: {err}", "danger")
    return back


# --------------------------------------------------------------------
# Yorum ve güncellemeler
# --------------------------------------------------------------------
@bp.route("/<int:campaign_id>/yorum", methods=["POST"])
@login_required
def add_comment(campaign_id):
    campaign = _get_campaign_or_404(campaign_id)
    if campaign.status not in PUBLIC_STATUSES:
        abort(403)
    content = request.form.get("content", "").strip()
    parent_id = request.form.get("parent_id", type=int)
    if parent_id:
        parent = db.session.get(Comment, parent_id)
        if not parent or parent.campaign_id != campaign.id:
            parent_id = None
        elif parent.parent_id:
            # Yanıta yanıt verilirse tek seviye girintide ana yoruma bağla
            parent_id = parent.parent_id
    if len(content) < 3:
        flash("Yorum en az 3 karakter olmalıdır.", "danger")
    else:
        db.session.add(Comment(user_id=current_user.id, campaign_id=campaign.id, parent_id=parent_id, content=content[:1000]))
        db.session.commit()
        flash("Yanıtın paylaşıldı." if parent_id else "Yorumun paylaşıldı.", "success")
    return redirect(url_for("campaigns.detail", campaign_id=campaign.id) + "#yorumlar")


@bp.route("/yorum/<int:comment_id>/sil", methods=["POST"])
@login_required
def delete_comment(comment_id):
    comment = db.session.get(Comment, comment_id) or abort(404)
    if comment.user_id != current_user.id and not current_user.is_admin:
        abort(403)
    campaign_id = comment.campaign_id
    db.session.delete(comment)
    db.session.commit()
    flash("Yorum silindi.", "info")
    return redirect(url_for("campaigns.detail", campaign_id=campaign_id) + "#yorumlar")


@bp.route("/<int:campaign_id>/guncelleme", methods=["POST"])
@login_required
def add_update(campaign_id):
    campaign = _get_campaign_or_404(campaign_id)
    if current_user.id != campaign.creator_id:
        abort(403)
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    if len(title) < 3:
        flash("Güncelleme başlığı en az 3 karakter olmalıdır.", "danger")
    else:
        db.session.add(CampaignUpdate(campaign_id=campaign.id, title=title, content=content))
        db.session.commit()
        flash("Güncelleme destekçilerinle paylaşıldı.", "success")
    return redirect(url_for("campaigns.detail", campaign_id=campaign.id) + "#guncellemeler")
