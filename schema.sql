-- ====================================================================
-- Bağış ve Kampanya Takip Platformu Veritabanı Şeması (SQLite Uyumlu)
-- ====================================================================

PRAGMA foreign_keys = ON;

-- --------------------------------------------------------------------
-- Tablo 1: users (Kullanıcılar)
-- --------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('donor', 'campaigner', 'admin')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT 1
);

-- --------------------------------------------------------------------
-- Tablo 2: categories (Kategoriler)
-- --------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT
);

-- --------------------------------------------------------------------
-- Tablo 3: campaigns (Kampanyalar)
-- --------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS campaigns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    creator_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    goal_amount REAL NOT NULL CHECK (goal_amount > 0),
    current_amount REAL DEFAULT 0,
    status TEXT NOT NULL CHECK (status IN ('draft', 'active', 'approved', 'completed', 'cancelled')) DEFAULT 'draft',
    start_date DATE,
    end_date DATE,
    image_url TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (creator_id) REFERENCES users (id) ON DELETE CASCADE
);

-- --------------------------------------------------------------------
-- Tablo 4: campaign_categories (Kampanya - Kategori İlişki Tablosu / N:N)
-- --------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS campaign_categories (
    campaign_id INTEGER NOT NULL,
    category_id INTEGER NOT NULL,
    PRIMARY KEY (campaign_id, category_id),
    FOREIGN KEY (campaign_id) REFERENCES campaigns (id) ON DELETE CASCADE,
    FOREIGN KEY (category_id) REFERENCES categories (id) ON DELETE CASCADE
);

-- --------------------------------------------------------------------
-- Tablo 5: donations (Bağışlar)
-- --------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS donations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    campaign_id INTEGER NOT NULL,
    amount REAL NOT NULL CHECK (amount > 0),
    payment_status TEXT DEFAULT 'completed' CHECK (payment_status IN ('pending', 'completed', 'refunded')),
    is_anonymous BOOLEAN DEFAULT 0,
    message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (campaign_id) REFERENCES campaigns (id) ON DELETE CASCADE
);

-- --------------------------------------------------------------------
-- Tablo 6: campaign_updates (Kampanya Güncellemeleri)
-- --------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS campaign_updates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    campaign_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    content TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (campaign_id) REFERENCES campaigns (id) ON DELETE CASCADE
);

-- --------------------------------------------------------------------
-- Tablo 7: comments (Yorumlar)
-- --------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    campaign_id INTEGER NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (campaign_id) REFERENCES campaigns (id) ON DELETE CASCADE
);

-- ====================================================================
-- Örnek Veriler (Sample Data)
-- ====================================================================

-- 5 Kullanıcı (2 donor, 2 campaigner, 1 admin)
INSERT INTO users (id, name, email, password_hash, role, created_at, is_active) VALUES
(1, 'Ahmet Yılmaz', 'ahmet.yilmaz@ornek.com', 'pbkdf2:sha256:1000$hash1$xyz', 'donor', '2026-01-10 10:00:00', 1),
(2, 'Ayşe Demir', 'ayse.demir@ornek.com', 'pbkdf2:sha256:1000$hash2$xyz', 'donor', '2026-01-12 11:30:00', 1),
(3, 'Mehmet Kaya', 'mehmet.kaya@ornek.com', 'pbkdf2:sha256:1000$hash3$xyz', 'campaigner', '2026-01-05 09:15:00', 1),
(4, 'Zeynep Çelik', 'zeynep.celik@ornek.com', 'pbkdf2:sha256:1000$hash4$xyz', 'campaigner', '2026-01-08 14:20:00', 1),
(5, 'Ali Öztürk', 'admin@bagisplatformu.org', 'pbkdf2:sha256:1000$hashadmin$xyz', 'admin', '2026-01-01 08:00:00', 1);

-- 5 Kategori
INSERT INTO categories (id, name, description) VALUES
(1, 'Eğitim', 'Eğitim bursları, kırtasiye destekleri ve köy okullarına malzeme yardımları'),
(2, 'Sağlık', 'Medikal cihaz, tedavi masrafları ve ameliyat destek kampanyaları'),
(3, 'Afet Yardımı', 'Deprem, yangın ve sel gibi doğal afetlerde acil insani yardım faaliyetleri'),
(4, 'Çevre', 'Ağaçlandırma, fidan dikimi, çevre koruma ve geri dönüşüm projeleri'),
(5, 'Hayvan Hakları', 'Sokak hayvanları için beslenme, kısırlaştırma, barınak ve tıbbi bakım destekleri');

-- 4 Kampanya (Farklı durumlarda: approved, active, completed, draft)
INSERT INTO campaigns (id, creator_id, title, description, goal_amount, current_amount, status, start_date, end_date, image_url, created_at) VALUES
(1, 3, 'Köy Okullarına Bilgisayar Laboratuvarı', 'Anadolu''daki 3 köy okuluna toplam 30 adet bilgisayar temini.', 50000.0, 15000.0, 'approved', '2026-02-01', '2026-06-01', 'https://ornek.org/images/bilgisayar-lab.jpg', '2026-01-20 10:00:00'),
(2, 4, 'Sokak Hayvanları Kış Barınağı ve Mama Desteği', 'Soğuk kış günlerinde sahipsiz canlar için 100 kulübe ve 2 ton mama sağlanması.', 25000.0, 18500.0, 'active', '2026-01-15', '2026-04-15', 'https://ornek.org/images/hayvan-barinagi.jpg', '2026-01-10 15:30:00'),
(3, 3, 'Deprem Bölgesi Çocukları İçin Mobil Kütüphane', 'Afet bölgesindeki çocuklara kitap, akıl oyunları ve atölye imkanı sunan gezici araç.', 40000.0, 42500.0, 'completed', '2026-01-01', '2026-02-28', 'https://ornek.org/images/mobil-kutuphane.jpg', '2025-12-25 11:00:00'),
(4, 4, 'Hatıra Ormanı Fidan Dikim Seferberliği', 'Gelecek nesillere nefes olmak amacıyla 5000 fidan dikimi.', 30000.0, 0.0, 'draft', '2026-04-01', '2026-09-01', 'https://ornek.org/images/hatira-ormani.jpg', '2026-02-01 09:00:00');

