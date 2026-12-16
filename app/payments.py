"""iyzico Sandbox / Checkout Form (3D Secure) ödeme servisi."""
import json

import iyzipay
from flask import current_app


def is_iyzico_configured() -> bool:
    api_key = current_app.config.get("IYZICO_API_KEY", "")
    secret_key = current_app.config.get("IYZICO_SECRET_KEY", "")
    return bool(api_key and secret_key and "BURAYA_" not in api_key and "BURAYA_" not in secret_key)


def _options() -> dict:
    base_url = current_app.config.get("IYZICO_BASE_URL", "sandbox-api.iyzipay.com")
    base_url = base_url.replace("https://", "").replace("http://", "").rstrip("/")
    return {
        "api_key": current_app.config["IYZICO_API_KEY"],
        "secret_key": current_app.config["IYZICO_SECRET_KEY"],
        "base_url": base_url,
    }


def _is_sandbox() -> bool:
    return "sandbox" in current_app.config.get("IYZICO_BASE_URL", "sandbox-api.iyzipay.com").lower()


def _charge_price_str(amount: float) -> str:
    """iyzico Sandbox tek işlemde >=100.000 TL'yi reddettiği için yüksek tutarlarda 1 TL kart doğrulaması yapılır."""
    if _is_sandbox() and amount >= 100000:
        return "1.00"
    return f"{amount:.2f}"


def init_checkout_form(donation, user, campaign, callback_url: str, ip_address: str = "127.0.0.1"):
    """iyzico Checkout Form başlatır. (checkout_form_content, token, error_message) döndürür."""
    parts = (user.name or "Bağışçı").strip().split(" ", 1)
    first_name = parts[0]
    last_name = parts[1] if len(parts) > 1 else "Kullanıcı"
    price_str = _charge_price_str(donation.amount)
    cat_name = campaign.categories[0].name if campaign.categories else "Bağış"

    buyer = {
        "id": f"USR-{user.id}",
        "name": first_name,
        "surname": last_name,
        "gsmNumber": "+905350000000",
        "email": user.email,
        "identityNumber": "11111111111",  # Sandbox test kimlik no
        "registrationAddress": "İstanbul, Türkiye",
        "ip": ip_address or "127.0.0.1",
        "city": "Istanbul",
        "country": "Turkey",
    }
    address = {
        "contactName": user.name or "Bağışçı",
        "city": "Istanbul",
        "country": "Turkey",
        "address": "İstanbul, Türkiye",
    }
    basket_items = [
        {
            "id": f"CMP-{campaign.id}",
            "name": campaign.title[:100],
            "category1": cat_name,
            "itemType": "VIRTUAL",
            "price": price_str,
        }
    ]
    payload = {
        "locale": "tr",
        "conversationId": f"DON-{donation.id}",
        "price": price_str,
        "paidPrice": price_str,
        "currency": "TRY",
        "basketId": f"BASKET-{donation.id}",
        "paymentGroup": "PRODUCT",
        "callbackUrl": callback_url,
        "enabledInstallments": ["1"],
        "buyer": buyer,
        "shippingAddress": address,
        "billingAddress": address,
        "basketItems": basket_items,
    }

    try:
        raw = iyzipay.CheckoutFormInitialize().create(payload, _options()).read().decode("utf-8")
        res = json.loads(raw)
    except Exception as exc:
        return None, None, f"iyzico bağlantı hatası: {exc}"

    if res.get("status") != "success":
        return None, None, res.get("errorMessage") or "iyzico ödeme formu başlatılamadı."

    return res.get("checkoutFormContent"), res.get("token"), None


def retrieve_checkout_result(token: str) -> dict:
    """iyzico callback token'ını doğrulayıp ödeme sonucunu sorgular."""
    try:
        raw = iyzipay.CheckoutForm().retrieve({"locale": "tr", "token": token}, _options()).read().decode("utf-8")
        return json.loads(raw)
    except Exception as exc:
        return {"status": "failure", "errorMessage": str(exc)}


def refund_payment(donation, ip_address: str = "127.0.0.1"):
    """iyzico üzerinden gerçek iade (Refund / Cancel) yapar. (ok: bool, error: str | None) döndürür."""
    if not is_iyzico_configured():
        return True, None
    if not donation.payment_transaction_id and not donation.provider_payment_id:
        # iyzico öncesi yerel/örnek bağışlar doğrudan veritabanından iade edilir
        return True, None

    try:
        if donation.payment_transaction_id:
            payload = {
                "locale": "tr",
                "conversationId": f"REF-{donation.id}",
                "paymentTransactionId": donation.payment_transaction_id,
                "price": _charge_price_str(donation.amount),
                "currency": "TRY",
                "ip": ip_address or "127.0.0.1",
            }
            raw = iyzipay.Refund().create(payload, _options()).read().decode("utf-8")
        else:
            payload = {
                "locale": "tr",
                "conversationId": f"CNL-{donation.id}",
                "paymentId": donation.provider_payment_id,
                "ip": ip_address or "127.0.0.1",
            }
            raw = iyzipay.Cancel().create(payload, _options()).read().decode("utf-8")
        res = json.loads(raw)
    except Exception as exc:
        return False, f"iyzico iade bağlantı hatası: {exc}"

    if res.get("status") != "success":
        return False, res.get("errorMessage") or "iyzico iade işlemi onaylanmadı."
    return True, None
