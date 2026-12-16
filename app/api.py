"""Modül 7: REST API — kampanya ve bağış verileri için JSON uç noktaları (salt okunur)."""
from flask import Blueprint, abort, jsonify, request
from sqlalchemy import func

from .extensions import db
from .models import Campaign, Category, Donation

bp = Blueprint("api", __name__)

PUBLIC_STATUSES = ("approved", "completed")


@bp.get("/")
def index():
    return jsonify({
        "name": "Bağış Platformu API",
        "version": "1.0",
        "endpoints": [
            "GET /api/campaigns?status=&category=&q=",
            "GET /api/campaigns/<id>",
            "GET /api/campaigns/<id>/donations",
            "GET /api/categories",
            "GET /api/stats",
        ],
    })


@bp.get("/campaigns")
def campaigns():
    query = Campaign.query.filter(Campaign.status.in_(PUBLIC_STATUSES))
    status = request.args.get("status")
    if status in PUBLIC_STATUSES:
        query = query.filter(Campaign.status == status)
    category = request.args.get("category", type=int)
    if category:
        query = query.filter(Campaign.categories.any(Category.id == category))
    q = request.args.get("q", "").strip()
    if q:
        query = query.filter(Campaign.title.ilike(f"%{q}%"))
    items = query.order_by(Campaign.created_at.desc()).all()
    return jsonify({"count": len(items), "results": [c.to_dict() for c in items]})


@bp.get("/campaigns/<int:campaign_id>")
def campaign_detail(campaign_id):
    campaign = db.session.get(Campaign, campaign_id)
    if not campaign or campaign.status not in PUBLIC_STATUSES:
        abort(404)
    return jsonify(campaign.to_dict(detail=True))


@bp.get("/campaigns/<int:campaign_id>/donations")
def campaign_donations(campaign_id):
    campaign = db.session.get(Campaign, campaign_id)
    if not campaign or campaign.status not in PUBLIC_STATUSES:
        abort(404)
    items = [d.to_dict() for d in campaign.donations if d.payment_status == "completed"]
    return jsonify({"campaign_id": campaign.id, "count": len(items), "results": items})


@bp.get("/categories")
def categories():
    return jsonify([c.to_dict() for c in Category.query.order_by(Category.name).all()])


@bp.get("/stats")
def stats():
    raised = db.session.query(func.coalesce(func.sum(Donation.amount), 0)).filter(
        Donation.payment_status == "completed").scalar()
    return jsonify({
        "total_raised": raised,
        "donation_count": Donation.query.filter_by(payment_status="completed").count(),
        "live_campaigns": Campaign.query.filter_by(status="approved").count(),
        "completed_campaigns": Campaign.query.filter_by(status="completed").count(),
    })


@bp.get("/legendary-donations")
def legendary_donations():
    """100.000 TL üzeri tamamlanmış bağışları döner (site geneli kutlama animasyonu için)."""
    items = (
        Donation.query.filter(Donation.payment_status == "completed", Donation.amount > 100000)
        .order_by(Donation.created_at.desc())
        .limit(5)
        .all()
    )
    return jsonify({
        "results": [
            {
                "id": d.id,
                "donor": d.donor_display_name,
                "initial": "?" if d.is_anonymous else (d.user.name[:1] if d.user and d.user.name else "?"),
                "avatar_url": None if d.is_anonymous else (d.user.avatar_url if d.user else None),
                "amount": d.amount,
                "message": d.message,
                "campaign_id": d.campaign_id,
                "campaign_title": d.campaign.title if d.campaign else "",
                "created_at": d.created_at.isoformat() if d.created_at else None,
            }
            for d in items
        ]
    })
