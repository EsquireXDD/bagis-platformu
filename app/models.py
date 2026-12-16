"""Veritabanı modelleri — schema.sql ile birebir uyumlu 7 tablo."""
from datetime import date, datetime

from flask_login import UserMixin
from sqlalchemy import CheckConstraint, event
from sqlalchemy.engine import Engine
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager


# SQLite'ta foreign key kısıtlamalarını etkinleştir
@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    if dbapi_connection.__class__.__module__.startswith("sqlite3"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


# --------------------------------------------------------------------
# Sabitler
# --------------------------------------------------------------------
ROLES = {
    "donor": "Bağışçı",
    "campaigner": "Kampanya Sahibi",
    "admin": "Yönetici",
}

CAMPAIGN_STATUSES = {
    "draft": ("Taslak", "secondary"),
    "active": ("Onay Bekliyor", "warning"),
    "approved": ("Yayında", "success"),
    "completed": ("Tamamlandı", "primary"),
    "cancelled": ("İptal Edildi", "danger"),
}

PAYMENT_STATUSES = {
    "pending": ("Beklemede", "warning"),
    "completed": ("Tamamlandı", "success"),
    "refunded": ("İade Edildi", "danger"),
}


# --------------------------------------------------------------------
# Tablo 4: campaign_categories (N:N köprü tablosu)
# --------------------------------------------------------------------
campaign_categories = db.Table(
    "campaign_categories",
    db.Column("campaign_id", db.Integer, db.ForeignKey("campaigns.id", ondelete="CASCADE"), primary_key=True),
    db.Column("category_id", db.Integer, db.ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True),
)


# --------------------------------------------------------------------
# Tablo 1: users
# --------------------------------------------------------------------
class User(UserMixin, db.Model):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('donor', 'campaigner', 'admin')", name="ck_user_role"),)

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Text, nullable=False)
    email = db.Column(db.Text, unique=True, nullable=False)
    password_hash = db.Column(db.Text, nullable=False)
    role = db.Column(db.Text, nullable=False, default="donor")
    avatar_url = db.Column(db.Text)
    phone = db.Column(db.Text)
    phone_verified = db.Column(db.Boolean, default=False, nullable=False)
    bank_name = db.Column(db.Text)
    account_holder = db.Column(db.Text)
    iban = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    is_active_flag = db.Column("is_active", db.Boolean, default=True)

    campaigns = db.relationship("Campaign", back_populates="creator", cascade="all, delete-orphan", passive_deletes=True)
    donations = db.relationship("Donation", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)
    comments = db.relationship("Comment", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)

    def set_password(self, password: str) -> None:
        # Şifreler düz metin yerine PBKDF2-SHA256 ile hashlenir
        self.password_hash = generate_password_hash(password, method="pbkdf2:sha256")

    def check_password(self, password: str) -> bool:
        try:
            return check_password_hash(self.password_hash, password)
        except ValueError:
            return False

    @property
    def is_active(self) -> bool:  # Flask-Login: pasif kullanıcılar giriş yapamaz
        return bool(self.is_active_flag)

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_campaigner(self) -> bool:
        return self.role == "campaigner"

    @property
    def role_label(self) -> str:
        return ROLES.get(self.role, self.role)

    @property
    def has_bank_info(self) -> bool:
        return bool(self.bank_name and self.account_holder and self.iban)

    @property
    def masked_iban(self) -> str:
        if not self.iban:
            return ""
        raw = self.iban.replace(" ", "")
        if len(raw) < 8:
            return self.iban
        return f"{raw[:4]} •••• •••• •••• •••• •••• {raw[-2:]}"

    def to_dict(self):
        return {"id": self.id, "name": self.name, "role": self.role}


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# --------------------------------------------------------------------
# Tablo 2: categories
# --------------------------------------------------------------------
class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Text, unique=True, nullable=False)
    description = db.Column(db.Text)

    campaigns = db.relationship("Campaign", secondary=campaign_categories, back_populates="categories")

    ICONS = {
        "Eğitim": "bi-mortarboard",
        "Sağlık": "bi-heart-pulse",
        "Afet Yardımı": "bi-house-heart",
        "Çevre": "bi-tree",
        "Hayvan Hakları": "bi-balloon-heart",
        "Kişisel İhtiyaç": "bi-person-heart",
        "Eğlence": "bi-controller",
        "Teknoloji ve İnovasyon": "bi-cpu",
        "Kültür ve Sanat": "bi-palette",
        "Spor": "bi-trophy",
        "Girişimcilik": "bi-rocket-takeoff",
        "Çocuk ve Gençlik": "bi-stars",
        "Engelli Desteği": "bi-universal-access",
        "Gıda ve Beslenme": "bi-basket",
        "Kadın ve Eşitlik": "bi-people",
        "Bilim ve Araştırma": "bi-lightbulb",
        "Topluluk ve Mahalle": "bi-buildings",
    }

    @property
    def icon(self) -> str:
        return self.ICONS.get(self.name, "bi-tag")

    def to_dict(self):
        return {"id": self.id, "name": self.name, "description": self.description}


