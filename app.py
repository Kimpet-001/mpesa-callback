import os
import base64
import requests
from datetime import datetime
from flask import Flask, request, jsonify

app = Flask(__name__)

CONSUMER_KEY = os.getenv("CONSUMER_KEY")
CONSUMER_SECRET = os.getenv("CONSUMER_SECRET")
SHORTCODE = os.getenv("SHORTCODE")
PASSKEY = os.getenv("PASSKEY")

CALLBACK_URL = os.getenv(
    "CALLBACK_URL",
    "https://mpesa-callback-1-hkvz.onrender.com/callback"
)

TRANSACTION_TYPE = os.getenv(
    "TRANSACTION_TYPE",
    "CustomerBuyGoodsOnline"
)

BASE_URL = "https://api.safaricom.co.ke"


@app.route("/", methods=["GET"])
def home():
    return "M-PESA STK Push Server Running!"


def get_access_token():
    url = BASE_URL + "/oauth/v1/generate?grant_type=client_credentials"

    response = requests.get(
        url,
        auth=(CONSUMER_KEY, CONSUMER_SECRET),
        timeout=30
    )

    response.raise_for_status()
    return response.json()["access_token"]


@app.route("/stkpush", methods=["POST"])
def stk_push():

    if not all([
        CONSUMER_KEY,
        CONSUMER_SECRET,
        SHORTCODE,
        PASSKEY
    ]):
        return jsonify({"error": "Missing Daraja credentials"}), 500

    data = request.get_json(silent=True) or {}

    phone = str(data.get("phone", "")).strip()
    amount = data.get("amount")

    if phone.startswith("+"):
        phone = phone[1:]

    if phone.startswith("0"):
        phone = "254" + phone[1:]

    if not phone.startswith("254") or len(phone) != 12:
        return jsonify({"error": "Invalid Kenyan phone number"}), 400

    try:
        amount = int(amount)
        if amount < 1:
            raise ValueError()
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid amount"}), 400

    try:
        token = get_access_token()

        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")

        password = base64.b64encode(
            (SHORTCODE + PASSKEY + timestamp).encode()
        ).decode()

        url = BASE_URL + "/mpesa/stkpush/v1/processrequest"

        headers = {
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json"
        }

        payload = {
            "BusinessShortCode": SHORTCODE,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": TRANSACTION_TYPE,
            "Amount": amount,
            "PartyA": phone,
            "PartyB": SHORTCODE,
            "PhoneNumber": phone,
            "CallBackURL": CALLBACK_URL,
            "AccountReference": "ComradeThrift",
            "TransactionDesc": "Payment"
        }

        response = requests.post(
            url,
            json=payload,
            headers=headers,
            timeout=30
        )

        return jsonify(response.json()), response.status_code

    except requests.RequestException as e:
        return jsonify({
            "error": "Daraja request failed",
            "details": str(e)
        }), 502

    except Exception:
        app.logger.exception("STK Push error")
        return jsonify({"error": "Unable to initiate payment"}), 500


@app.route("/callback", methods=["POST"])
def callback():

    data = request.get_json(silent=True)

    if data is None:
        return jsonify({"ResultCode": 1}), 400

    app.logger.info("M-PESA CALLBACK RECEIVED")

    callback_data = (
        data.get("Body", {})
        .get("stkCallback", {})
    )

    if callback_data:
        app.logger.info(
            "CheckoutRequestID: %s",
            callback_data.get("CheckoutRequestID")
        )
        app.logger.info(
            "ResultCode: %s",
            callback_data.get("ResultCode")
        )

    return jsonify({
        "ResultCode": 0,
        "ResultDesc": "Accepted"
    }), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

