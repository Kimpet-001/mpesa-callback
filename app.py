from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route("/", methods=["GET"])
def home():
    return "M-PESA Callback Server Running!"

@app.route("/callback", methods=["POST"])
def callback():
    data = request.get_json(silent=True)

    if data is None:
        return jsonify({"ResultCode": 1}), 400

    print("M-PESA CALLBACK RECEIVED:")
    print(data)

    return jsonify({
        "ResultCode": 0,
        "ResultDesc": "Accepted"
    }), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
