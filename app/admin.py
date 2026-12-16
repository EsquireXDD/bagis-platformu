"""Modül 6: Admin paneli — onay mekanizması, kullanıcı yönetimi, istatistikler."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import text

from .decorators import admin_required
from .extensions import db
from .models import Campaign, Donation, User
from .payments import refund_payment

bp = Blueprint("admin", __name__)

# Sunumdaki JOIN sorgusu: bağışçı + kampanya + bağış (3 tablo)
RECENT_DONATIONS_SQL = text("""
    SELECT d.id AS donation_id,
           CASE WHEN d.is_anonymous = 1 THEN 'Anonim Bağışçı' ELSE u.name END AS donor_name,
           u.name AS real_name,
           c.id AS campaign_id,
           c.title AS campaign_title,
           d.amount, d.payment_status, d.created_at
    FROM donations d
    JOIN users u ON d.user_id = u.id
    JOIN campaigns c ON d.campaign_id = c.id
    ORDER BY d.created_at DESC
    LIMIT 8
""")

# Sunumdaki GROUP BY sorgusu: kategori başına toplam bağış
CATEGORY_TOTALS_SQL = text("""
    SELECT cat.name AS category_name,
           COUNT(DISTINCT c.id) AS campaign_count,
           COUNT(DISTINCT d.id) AS donation_count,
           COALESCE(SUM(d.amount), 0.0) AS total_amount
    FROM categories cat
    LEFT JOIN campaign_categories cc ON cat.id = cc.category_id
    LEFT JOIN campaigns c ON cc.campaign_id = c.id
    LEFT JOIN donations d ON c.id = d.campaign_id AND d.payment_status = 'completed'
    GROUP BY cat.id, cat.name
    ORDER BY total_amount DESC
""")

STATUS_COUNTS_SQL = text("SELECT status, COUNT(*) AS n FROM campaigns GROUP BY status")

TOP_DONORS_SQL = text("""
    SELECT u.id, u.name, COUNT(d.id) AS donation_count, SUM(d.amount) AS total
    FROM users u
    JOIN donations d ON d.user_id = u.id AND d.payment_status = 'completed'
    GROUP BY u.id, u.name
    ORDER BY total DESC
    LIMIT 5
""")


@bp.route("/")
@admin_required
def dashboard():
    conn = db.session
    status_counts = {row.status: row.n for row in conn.execute(STATUS_COUNTS_SQL)}
    totals = conn.execute(text("""
        SELECT COALESCE(SUM(CASE WHEN payment_status='completed' THEN amount END), 0) AS raised,
               COALESCE(SUM(CASE WHEN payment_status='pending' THEN amount END), 0) AS pending,
               COALESCE(SUM(CASE WHEN payment_status='refunded' THEN amount END), 0) AS refunded,
               COUNT(*) AS cnt
        FROM donations
    """)).one()
    category_totals = conn.execute(CATEGORY_TOTALS_SQL).all()
    max_cat = max((r.total_amount for r in category_totals), default=0) or 1

    return render_template(
        "admin/dashboard.html",
        status_counts=status_counts,
        totals=totals,
        user_count=User.query.count(),
        recent=conn.execute(RECENT_DONATIONS_SQL).all(),
        category_totals=category_totals,
        max_cat=max_cat,
        top_donors=conn.execute(TOP_DONORS_SQL).all(),
        pending_campaigns=Campaign.query.filter_by(status="active").order_by(Campaign.created_at).all(),
    )


@bp.route("/kampanyalar")
@admin_required
def campaigns():
    status = request.args.get("durum", "")
    query = Campaign.query
    if status:
        query = query.filter_by(status=status)
    return render_template("admin/campaigns.html", campaigns=query.order_by(Campaign.created_at.desc()).all(),
                           status=status)


@bp.route("/kampanyalar/<int:campaign_id>/onayla", methods=["POST"])
@admin_required
def approve(campaign_id):
    campaign = db.session.get(Campaign, campaign_id) or abort(404)
    if campaign.status != "active":
        flash("Sadece onay bekleyen kampanyalar onaylanabilir.", "warning")
    else:
        campaign.status = "approved"
        campaign.check_completion()
        db.session.commit()
        flash(f"“{campaign.title}” onaylandı ve bağışa açıldı.", "success")
    return redirect(request.referrer or url_for("admin.campaigns"))


@bp.route("/kampanyalar/<int:campaign_id>/reddet", methods=["POST"])
@admin_required
def reject(campaign_id):
    campaign = db.session.get(Campaign, campaign_id) or abort(404)
    if campaign.status not in ("active", "approved"):
        flash("Bu kampanya mevcut durumunda reddedilemez/iptal edilemez.", "warning")
    else:
        refunded = campaign.cancel()
        db.session.commit()
        flash(f"“{campaign.title}” iptal edildi. {refunded} bağış iade sürecine alındı.", "info")
    return redirect(request.referrer or url_for("admin.campaigns"))


@bp.route("/kullanicilar")
@admin_required
def users():
    return render_template("admin/users.html", users=User.query.order_by(User.created_at.desc()).all())


@bp.route("/kullanicilar/<int:user_id>/durum", methods=["POST"])
@admin_required
def toggle_user(user_id):
    user = db.session.get(User, user_id) or abort(404)
    if user.id == current_user.id:
        flash("Kendi hesabınızı yasaklayamazsınız.", "warning")
    else:
        user.is_active_flag = not user.is_active_flag
        db.session.commit()
        flash(f"{user.name} {'yasağı kaldırıldı' if user.is_active_flag else 'yasaklandı'}.", "info")
    return redirect(url_for("admin.users"))


@bp.route("/kullanicilar/<int:user_id>/rol", methods=["POST"])
@admin_required
def change_role(user_id):
    user = db.session.get(User, user_id) or abort(404)
    role = request.form.get("role")
    if user.id == current_user.id:
        flash("Kendi rolünüzü değiştiremezsiniz.", "warning")
    elif role in ("donor", "campaigner", "admin"):
        user.role = role
        db.session.commit()
        flash(f"{user.name} artık {user.role_label}.", "info")
    return redirect(url_for("admin.users"))


@bp.route("/bagislar")
@admin_required
def donations():
    status = request.args.get("durum", "")
    query = Donation.query
    if status:
        query = query.filter_by(payment_status=status)
    return render_template("admin/donations.html", donations=query.order_by(Donation.created_at.desc()).all(),
                           status=status)


@bp.route("/bagislar/<int:donation_id>/<action>", methods=["POST"])
@admin_required
def donation_action(donation_id, action):
    donation = db.session.get(Donation, donation_id) or abort(404)
    campaign = donation.campaign
    if action == "onayla" and donation.payment_status == "pending":
        donation.payment_status = "completed"
        campaign.current_amount += donation.amount
        campaign.check_completion()
        flash("Bekleyen bağış onaylandı.", "success")
    elif action == "iade" and donation.payment_status in ("pending", "completed"):
        if donation.payment_status == "completed":
            ok, err = refund_payment(donation, request.remote_addr)
            if not ok:
                flash(f"iyzico iade hatası: {err}", "danger")
                return redirect(request.referrer or url_for("admin.donations"))
        donation.payment_status = "refunded"
        campaign.recalculate_amount()
        flash("Bağış iade edildi ve destekçiler listesinden kaldırıldı.", "info")
    else:
        flash("Geçersiz işlem.", "warning")
    db.session.commit()
    return redirect(request.referrer or url_for("admin.donations"))
