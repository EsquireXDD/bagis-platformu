# Bağış ve Kampanya Takip Platformu
### Web Programlama ve Veritabanı Sistemleri — Dönem Projesi Sunumu

---

## 1. Projenin Amacı

Bu platform, **hayırseverlerin bağış kampanyalarını takip etmesini, bağış yapmasını** ve **kampanya sahiplerinin kampanyalarını yönetmesini** sağlayan bir web uygulamasıdır.

### Gerçek Hayat Karşılığı
GoFundMe, Change.org ve Türkiye'deki Fonbulucu gibi platformlardan ilham alınmıştır. Sistemde kampanya oluşturma, bağış yapma, kampanya onay süreci ve detaylı raporlama bulunur.

---

## 2. Proje Kapsamı

### Kullanıcı Rolleri (3 rol)

| Rol | Açıklama | Temel Yetkiler |
|---|---|---|
| **Bağışçı (Donor)** | Kampanyalara bağış yapan kullanıcı | Kampanya görüntüleme, bağış yapma, yorum yazma, bağış geçmişini görme |
| **Kampanya Sahibi (Campaigner)** | Kampanya oluşturan kullanıcı | Kampanya CRUD, güncelleme paylaşma, bağış istatistiklerini görme |
| **Yönetici (Admin)** | Sistemi denetleyen kullanıcı | Kampanya onaylama/reddetme, kullanıcı yönetimi, sistem istatistikleri |

### Temel Modüller

1. **Kimlik Doğrulama**: Kayıt ol, giriş yap, çıkış yap
2. **Kampanya Yönetimi**: Oluştur, listele, düzenle, sil, durumu değiştir
3. **Bağış Sistemi**: Bağış yap, anonim bağış, bağış geçmişi
4. **Kategori Sistemi**: Kampanyaları kategorize etme (N:N ilişki)
5. **Yorum ve Güncelleme**: Kampanyalara yorum, kampanya sahibi güncellemeleri
6. **Admin Paneli**: Onay mekanizması, istatistik dashboard'u
7. **REST API**: Kampanya ve bağış verileri için JSON API

### İş Kuralları (Durum Makinesi)

Kampanyalar belirli durumlar arasında geçiş yapar:

```mermaid
stateDiagram-v2
    [*] --> Draft: Kampanya oluşturulur
    Draft --> Active: Sahibi yayınlar
    Active --> Approved: Admin onaylar
    Approved --> Completed: Hedefe ulaşıldı veya süre bitti
    Active --> Cancelled: Admin reddeder
    Draft --> Cancelled: Sahibi iptal eder
    Approved --> Cancelled: Admin iptal eder
```

**Kurallar:**
- Sadece **Approved** durumdaki kampanyalara bağış yapılabilir
- `current_amount ≥ goal_amount` olduğunda kampanya otomatik **Completed** olur
- Bitiş tarihi geçen kampanyalar otomatik kapanır
- İptal edilen kampanyada bağışlar iade sürecine girer

---

## 3. ER Diyagramı

```mermaid
erDiagram
    USERS ||--o{ CAMPAIGNS : "olusturur"
    USERS ||--o{ DONATIONS : "yapar"
    USERS ||--o{ COMMENTS : "yazar"
    CAMPAIGNS ||--o{ DONATIONS : "alir"
    CAMPAIGNS ||--o{ COMMENTS : "icerir"
    CAMPAIGNS ||--o{ CAMPAIGN_UPDATES : "guncellenir"
    CAMPAIGNS }o--o{ CATEGORIES : "kategorize_edilir"

    USERS {
        INTEGER id PK
        TEXT name "NOT NULL"
        TEXT email "UNIQUE NOT NULL"
        TEXT password_hash "NOT NULL"
        TEXT role "donor-campaigner-admin"
        TIMESTAMP created_at
        BOOLEAN is_active
    }

    CAMPAIGNS {
        INTEGER id PK
        INTEGER creator_id FK
        TEXT title "NOT NULL"
        TEXT description
        REAL goal_amount "NOT NULL"
        REAL current_amount "DEFAULT 0"
        TEXT status "draft-active-approved-completed-cancelled"
        DATE start_date
        DATE end_date
        TEXT image_url
        TIMESTAMP created_at
    }

    CATEGORIES {
        INTEGER id PK
        TEXT name "UNIQUE NOT NULL"
        TEXT description
    }

    CAMPAIGN_CATEGORIES {
        INTEGER campaign_id FK
        INTEGER category_id FK
    }

    DONATIONS {
        INTEGER id PK
        INTEGER user_id FK
        INTEGER campaign_id FK
        REAL amount "NOT NULL"
        TEXT payment_status "pending-completed-refunded"
        BOOLEAN is_anonymous "DEFAULT 0"
        TEXT message
        TIMESTAMP created_at
    }

    CAMPAIGN_UPDATES {
        INTEGER id PK
        INTEGER campaign_id FK
        TEXT title "NOT NULL"
        TEXT content
        TIMESTAMP created_at
    }

    COMMENTS {
        INTEGER id PK
        INTEGER user_id FK
        INTEGER campaign_id FK
        TEXT content "NOT NULL"
        TIMESTAMP created_at
    }
```