-- Kampanya - Kategori Eşleştirmeleri (N:N junction entries)
INSERT INTO campaign_categories (campaign_id, category_id) VALUES
(1, 1), -- Kampanya 1 -> Eğitim
(2, 5), -- Kampanya 2 -> Hayvan Hakları
(3, 1), -- Kampanya 3 -> Eğitim
(3, 3), -- Kampanya 3 -> Afet Yardımı (Çoklu kategori örneği)
(4, 4); -- Kampanya 4 -> Çevre

-- 8 Bağış (Farklı kampanyalara, anonim ve mesaj seçenekleriyle)
INSERT INTO donations (id, user_id, campaign_id, amount, payment_status, is_anonymous, message, created_at) VALUES
(1, 1, 1, 5000.00, 'completed', 0, 'Köy çocuklarının teknolojiye erişebilmesi dileğiyle.', '2026-02-05 14:10:00'),
(2, 2, 1, 10000.00, 'completed', 0, 'Eğitime destek olmak en büyük görevimiz.', '2026-02-08 16:45:00'),
(3, 1, 2, 3500.00, 'completed', 1, 'Minik patilere şifa ve sıcak yuva olsun.', '2026-01-20 12:00:00'),
(4, 2, 2, 15000.00, 'completed', 0, 'Mama ve kulübe çalışmalarında kolaylıklar dilerim.', '2026-01-25 18:30:00'),
(5, 1, 3, 20000.00, 'completed', 0, 'Afetzede miniklerin yüzü gülsün.', '2026-01-05 09:20:00'),
(6, 2, 3, 22500.00, 'completed', 1, 'Hayırlara vesile olsun.', '2026-01-18 10:15:00'),
(7, 1, 2, 1000.00, 'pending', 0, 'Banka EFT onayı bekleniyor.', '2026-02-01 11:00:00'),
(8, 2, 1, 2000.00, 'refunded', 0, 'Mükerrer gönderim sebebiyle iade talebi yapıldı.', '2026-02-09 13:00:00');

-- 3 Kampanya Güncellemesi
INSERT INTO campaign_updates (id, campaign_id, title, content, created_at) VALUES
(1, 1, 'Tedarikçi Görüşmeleri Tamamlandı', 'Okullara kurulacak bilgisayarlar için en uygun fiyat ve garanti şartları belirlendi.', '2026-02-12 10:00:00'),
(2, 2, 'İlk 50 Kulübe Dağıtıldı', 'Gönüllülerimizle birlikte sahadaki ilk parti kulübeleri can dostlarımıza yerleştirdik.', '2026-01-28 15:00:00'),
(3, 3, 'Kütüphane Otobüsü Faaliyete Başladı', 'Bütçe hedefi tamamlandı; gezici otobüs ilk köy ziyaretlerini gerçekleştirdi.', '2026-02-15 11:30:00');

-- 4 Yorum
INSERT INTO comments (id, user_id, campaign_id, content, created_at) VALUES
(1, 1, 1, 'Çok kıymetli bir proje, ilk aşamada bilgisayar parçalarının ulaştığını görmek harika olurdu.', '2026-02-06 09:00:00'),
(2, 2, 2, 'Kulübelerin su geçirmez malzemeden yapılmış olması çok iyi düşünülmüş.', '2026-01-29 17:20:00'),
(3, 1, 3, 'Çocukların kütüphane önündeki mutluluğunu fotoğraflarda görmek paha biçilemez.', '2026-02-16 14:05:00'),
(4, 2, 3, 'Emeği geçen tüm ekibe ve gönüllülere yürekten teşekkür ederiz.', '2026-02-17 18:00:00');

-- ====================================================================
-- Örnek Sorgular (Example Queries)
-- ====================================================================

-- Example JOIN query: List all donations with donor name and campaign title
SELECT 
    d.id AS donation_id,
    CASE 
        WHEN d.is_anonymous = 1 THEN 'Anonim Bağışçı' 
        ELSE u.name 
    END AS donor_name,
    c.title AS campaign_title,
    d.amount,
    d.payment_status,
    d.created_at
FROM donations d
JOIN users u ON d.user_id = u.id
JOIN campaigns c ON d.campaign_id = c.id
ORDER BY d.id ASC;

-- Example GROUP BY query: Total donations per category
SELECT 
    cat.name AS category_name,
    COUNT(DISTINCT d.id) AS total_donations_count,
    COALESCE(SUM(d.amount), 0.0) AS total_amount
FROM categories cat
LEFT JOIN campaign_categories cc ON cat.id = cc.category_id
LEFT JOIN campaigns c ON cc.campaign_id = c.id
LEFT JOIN donations d ON c.id = d.campaign_id AND d.payment_status = 'completed'
GROUP BY cat.id, cat.name
ORDER BY total_amount DESC;
