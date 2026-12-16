"""Örnek veri yükleyici — schema.sql'deki örnek verilerin gerçek şifre hash'leriyle uygulamaya uyarlanmış hali.
Tarihler, demonun her zaman canlı görünmesi için bugüne göre göreli hesaplanır.
"""
from datetime import date, datetime, timedelta

from .extensions import db
from .models import Campaign, CampaignUpdate, Category, Comment, Donation, User

DEMO_PASSWORD = "Sifre123"


def _ago(days, hour=12):
    return datetime.combine(date.today() - timedelta(days=days), datetime.min.time()).replace(hour=hour)


def seed_database():
    db.drop_all()
    db.create_all()
    today = date.today()

    users = [
        User(id=1, name="Ahmet Yılmaz", email="ahmet.yilmaz@ornek.com", role="donor", created_at=_ago(120)),
        User(id=2, name="Ayşe Demir", email="ayse.demir@ornek.com", role="donor", created_at=_ago(118)),
        User(id=3, name="Mehmet Kaya", email="mehmet.kaya@ornek.com", role="campaigner", phone="0532 100 20 30", phone_verified=True, created_at=_ago(125)),
        User(id=4, name="Zeynep Çelik", email="zeynep.celik@ornek.com", role="campaigner", phone_verified=False, created_at=_ago(122)),
        User(id=5, name="Ali Öztürk", email="admin@bagisplatformu.org", role="admin", phone_verified=True, created_at=_ago(130)),
        User(id=6, name="Elif Arslan", email="elif.arslan@ornek.com", role="donor", created_at=_ago(60)),
    ]
    for u in users:
        u.set_password(DEMO_PASSWORD)

    owner_admin = User(
        id=7,
        name="Sedat Taha",
        email="sedattaha5455@gmail.com",
        role="admin",
        phone_verified=True,
        created_at=datetime.now(),
    )
    owner_admin.set_password("19071907")
    users.append(owner_admin)
    db.session.add_all(users)

    cats = {
        1: Category(id=1, name="Eğitim", description="Eğitim bursları, kırtasiye destekleri ve köy okullarına malzeme yardımları"),
        2: Category(id=2, name="Sağlık", description="Medikal cihaz, tedavi masrafları ve ameliyat destek kampanyaları"),
        3: Category(id=3, name="Afet Yardımı", description="Deprem, yangın ve sel gibi doğal afetlerde acil insani yardım faaliyetleri"),
        4: Category(id=4, name="Çevre", description="Ağaçlandırma, fidan dikimi, çevre koruma ve geri dönüşüm projeleri"),
        5: Category(id=5, name="Hayvan Hakları", description="Sokak hayvanları için beslenme, kısırlaştırma, barınak ve tıbbi bakım destekleri"),
    }
    db.session.add_all(cats.values())

    def camp(id, creator, title, desc, goal, status, start, end, cat_ids, created):
        return Campaign(
            id=id, creator_id=creator, title=title, description=desc, goal_amount=goal, current_amount=0.0,
            status=status, start_date=today + timedelta(days=start), end_date=today + timedelta(days=end),
            categories=[cats[i] for i in cat_ids], created_at=_ago(created),
        )

    campaigns = [
        camp(1, 3, "Köy Okullarına Bilgisayar Laboratuvarı",
             "Anadolu'daki 3 köy okuluna toplam 30 adet bilgisayar temini. Kars, Ardahan ve Muş'taki birleştirilmiş "
             "sınıflı okullarımızda 200'ü aşkın öğrenci ilk kez kodlama ve dijital okuryazarlık dersleriyle tanışacak. "
             "Bağışlarınız; bilgisayarlar, ağ altyapısı ve bir yıllık gönüllü eğitmen desteği için kullanılacak.",
             50000, "approved", -40, 75, [1], 45),
        camp(2, 4, "Sokak Hayvanları Kış Barınağı ve Mama Desteği",
             "Soğuk kış günlerinde sahipsiz canlar için 100 kulübe ve 2 ton mama sağlanması. Kulübeler geri dönüştürülmüş, "
             "su geçirmez malzemeden üretiliyor ve gönüllü veteriner ekibimizle birlikte mahallelere yerleştiriliyor.",
             25000, "approved", -30, 45, [5], 35),
        camp(3, 3, "Deprem Bölgesi Çocukları İçin Mobil Kütüphane",
             "Afet bölgesindeki çocuklara kitap, akıl oyunları ve atölye imkanı sunan gezici araç. Otobüsümüz her hafta "
             "konteyner kentleri dolaşarak okuma saatleri, bilim atölyeleri ve psikososyal destek oyunları düzenliyor.",
             40000, "completed", -100, -20, [1, 3], 110),
        camp(4, 4, "Hatıra Ormanı Fidan Dikim Seferberliği",
             "Gelecek nesillere nefes olmak amacıyla 5000 fidan dikimi. Orman Genel Müdürlüğü ile belirlenen yangın "
             "sahasında, yerel türlerden oluşan bir hatıra ormanı kuruyoruz.",
             30000, "draft", 20, 180, [4], 5),
        camp(5, 3, "Çocuk Onkoloji Servisine Oyun Odası",
             "Uzun tedavi süreçlerinde çocukların hastane koridorlarında değil, renkli ve güvenli bir oyun alanında "
             "vakit geçirmesi için servis içinde steril bir oyun ve hobi odası kuruyoruz.",
             60000, "approved", -15, 90, [2], 18),
        camp(6, 4, "Ege Kıyılarında Mikroplastik Temizliği",
             "Gönüllü dalgıçlar ve öğrencilerle birlikte 12 koyda kıyı ve deniz dibi temizliği; toplanan atıklar "
             "geri dönüşüme kazandırılıyor ve sonuçlar açık veriyle paylaşılıyor.",
             35000, "active", 5, 120, [4], 3),
    ]
    db.session.add_all(campaigns)
    db.session.flush()

    donations = [
        (1, 1, 1, 5000, "completed", False, "Köy çocuklarının teknolojiye erişebilmesi dileğiyle.", 38),
        (2, 2, 1, 10000, "completed", False, "Eğitime destek olmak en büyük görevimiz.", 35),
        (3, 1, 2, 3500, "completed", True, "Minik patilere şifa ve sıcak yuva olsun.", 28),
        (4, 2, 2, 15000, "completed", False, "Mama ve kulübe çalışmalarında kolaylıklar dilerim.", 22),
        (5, 1, 3, 20000, "completed", False, "Afetzede miniklerin yüzü gülsün.", 90),
        (6, 2, 3, 22500, "completed", True, "Hayırlara vesile olsun.", 70),
        (7, 1, 2, 1000, "pending", False, "Banka EFT onayı bekleniyor.", 3),
        (8, 2, 1, 2000, "refunded", False, "Mükerrer gönderim sebebiyle iade talebi yapıldı.", 30),
        (9, 6, 5, 7500, "completed", False, "Tüm minik kahramanlara güç ve sabır diliyorum.", 10),
        (10, 1, 5, 4000, "completed", True, None, 6),
        (11, 6, 1, 2500, "completed", False, "Kodlamayı öğrenen ilk köy okulu sizin olsun!", 4),
        (12, 6, 2, 1250, "completed", False, "Kış çok sert geçiyor, iyi ki varsınız.", 1),
    ]
    for id_, uid, cid, amt, st, anon, msg, days in donations:
        db.session.add(Donation(id=id_, user_id=uid, campaign_id=cid, amount=amt, payment_status=st,
                                is_anonymous=anon, message=msg, created_at=_ago(days, 9 + id_ % 10)))
    db.session.flush()

    # Denormalize alanı bağışlardan hesapla
    for c in campaigns:
        db.session.refresh(c)
        c.recalculate_amount()

    db.session.add_all([
        CampaignUpdate(campaign_id=1, title="Tedarikçi Görüşmeleri Tamamlandı",
                       content="Okullara kurulacak bilgisayarlar için en uygun fiyat ve garanti şartları belirlendi.",
                       created_at=_ago(25)),
        CampaignUpdate(campaign_id=2, title="İlk 50 Kulübe Dağıtıldı",
                       content="Gönüllülerimizle birlikte sahadaki ilk parti kulübeleri can dostlarımıza yerleştirdik.",
                       created_at=_ago(15)),
        CampaignUpdate(campaign_id=3, title="Kütüphane Otobüsü Faaliyete Başladı",
                       content="Bütçe hedefi tamamlandı; gezici otobüs ilk köy ziyaretlerini gerçekleştirdi.",
                       created_at=_ago(18)),
    ])
    db.session.add_all([
        Comment(user_id=1, campaign_id=1, content="Çok kıymetli bir proje, ilk aşamada bilgisayar parçalarının ulaştığını görmek harika olurdu.", created_at=_ago(37)),
        Comment(user_id=2, campaign_id=2, content="Kulübelerin su geçirmez malzemeden yapılmış olması çok iyi düşünülmüş.", created_at=_ago(21)),
        Comment(user_id=1, campaign_id=3, content="Çocukların kütüphane önündeki mutluluğunu fotoğraflarda görmek paha biçilemez.", created_at=_ago(17)),
        Comment(user_id=2, campaign_id=3, content="Emeği geçen tüm ekibe ve gönüllülere yürekten teşekkür ederiz.", created_at=_ago(16)),
    ])
    db.session.commit()