---

## 4. Veritabanı Tabloları Detayı

### 7 Tablo Özeti

| # | Tablo | Alan Sayısı | Açıklama |
|---|---|---|---|
| 1 | `users` | 7 | Tüm kullanıcılar ve rolleri |
| 2 | `campaigns` | 11 | Bağış kampanyaları |
| 3 | `categories` | 3 | Kampanya kategorileri |
| 4 | `campaign_categories` | 2 | Kampanya ↔ Kategori ara tablosu (N:N) |
| 5 | `donations` | 8 | Yapılan bağışlar |
| 6 | `campaign_updates` | 5 | Kampanya güncellemeleri |
| 7 | `comments` | 5 | Kullanıcı yorumları |

### İlişki Türleri

| İlişki | Tür | Açıklama |
|---|---|---|
| Users → Campaigns | **1:N** | Bir kullanıcı birden fazla kampanya oluşturabilir |
| Users → Donations | **1:N** | Bir kullanıcı birden fazla bağış yapabilir |
| Users → Comments | **1:N** | Bir kullanıcı birden fazla yorum yazabilir |
| Campaigns → Donations | **1:N** | Bir kampanya birden fazla bağış alabilir |
| Campaigns → Campaign_Updates | **1:N** | Bir kampanyanın birden fazla güncellemesi olabilir |
| Campaigns → Comments | **1:N** | Bir kampanyaya birden fazla yorum yazılabilir |
| Campaigns ↔ Categories | **N:N** | Bir kampanya birden fazla kategoride olabilir; bir kategoride birden fazla kampanya olabilir |

---

## 5. Normalizasyon Açıklaması (3NF)

### Birinci Normal Form (1NF) ✅
- Tüm alanlar **atomik** değer içerir (tekrarlayan grup yok)
- Her tabloda bir **birincil anahtar** (PK) tanımlıdır
- Örnek: Kategoriler ayrı bir `categories` tablosunda, kampanya tablosunda virgülle ayrılmış kategori listesi **yok**

### İkinci Normal Form (2NF) ✅
- 1NF sağlanmış durumda
- Tüm anahtar olmayan alanlar, birincil anahtara **tam fonksiyonel bağımlı**
- `campaign_categories` ara tablosunda kısmi bağımlılık yok — bileşik anahtar `(campaign_id, category_id)` ve ek alan bulunmuyor

### Üçüncü Normal Form (3NF) ✅
- 2NF sağlanmış durumda
- **Geçişli bağımlılık** yok
- Örnek: `donations` tablosunda kullanıcı adı saklanmaz → `user_id` FK ile `users` tablosuna referans verilir
- Örnek: `campaigns` tablosunda kategori adı saklanmaz → `campaign_categories` + `categories` ile ilişkilendirilir
- Her tablo yalnızca kendi varlığına ait bilgileri tutar

### Normalizasyon Kararları

| Karar | Gerekçe |
|---|---|
| `current_amount` kampanyada tutuluyor | Denormalizasyon — her seferinde SUM sorgusu çalıştırmak yerine performans için bağış sırasında güncellenir (hesaplanmış alan) |
| `role` alanı TEXT olarak users tablosunda | 3 sabit rol olduğu için ayrı `roles` tablosu gereksiz karmaşıklık yaratır |
| `campaign_categories` ara tablosu | N:N ilişki için zorunlu — normalizasyon gereği |

---

## 6. Örnek Sorgular

### JOIN Sorgusu — Bağış Detayları
```sql
-- Her bağışın bağışçı adı ve kampanya başlığı ile birlikte listelenmesi
SELECT 
    d.id AS bagis_id,
    u.name AS bagisci_adi,
    c.title AS kampanya_basligi,
    d.amount AS tutar,
    d.created_at AS tarih
FROM donations d
JOIN users u ON d.user_id = u.id
JOIN campaigns c ON d.campaign_id = c.id
ORDER BY d.created_at DESC;
```

### GROUP BY + Aggregate Sorgusu — Kategori İstatistikleri
```sql
-- Her kategorideki toplam bağış miktarı ve bağış sayısı
SELECT 
    cat.name AS kategori,
    COUNT(d.id) AS bagis_sayisi,
    COALESCE(SUM(d.amount), 0) AS toplam_bagis
FROM categories cat
LEFT JOIN campaign_categories cc ON cat.id = cc.category_id
LEFT JOIN campaigns c ON cc.campaign_id = c.id
LEFT JOIN donations d ON c.id = d.campaign_id
GROUP BY cat.name
ORDER BY toplam_bagis DESC;
```

---

## 7. Kullanılacak Teknolojiler

| Katman | Teknoloji |
|---|---|
| Backend | Python + Flask |
| Veritabanı | SQLite (geliştirme) → PostgreSQL (opsiyonel) |
| ORM | SQLAlchemy |
| Frontend | HTML + CSS + JavaScript + Jinja2 + Bootstrap 5 |
| Kimlik Doğrulama | Flask-Login + Werkzeug (şifre hashleme) |
| REST API | Flask route'ları (JSON response) |
| Deployment | Localhost gösterimi |
