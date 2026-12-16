# Umut — Bağış ve Kampanya Takip Platformu

Web Programlama ve Veritabanı Sistemleri Dönem Projesi  
**Hazırlayan:** Sedat Taha Yalçıner (`230304026`)  
**Dersin Sorumlusu:** Dr. Öğr. Üyesi Züleyha Yiner  
**Canlı Demo:** https://esquirexdd.pythonanywhere.com/

---

## Özellikler
- **7 İlişkili Tablo (3NF):** `users`, `campaigns`, `categories`, `campaign_categories` (N:N), `donations`, `campaign_updates`, `comments` (özyinelemeli yanıtlı).
- **Kampanya Yaşam Döngüsü:** `draft → active → approved → completed / cancelled`, saatlik anlık geri sayım, hedefe ulaşınca otomatik tamamlanma.
- **Güvenlik:** PBKDF2-SHA256 şifre hashleme + güçlü şifre kuralı, Flask-Login oturum yönetimi & kullanıcı yasaklama, SQLAlchemy ORM (SQL Injection koruması), `secrets.compare_digest` CSRF koruması, Jinja2 XSS koruması.
- **Doğrulama & Ödeme:** Twilio Verify SMS + tekil telefon doğrulama, 26 haneli Türkiye IBAN doğrulama, iyzico Sandbox 3D Secure & Refund API (otomatik yerel simülasyon yedekli).
- **REST API:** `/api/`, `/api/campaigns`, `/api/campaigns/<id>`, `/api/campaigns/<id>/donations`, `/api/categories`, `/api/stats`, `/api/legendary-donations`.
- **Arayüz:** Karanlık/Aydınlık ve Yılbaşı/Klasik tema seçici, canlı destekçi akışı, profil fotoğrafı yükleme, bağış tutarına göre özel bağışçı efektleri.

## Kurulum ve Çalıştırma
```bash
python -m venv venv
# Windows:
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python run.py
```
Tarayıcıda `http://127.0.0.1:5000` adresini açabilirsiniz.
