import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-demo-secret-before-deployment")
database_url = os.environ.get("DATABASE_URL", "sqlite:///shop.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Integer, nullable=False)  # price in INR
    emoji = db.Column(db.String(10), default="🛍️")

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), nullable=False)
    address = db.Column(db.Text, nullable=False)
    items = db.Column(db.Text, nullable=False)
    total = db.Column(db.Integer, nullable=False)

def seed_products():
    if Product.query.count() == 0:
        samples = [
            Product(name="Classic T-Shirt", description="Comfortable everyday cotton T-shirt.", price=499, emoji="👕"),
            Product(name="Running Shoes", description="Lightweight shoes for daily walks and runs.", price=1999, emoji="👟"),
            Product(name="Travel Backpack", description="A practical backpack for work and travel.", price=1299, emoji="🎒"),
            Product(name="Wireless Headphones", description="Wireless headphones for music and calls.", price=2499, emoji="🎧"),
            Product(name="Coffee Mug", description="A sturdy mug for your everyday coffee.", price=299, emoji="☕"),
            Product(name="Smart Watch", description="A simple smartwatch-inspired demo product.", price=1799, emoji="⌚"),
        ]
        db.session.add_all(samples)
        db.session.commit()

with app.app_context():
    db.create_all()
    seed_products()

@app.template_filter("inr")
def inr(value):
    return f"₹{value:,.0f}"

def get_cart():
    return session.get("cart", {})

@app.route("/")
def index():
    return render_template("index.html", products=Product.query.order_by(Product.id).all())

@app.route("/product/<int:product_id>")
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template("product.html", product=product)

@app.post("/cart/add/<int:product_id>")
def add_to_cart(product_id):
    Product.query.get_or_404(product_id)
    cart = get_cart()
    key = str(product_id)
    cart[key] = int(cart.get(key, 0)) + 1
    session["cart"] = cart
    flash("Product added to your cart.")
    return redirect(request.referrer or url_for("index"))

@app.route("/cart")
def cart():
    cart_data = []
    total = 0
    for product_id, quantity in get_cart().items():
        product = db.session.get(Product, int(product_id))
        if product:
            subtotal = product.price * int(quantity)
            cart_data.append({"product": product, "quantity": int(quantity), "subtotal": subtotal})
            total += subtotal
    return render_template("cart.html", cart_items=cart_data, total=total)

@app.post("/cart/update")
def update_cart():
    cart = get_cart()
    for product_id in list(cart.keys()):
        try:
            quantity = int(request.form.get(product_id, 0))
        except ValueError:
            quantity = 0
        if quantity <= 0:
            cart.pop(product_id, None)
        else:
            cart[product_id] = min(quantity, 20)
    session["cart"] = cart
    return redirect(url_for("cart"))

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    if not get_cart():
        flash("Your cart is empty.")
        return redirect(url_for("index"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        if not name or not email or not address:
            flash("Please complete all checkout fields.")
            return redirect(url_for("checkout"))
        lines, total = [], 0
        for product_id, quantity in get_cart().items():
            product = db.session.get(Product, int(product_id))
            if product:
                subtotal = product.price * int(quantity)
                total += subtotal
                lines.append(f"{product.name} x {quantity}")
        order = Order(customer_name=name, email=email, address=address,
                      items="; ".join(lines), total=total)
        db.session.add(order)
        db.session.commit()
        session["cart"] = {}
        return render_template("success.html", order=order)
    return render_template("checkout.html")

@app.route("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
