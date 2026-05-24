import stripe
import os
from flask import Flask, render_template, request, redirect, url_for, jsonify
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
stripe.api_key = os.getenv("STRIPE_SECRET_KEY")

# Mahsulotlar ro'yxati
PRODUCTS = [
    {"id": 1, "name": "Python kursi",    "price": 4900, "currency": "usd"},
    {"id": 2, "name": "RAG masterclass", "price": 9900, "currency": "usd"},
    {"id": 3, "name": "AI loyiha",       "price": 19900, "currency": "usd"},
]

# ---- Bosh sahifa ----
@app.route("/")
def index():
    return render_template(
        "index.html",
        products=PRODUCTS,
        pub_key=os.getenv("STRIPE_PUBLISHABLE_KEY")
    )

# ---- Checkout session yaratish ----
@app.route("/create-checkout-session", methods=["POST"])
def create_checkout_session():
    product_id = int(request.form.get("product_id"))
    
    # Mahsulotni top
    product = next(p for p in PRODUCTS if p["id"] == product_id)
    
    # Stripe checkout session
    session = stripe.checkout.Session.create(
        payment_method_types=["card"],
        line_items=[{
            "price_data": {
                "currency": product["currency"],
                "product_data": {
                    "name": product["name"],
                },
                "unit_amount": product["price"],  # sentda
            },
            "quantity": 1,
        }],
        mode="payment",
        success_url=url_for("success", _external=True) + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=url_for("index", _external=True),
    )
    
    return redirect(session.url)

# ---- Muvaffaqiyatli to'lov ----
@app.route("/success")
def success():
    session_id = request.args.get("session_id")
    
    # To'lov ma'lumotini olish
    session = stripe.checkout.Session.retrieve(session_id)
    
    return render_template("success.html", session=session)

# ---- Webhook (Stripe bizga xabar yuboradi) ----
@app.route("/webhook", methods=["POST"])
def webhook():
    payload = request.get_data()
    sig_header = request.headers.get("Stripe-Signature")
    webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET")
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, webhook_secret
        )
    except ValueError:
        return jsonify({"error": "Invalid payload"}), 400
    except stripe.error.SignatureVerificationError:
        return jsonify({"error": "Invalid signature"}), 400
    
    # To'lov muvaffaqiyatli bo'lganda
    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        customer_email = session.get("customer_details", {}).get("email")
        amount = session.get("amount_total", 0) / 100
        print(f"✅ To'lov qabul qilindi: {customer_email} → ${amount}")
    
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    app.run(debug=True, port=5000)