# --------------------------------------------------------------------
# Tablo 3: campaigns
# --------------------------------------------------------------------
class Campaign(db.Model):
    __tablename__ = "campaigns"
    __table_args__ = (
        CheckConstraint("goal_amount > 0", name="ck_goal_positive"),
        CheckConstraint(
            "status IN ('draft', 'active', 'approved', 'completed', 'cancelled')", name="ck_campaign_status"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    creator_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text)
    goal_amount = db.Column(db.Float, nullable=False)
    # Bilinçli denormalizasyon: toplanan miktar her bağışta güncellenir (SUM yerine)
    current_amount = db.Column(db.Float, default=0.0, nullable=False)
    status = db.Column(db.Text, nullable=False, default="draft")
    start_date = db.Column(db.DateTime)
    end_date = db.Column(db.DateTime)
    image_url = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)

    creator = db.relationship("User", back_populates="campaigns")
    categories = db.relationship("Category", secondary=campaign_categories, back_populates="campaigns")
    donations = db.relationship(
        "Donation", back_populates="campaign", cascade="all, delete-orphan", passive_deletes=True,
        order_by="Donation.created_at.desc()",
    )
    updates = db.relationship(
        "CampaignUpdate", back_populates="campaign", cascade="all, delete-orphan", passive_deletes=True,
        order_by="CampaignUpdate.created_at.desc()",
    )
    comments = db.relationship(
        "Comment", back_populates="campaign", cascade="all, delete-orphan", passive_deletes=True,
        order_by="Comment.created_at.desc()",
    )

    # ---------------- Görüntüleme yardımcıları ----------------
    @property
    def status_label(self) -> str:
        if self.status == "completed" and (self.current_amount or 0) < (self.goal_amount or 0):
            return "Sonlandı"
        return CAMPAIGN_STATUSES[self.status][0]

    @property
    def status_color(self) -> str:
        if self.status == "completed" and (self.current_amount or 0) < (self.goal_amount or 0):
            return "secondary"
        return CAMPAIGN_STATUSES[self.status][1]

    @property
    def progress(self) -> float:
        if not self.goal_amount:
            return 0.0
        return round(min(self.current_amount / self.goal_amount * 100, 100), 1)

    @property
    def seconds_left(self):
        if not self.end_date:
            return None
        return max(0, int((self.end_date - datetime.now()).total_seconds()))

    @property
    def days_left(self):
        if not self.end_date:
            return None
        return max(0, (self.end_date - datetime.now()).days)

    @property
    def end_iso(self) -> str:
        return self.end_date.strftime("%Y-%m-%dT%H:%M:%S") if self.end_date else ""

    @property
    def completed_donations(self):
        return [d for d in self.donations if d.payment_status == "completed"]

    @property
    def donor_count(self) -> int:
        return len({d.user_id for d in self.completed_donations})

    # ---------------- İş kuralları ----------------
    @property
    def can_receive_donations(self) -> bool:
        """Sadece admin tarafından onaylanmış ve süresi dolmamış kampanyalar bağış alabilir."""
        if self.status != "approved":
            return False
        if self.end_date and self.end_date <= datetime.now():
            return False
        return True

    @property
    def is_editable(self) -> bool:
        return self.status in ("draft", "active")

    def check_completion(self) -> None:
        """current_amount >= goal_amount ise kampanya otomatik tamamlanır."""
        if self.status == "approved" and self.current_amount >= self.goal_amount:
            self.status = "completed"

    def recalculate_amount(self) -> None:
        self.current_amount = sum(d.amount for d in self.donations if d.payment_status == "completed")

    def cancel(self) -> int:
        """Kampanyayı iptal eder ve tamamlanmış/bekleyen bağışları iade sürecine sokar."""
        refunded = 0
        for d in self.donations:
            if d.payment_status in ("completed", "pending"):
                d.payment_status = "refunded"
                refunded += 1
        self.current_amount = 0.0
        self.status = "cancelled"
        return refunded

    def to_dict(self, detail: bool = False):
        data = {
            "id": self.id,
            "title": self.title,
            "status": self.status,
            "status_label": self.status_label,
            "goal_amount": self.goal_amount,
            "current_amount": self.current_amount,
            "progress": self.progress,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "image_url": self.image_url,
            "creator": self.creator.to_dict() if self.creator else None,
            "categories": [c.name for c in self.categories],
            "donor_count": self.donor_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if detail:
            data["description"] = self.description
            data["updates"] = [u.to_dict() for u in self.updates]
        return data


# --------------------------------------------------------------------
# Tablo 5: donations
# --------------------------------------------------------------------
class Donation(db.Model):
    __tablename__ = "donations"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_amount_positive"),
        CheckConstraint("payment_status IN ('pending', 'completed', 'refunded')", name="ck_payment_status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    campaign_id = db.Column(db.Integer, db.ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    payment_status = db.Column(db.Text, default="completed")
    payment_token = db.Column(db.Text)
    provider_payment_id = db.Column(db.Text)
    payment_transaction_id = db.Column(db.Text)
    is_anonymous = db.Column(db.Boolean, default=False)
    message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship("User", back_populates="donations")
    campaign = db.relationship("Campaign", back_populates="donations")

    @property
    def donor_display_name(self) -> str:
        return "Anonim Bağışçı" if self.is_anonymous else self.user.name

    @property
    def status_label(self) -> str:
        return PAYMENT_STATUSES[self.payment_status][0]

    @property
    def status_color(self) -> str:
        return PAYMENT_STATUSES[self.payment_status][1]

    @property
    def avatar_tier(self) -> str:
        amt = self.amount or 0
        if amt >= 1000000:
            return "avatar-mythic"
        if amt > 100000:
            return "avatar-legend"
        if amt > 10000:
            return "avatar-ice"
        if amt > 1000:
            return "avatar-fire"
        return ""

    def to_dict(self):
        return {
            "id": self.id,
            "campaign_id": self.campaign_id,
            "donor": self.donor_display_name,
            "avatar_url": None if self.is_anonymous else (self.user.avatar_url if self.user else None),
            "amount": self.amount,
            "payment_status": self.payment_status,
            "message": self.message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# --------------------------------------------------------------------
# Tablo 6: campaign_updates
# --------------------------------------------------------------------
class CampaignUpdate(db.Model):
    __tablename__ = "campaign_updates"

    id = db.Column(db.Integer, primary_key=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False)
    title = db.Column(db.Text, nullable=False)
    content = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)

    campaign = db.relationship("Campaign", back_populates="updates")

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# --------------------------------------------------------------------
# Tablo 7: comments
# --------------------------------------------------------------------
class Comment(db.Model):
    __tablename__ = "comments"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    campaign_id = db.Column(db.Integer, db.ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False)
    parent_id = db.Column(db.Integer, db.ForeignKey("comments.id", ondelete="CASCADE"), nullable=True)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship("User", back_populates="comments")
    campaign = db.relationship("Campaign", back_populates="comments")
    replies = db.relationship(
        "Comment",
        backref=db.backref("parent", remote_side=[id]),
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Comment.created_at.asc()",
    )
