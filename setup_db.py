"""
Bağış ve Kampanya Takip Platformu - Veritabanı Kurulum Betiği
Bu betik schema.sql dosyasını okuyarak SQLite veritabanını (bagis_platformu.db)
oluşturur, örnek verileri yükler ve örnek analitik sorguları çalıştırır.
"""

import os
import sqlite3
import sys

# Windows konsolunda Türkçe karakterlerin düzgün görüntülenmesi için
if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    schema_path = os.path.join(base_dir, "schema.sql")
    db_path = os.path.join(base_dir, "bagis_platformu.db")

    print("=" * 70)
    print("  BAĞIŞ VE KAMPANYA TAKİP PLATFORMU - VERİTABANI KURULUMU")
    print("=" * 70)

    # schema.sql dosyasının varlığı kontrol ediliyor
    if not os.path.exists(schema_path):
        print(f"[HATA] Şema dosyası bulunamadı: {schema_path}")
        sys.exit(1)

    # Temiz bir başlangıç için eski veritabanı varsa silinir
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
            print("[BİLGİ] Önceki 'bagis_platformu.db' veritabanı temizlendi.")
        except Exception as e:
            print(f"[UYARI] Eski veritabanı dosyası silinemedi: {e}")

    print(f"[1/4] 'schema.sql' okunuyor...")
    with open(schema_path, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    print(f"[2/4] Veritabanı oluşturuluyor ve şema işletiliyor: {os.path.basename(db_path)}")
    try:
        conn = sqlite3.connect(db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        cursor = conn.cursor()
        cursor.executescript(schema_sql)
        conn.commit()
        print("[BAŞARILI] Tablolar ve örnek veriler başarıyla oluşturuldu!\n")
    except sqlite3.Error as e:
        print(f"[HATA] Veritabanı oluşturulurken hata meydana geldi: {e}")
        sys.exit(1)

    # Tablo kayıt sayılarını kontrol etme ve yazdırma
    print("-" * 70)
    print("  TABLO KAYIT SAYILARI ÖZETİ")
    print("-" * 70)

    tables = [
        ("users", "Kullanıcılar"),
        ("categories", "Kategoriler"),
        ("campaigns", "Kampanyalar"),
        ("campaign_categories", "Kampanya-Kategori İlişkileri (N:N)"),
        ("donations", "Bağışlar"),
        ("campaign_updates", "Kampanya Güncellemeleri"),
        ("comments", "Yorumlar")
    ]

    for table_name, description in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table_name};")
        count = cursor.fetchone()[0]
        print(f"  • {table_name:<20} ({description:<32}): {count:>2} kayıt")
    print("-" * 70)

    # Örnek 1: JOIN Sorgusu
    print("\n" + "=" * 70)
    print("  [Sorgu 1 - JOIN] Tüm Bağışlar, Bağışçı Adı ve Kampanya Başlığı")
    print("=" * 70)

    join_query = """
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
    """

    cursor.execute(join_query)
    donations = cursor.fetchall()

    print(f"{'ID':<4} | {'Bağışçı Adı':<16} | {'Tutar':<12} | {'Durum':<10} | {'Kampanya':<35}")
    print("-" * 85)
    for row in donations:
        don_id, donor_name, campaign_title, amount, status, created_at = row
        status_tr = {
            "completed": "Tamamlandı",
            "pending": "Beklemede",
            "refunded": "İade Edildi"
        }.get(status, status)
        short_campaign = (campaign_title[:32] + "...") if len(campaign_title) > 35 else campaign_title
        print(f"{don_id:<4} | {donor_name:<16} | {amount:>8.2f} TL | {status_tr:<10} | {short_campaign:<35}")

    # Örnek 2: GROUP BY Sorgusu
    print("\n" + "=" * 70)
    print("  [Sorgu 2 - GROUP BY] Kategori Başına Toplam Bağış Tutarı ve Adedi")
    print("=" * 70)

    group_by_query = """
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
    """

    cursor.execute(group_by_query)
    category_totals = cursor.fetchall()

    print(f"{'Kategori Adı':<22} | {'Tamamlanan Bağış Adedi':<24} | {'Toplam Tutar':<16}")
    print("-" * 70)
    for row in category_totals:
        category_name, donation_count, total_amount = row
        print(f"{category_name:<22} | {donation_count:>12} adet        | {total_amount:>10.2f} TL")

    print("=" * 70)
    print("[BİLGİ] Kurulum ve test sorguları başarıyla tamamlandı.")
    print("=" * 70)

    conn.close()

if __name__ == "__main__":
    main()
