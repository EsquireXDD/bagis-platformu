"""Twilio Verify ile gerçek SMS doğrulama servisi."""
import re

from flask import current_app


def is_twilio_configured() -> bool:
    sid = current_app.config.get("TWILIO_ACCOUNT_SID", "")
    token = current_app.config.get("TWILIO_AUTH_TOKEN", "")
    service = current_app.config.get("TWILIO_VERIFY_SERVICE_SID", "")
    return bool(sid and token and service and "xxxx" not in sid and "xxxx" not in service)


def to_e164_tr(formatted_phone: str) -> str:
    """'0532 555 44 33' -> '+905325554433'"""
    digits = re.sub(r"\D", "", formatted_phone or "")
    if digits.startswith("0") and len(digits) == 11:
        return "+90" + digits[1:]
    if digits.startswith("90") and len(digits) == 12:
        return "+" + digits
    return "+" + digits


def send_sms_otp(formatted_phone: str):
    """Twilio Verify üzerinden SMS kodu gönderir. (ok: bool, error: str | None)"""
    from twilio.rest import Client

    try:
        client = Client(
            current_app.config["TWILIO_ACCOUNT_SID"],
            current_app.config["TWILIO_AUTH_TOKEN"],
        )
        client.verify.v2.services(
            current_app.config["TWILIO_VERIFY_SERVICE_SID"]
        ).verifications.create(to=to_e164_tr(formatted_phone), channel="sms")
        return True, None
    except Exception as exc:
        return False, f"SMS gönderilemedi: {exc}"


def check_sms_otp(formatted_phone: str, code: str):
    """Twilio Verify üzerinden 6 haneli kodu doğrular. (ok: bool, error: str | None)"""
    from twilio.rest import Client

    try:
        client = Client(
            current_app.config["TWILIO_ACCOUNT_SID"],
            current_app.config["TWILIO_AUTH_TOKEN"],
        )
        check = client.verify.v2.services(
            current_app.config["TWILIO_VERIFY_SERVICE_SID"]
        ).verification_checks.create(to=to_e164_tr(formatted_phone), code=code)
        if check.status == "approved":
            return True, None
        return False, "Doğrulama kodu hatalı veya süresi dolmuş."
    except Exception as exc:
        return False, f"Doğrulama hatası: {exc}"
