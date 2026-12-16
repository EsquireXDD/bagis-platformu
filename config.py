import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")

load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "gelistirme-icin-gizli-anahtar-degistirin")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(INSTANCE_DIR, "app.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CAMPAIGNS_PER_PAGE = 9

    # iyzico Sandbox / Canlı ayarları (.env dosyasından okunur)
    IYZICO_API_KEY = os.environ.get("IYZICO_API_KEY", "").strip()
    IYZICO_SECRET_KEY = os.environ.get("IYZICO_SECRET_KEY", "").strip()
    IYZICO_BASE_URL = os.environ.get("IYZICO_BASE_URL", "sandbox-api.iyzipay.com").strip()

    # Twilio Verify SMS ayarları (.env dosyasından okunur)
    TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "").strip()
    TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "").strip()
    TWILIO_VERIFY_SERVICE_SID = os.environ.get("TWILIO_VERIFY_SERVICE_SID", "").strip()
