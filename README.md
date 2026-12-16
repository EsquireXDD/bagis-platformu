# Umut — Bağış ve Kampanya Takip Platformu

**Ders:** Web Programlama ve Veritabanı Sistemleri — Dönem Projesi  
**Hazırlayan:** Sedat Taha Yalçıner (`230304026`)  
**Dersin Sorumlusu:** Dr. Öğr. Üyesi Züleyha Yiner  
**Canlı Demo (HTTPS):** https://esquirexdd.pythonanywhere.com/

---

## Projenin Amacı ve Ne Yaptığı

**Umut**, hayırseverlerin sosyal yardım ve proje kampanyalarını şeffaf biçimde inceleyip destek olmasını, kampanya sahiplerinin süreçlerini güncelleme ve istatistiklerle yönetmesini, sistem yöneticilerinin ise onay/denetim mekanizmasını çalıştırmasını sağlayan tam kapsamlı bir web uygulamasıdır.

### Temel Özellikler
- **7 İlişkili Tablo (3NF):** `users`, `campaigns`, `categories` (17 kategori), `campaign_categories` (N:N), `donations`, `campaign_updates`, `comments` (özyinelemeli yanıtlı).
- **Kampanya Yaşam Döngüsü (Durum Makinesi):** `draft → active → approved → completed / cancelled`; yalnızca yönetici onaylı kampanyalar bağış alır, hedef tutarına ulaşınca veya bitiş tarih-saati dolunca kampanya otomatik kapanır.
- **Güvenlik Katmanları:** PBKDF2-SHA256 şifre hashleme + güçlü şifre politikası, Flask-Login oturum yönetimi & kullanıcı yasaklama, SQLAlchemy ORM (SQL Injection koruması), `secrets.compare_digest` ile CSRF koruması, Jinja2 XSS koruması ve güvenli dosya yükleme.
- **Doğrulama & Ödeme:** Twilio Verify SMS + tekil telefon doğrulama, 26 haneli Türkiye IBAN doğrulama, iyzico Sandbox 3D Secure ödeme & Refund API entegrasyonu (otomatik yerel simülasyon yedekli).
- **Analitik SQL & REST API:** Yönetici panelinde 3-tablo `JOIN` ve `LEFT JOIN + GROUP BY` raporları; 7 adet salt okunur JSON REST API uç noktası (`/api/campaigns`, `/api/stats`, `/api/categories` vb.).
- **Modern Arayüz:** Karanlık/Aydınlık ve Yılbaşı/Klasik tema geçişi, saatlik anlık geri sayım, canlı destekçi akışı, profil fotoğrafı yükleme ve bağış tutarına göre özel bağışçı efektleri.

---

## Kullanılan Teknolojiler

| Katman | Teknoloji | Açıklama |
|---|---|---|
| **Backend** | Python 3, Flask 3 | Blueprint tabanlı modüler MVC mimarisi |
| **Veritabanı & ORM** | SQLite, Flask-SQLAlchemy | `PRAGMA foreign_keys=ON` ve `CHECK` kısıtlamalı 3NF şema |
| **Kimlik & Güvenlik** | Flask-Login, Werkzeug, `secrets` | PBKDF2-SHA256 hashleme, oturum yönetimi, CSRF koruması |
| **Frontend** | HTML5, CSS3, Vanilla JS, Jinja2 | Responsive Bento Grid & Glassmorphism arayüz, canlı geri sayım |
| **Ödeme & SMS** | `iyzipay`, `twilio` | iyzico Sandbox 3D Secure/Refund & Twilio Verify SMS |
| **Canlı Yayın** | PythonAnywhere (WSGI + HTTPS) | Kalıcı SQLite ve dosya depolaması |

---

## Nasıl Çalıştırılır?

### 1. Depoyu Klonlayın
```bash
git clone https://github.com/EsquireXDD/bagis-platformu.git
cd bagis-platformu
```

### 2. Sanal Ortam Oluşturun ve Bağımlılıkları Kurun
```bash
python -m venv venv
# Windows (PowerShell):
.\venv\Scripts\activate
# macOS / Linux:
# source venv/bin/activate

pip install -r requirements.txt
```

### 3. Ortam Değişkenlerini Hazırlayın (İsteğe Bağlı)
```bash
copy .env.example .env
```
> `.env` dosyasındaki iyzico ve Twilio anahtarları boş bırakılsa bile uygulama dahili **ödeme ve SMS simülasyonu** ile eksiksiz çalışır.

### 4. Uygulamayı Başlatın
```bash
python run.py
```
Tarayıcıda **http://127.0.0.1:5000** adresini açabilirsiniz *(ilk açılışta 17 kategori ve yönetici hesabı otomatik oluşturulur)*.

---

## Proje Klasör Yapısı

```text
bagis-platformu/
├── app/
│   ├── __init__.py          # Application factory, CSRF koruması, süre dolumu kancası
│   ├── models.py            # 7 tablolu 3NF SQLAlchemy modelleri ve iş kuralları
│   ├── auth.py              # Kayıt, giriş/çıkış, güçlü şifre ve telefon doğrulama
│   ├── main.py              # Ana sayfa, profil, IBAN, bağış geçmişi ve iade
│   ├── campaigns.py         # Kampanya CRUD, bağış akışı, yanıtlı yorumlar, güncellemeler
│   ├── admin.py             # Yönetici onay, kullanıcı yasaklama, JOIN/GROUP BY raporları
│   ├── api.py               # 7 uç noktalı JSON REST API
│   ├── payments.py          # iyzico Sandbox Checkout Form & Refund API
│   ├── sms.py               # Twilio Verify SMS servisi
│   ├── static/              # CSS, JS ve statik görseller
│   └── templates/           # Jinja2 HTML şablonları
├── config.py                # Uygulama ve .env yapılandırması
├── run.py                   # Giriş noktası (yerel & WSGI)
├── schema.sql               # Ham SQLite veritabanı şeması ve örnek sorgular
├── requirements.txt         # Python bağımlılıkları
├── .env.example             # Örnek ortam değişkenleri şablonu
├── .gitignore               # Gizli dosya (.env, venv, .db) dışlama kuralları
└── Umut_Bagis_Platformu_Proje_Raporu.pdf
```
