import os
import sqlite3
import uuid
from datetime import date
from functools import wraps
from urllib.parse import urlparse
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
)
from werkzeug.security import generate_password_hash, check_password_hash
import database

app = Flask(__name__)

# Secret key signs session cookies; replace via environment variable in production
app.secret_key = os.environ.get("RAWHAA_SECRET_KEY", "rawhaa-dev-secret-change-later")

# Constants matching CHECK constraints in DB/schema.sql
SERVICE_CATEGORIES = ("design", "marketing", "content", "feasibility")
ORDER_STATUSES = ("pending", "in_progress", "delivered", "completed", "cancelled")
PAYMENT_METHODS = ("mada", "credit_card", "apple_pay", "bank_transfer")
PAYMENT_STATUSES = ("pending", "paid", "failed", "refunded")
TICKET_CATEGORIES = ("technical", "service")
TICKET_STATUSES = ("open", "in_progress", "resolved", "closed")


# ==================== LANGUAGE (AR / EN) SUPPORT ====================

SUPPORTED_LANGS = ("ar", "en")

TRANSLATIONS = {
    "ar": {
        "brand_name": "روحاء",
        "nav_home": "الرئيسية",
        "nav_services": "الخدمات",
        "nav_dashboard": "لوحتي",
        "nav_staff_dashboard": "لوحة الفريق",
        "nav_manage_services": "إدارة الخدمات",
        "nav_promos": "أكواد الخصم",
        "nav_payments": "المدفوعات",
        "nav_login": "دخول العميل",
        "nav_register": "حساب جديد",
        "nav_staff_login": "دخول الفريق",
        "nav_logout": "تسجيل خروج",
        "footer_tagline": "خدمات التصميم والتسويق والمحتوى ودراسات الجدوى.",
        "footer_rights": "جميع الحقوق محفوظة © روحاء",
    },
    "en": {
        "brand_name": "Rawhaa",
        "nav_home": "Home",
        "nav_services": "Services",
        "nav_dashboard": "My Dashboard",
        "nav_staff_dashboard": "Staff Board",
        "nav_manage_services": "Services Admin",
        "nav_promos": "Promo Codes",
        "nav_payments": "Payments",
        "nav_login": "Client Login",
        "nav_register": "Sign Up",
        "nav_staff_login": "Staff Login",
        "nav_logout": "Log Out",
        "footer_tagline": "Design, marketing, content, and feasibility studies.",
        "footer_rights": "© Rawhaa. All rights reserved.",
    },
}


def translate(key):
    lang = session.get("lang", "ar")
    if lang not in SUPPORTED_LANGS:
        lang = "ar"
    return TRANSLATIONS[lang].get(key, key)


@app.context_processor
def inject_i18n():
    # Makes lang, text_dir, and t() available inside every HTML template
    lang = session.get("lang", "ar")
    if lang not in SUPPORTED_LANGS:
        lang = "ar"
    return {
        "lang": lang,
        "text_dir": "rtl" if lang == "ar" else "ltr",
        "t": translate,
    }


@app.route("/lang/<lang_code>")
def set_language(lang_code):
    if lang_code in SUPPORTED_LANGS:
        session["lang"] = lang_code

    # Safely return to the current local page after switching language
    referrer = request.referrer
    if referrer:
        ref_url = urlparse(referrer)
        if ref_url.scheme in ("", "http", "https") and (
            not ref_url.netloc or ref_url.netloc == request.host
        ):
            return redirect(referrer)
    return redirect(url_for("index"))


# ==================== ACCESS CONTROL DECORATORS ====================

def client_required(view_func):
    # Allow access only when a client is logged in
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if session.get("user_type") != "client":
            flash("Please log in to your client account first.", "warning")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)
    return wrapped_view


def staff_required(allowed_roles=None):
    # Allow access only for internal staff (optionally restricted to specific roles)
    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(*args, **kwargs):
            if session.get("user_type") != "staff":
                flash("Please log in with a staff account.", "warning")
                return redirect(url_for("staff_login"))
            if allowed_roles and session.get("role") not in allowed_roles:
                flash("You do not have permission to access this page.", "danger")
                return redirect(url_for("staff_dashboard"))
            return view_func(*args, **kwargs)
        return wrapped_view
    return decorator


# ==================== PUBLIC ROUTES ====================

@app.route("/")
def index():
    services = database.get_all_services(active_only=True)
    return render_template("index.html", services=services)


@app.route("/services")
def services():
    all_services = database.get_all_services(active_only=True)
    return render_template("services.html", services=all_services)


# ==================== CLIENT AUTH ROUTES ====================

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip() or None
        business_type = request.form.get("business_type", "").strip() or None
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # Basic input validation before touching the database
        if not full_name or "@" not in email or "." not in email:
            flash("Please enter a valid full name and email address.", "danger")
            return render_template("register.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "danger")
            return render_template("register.html")

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("register.html")

        password_hash = generate_password_hash(password)
        try:
            database.add_client(full_name, email, password_hash, phone, business_type)
            flash("Account created successfully! Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("This email is already registered.", "danger")
            return render_template("register.html")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        client = database.get_client_by_email(email)
        if not client or not check_password_hash(client["password_hash"], password):
            flash("Invalid email or password.", "danger")
            return render_template("login.html")

        # Clear any old session before saving the new user identity
        session.clear()
        session["user_type"] = "client"
        session["user_id"] = client["client_id"]
        session["full_name"] = client["full_name"]
        flash(f"Welcome back, {client['full_name']}!", "success")
        return redirect(url_for("client_dashboard"))

    return render_template("login.html")


# ==================== STAFF AUTH ROUTES ====================

@app.route("/staff/login", methods=["GET", "POST"])
def staff_login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        staff = database.get_admin_by_email(email)
        if not staff or not check_password_hash(staff["password_hash"], password):
            flash("Invalid staff credentials.", "danger")
            return render_template("staff_login.html")

        if staff["is_active"] != 1:
            flash("This staff account is deactivated.", "danger")
            return render_template("staff_login.html")

        session.clear()
        session["user_type"] = "staff"
        session["user_id"] = staff["admin_id"]
        session["full_name"] = staff["full_name"]
        session["role"] = staff["role"]
        session["department"] = staff["department"]
        flash(f"Welcome, {staff['full_name']} ({staff['role']}).", "success")
        return redirect(url_for("staff_dashboard"))

    return render_template("staff_login.html")


@app.route("/logout")
def logout():
    was_staff = session.get("user_type") == "staff"
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("staff_login" if was_staff else "index"))


# ==================== DASHBOARD SHELL ROUTES ====================

@app.route("/dashboard")
@client_required
def client_dashboard():
    client_id = session["user_id"]
    orders = database.get_orders_by_client(client_id)
    tickets = database.get_tickets_by_client(client_id)
    return render_template(
        "client_dashboard.html",
        orders=orders,
        tickets=tickets,
    )


@app.route("/staff/dashboard")
@staff_required()
def staff_dashboard():
    role = session["role"]
    staff_id = session["user_id"]

    # Show data based on the logged-in staff member's role
    if role in ("admin", "manager"):
        orders = database.get_all_orders()
        tickets = database.get_all_tickets()
        clients = database.get_all_clients()
        staff_list = database.get_all_admins(active_only=True)
    elif role == "specialist":
        orders = database.get_all_orders(assigned_to=staff_id)
        tickets = []
        clients = []
        staff_list = []
    else:  # support
        orders = []
        tickets = database.get_all_tickets(assigned_to=staff_id)
        clients = []
        staff_list = []

    return render_template(
        "staff_dashboard.html",
        orders=orders,
        tickets=tickets,
        clients=clients,
        staff_list=staff_list,
        order_statuses=ORDER_STATUSES,
        ticket_statuses=TICKET_STATUSES,
    )


# ==================== CLIENT ORDER & PAYMENT ROUTES ====================

@app.route("/orders/new/<int:service_id>", methods=["GET", "POST"])
@client_required
def create_order(service_id):
    service = database.get_service_by_id(service_id)
    if not service or service["is_active"] != 1:
        flash("Selected service is not available.", "danger")
        return redirect(url_for("services"))

    if request.method == "POST":
        # Derive price and feasibility flag strictly from the database, never from the form
        is_feasibility = 1 if service["category"] == "feasibility" else 0
        total_amount = service["price"]

        order_id = database.add_order(
            client_id=session["user_id"],
            service_id=service["service_id"],
            total_amount=total_amount,
            is_feasibility_study=is_feasibility,
        )
        flash(f"Order #{order_id} created! Please complete your payment.", "success")
        return redirect(url_for("pay_order", order_id=order_id))

    return render_template("create_order.html", service=service)


@app.route("/orders/<int:order_id>")
@client_required
def order_detail(order_id):
    order = database.get_order_by_id(order_id)
    # Prevent a client from viewing another client's order
    if not order or order["client_id"] != session["user_id"]:
        flash("Order not found.", "danger")
        return redirect(url_for("client_dashboard"))

    payments = database.get_payments_by_order(order_id)
    payment = payments[0] if payments else None
    return render_template("order_detail.html", order=order, payment=payment)


@app.route("/orders/<int:order_id>/pay", methods=["GET", "POST"])
@client_required
def pay_order(order_id):
    order = database.get_order_by_id(order_id)
    if not order or order["client_id"] != session["user_id"]:
        flash("Order not found.", "danger")
        return redirect(url_for("client_dashboard"))

    if order["status"] == "cancelled":
        flash("Cancelled orders cannot be paid.", "warning")
        return redirect(url_for("order_detail", order_id=order_id))

    # Schema enforces 1 : 0..1 between orders and payments (UNIQUE order_id)
    existing_payments = database.get_payments_by_order(order_id)
    existing_payment = existing_payments[0] if existing_payments else None
    if existing_payment and existing_payment["payment_status"] == "paid":
        flash("This order has already been paid.", "info")
        return redirect(url_for("order_detail", order_id=order_id))

    if request.method == "POST":
        payment_method = request.form.get("payment_method", "").strip().lower()
        promo_code_input = request.form.get("promo_code", "").strip().upper()

        if payment_method not in PAYMENT_METHODS:
            flash("Please choose a valid payment method.", "danger")
            return render_template(
                "pay_order.html",
                order=order,
                existing_payment=existing_payment,
                payment_methods=PAYMENT_METHODS,
            )

        # Simulated transaction reference for local development
        transaction_ref = f"TXN-{uuid.uuid4().hex[:8].upper()}"

        if existing_payment:
            # Reuse the existing pending/failed row instead of violating UNIQUE(order_id)
            database.update_payment_status(
                existing_payment["payment_id"],
                "paid",
                transaction_ref=transaction_ref,
            )
            flash(f"Payment completed for Order #{order_id}.", "success")
            return redirect(url_for("order_detail", order_id=order_id))

        promo_id = None
        amount_paid = order["total_amount"]

        if promo_code_input:
            promo = database.get_promo_by_code(promo_code_input)
            if not promo or promo["is_active"] != 1:
                flash("Promo code is invalid or inactive.", "danger")
                return render_template(
                    "pay_order.html",
                    order=order,
                    existing_payment=None,
                    payment_methods=PAYMENT_METHODS,
                )

            if promo["expiry_date"] and promo["expiry_date"] < date.today().isoformat():
                flash("This promo code has expired.", "danger")
                return render_template(
                    "pay_order.html",
                    order=order,
                    existing_payment=None,
                    payment_methods=PAYMENT_METHODS,
                )

            promo_id = promo["promo_id"]
            discount_factor = 1 - (promo["discount_percent"] / 100)
            amount_paid = max(0.0, round(order["total_amount"] * discount_factor, 2))

        try:
            database.add_payment(
                order_id=order_id,
                amount_paid=amount_paid,
                payment_method=payment_method,
                payment_status="paid",
                promo_id=promo_id,
                transaction_ref=transaction_ref,
            )
            flash(f"Payment of {amount_paid:.2f} recorded successfully!", "success")
            return redirect(url_for("order_detail", order_id=order_id))
        except sqlite3.IntegrityError:
            flash("A payment record already exists for this order.", "warning")
            return redirect(url_for("order_detail", order_id=order_id))

    return render_template(
        "pay_order.html",
        order=order,
        existing_payment=existing_payment,
        payment_methods=PAYMENT_METHODS,
    )


@app.route("/orders/<int:order_id>/cancel", methods=["POST"])
@client_required
def cancel_order(order_id):
    order = database.get_order_by_id(order_id)
    if not order or order["client_id"] != session["user_id"]:
        flash("Order not found.", "danger")
        return redirect(url_for("client_dashboard"))

    if order["status"] != "pending":
        flash("Only pending orders can be cancelled.", "warning")
        return redirect(url_for("order_detail", order_id=order_id))

    database.update_order_status(order_id, "cancelled")
    flash(f"Order #{order_id} has been cancelled.", "info")
    return redirect(url_for("order_detail", order_id=order_id))


# ==================== CLIENT SUPPORT TICKETS ====================

@app.route("/tickets/new", methods=["GET", "POST"])
@client_required
def create_ticket():
    client_orders = database.get_orders_by_client(session["user_id"])

    if request.method == "POST":
        category = request.form.get("category", "").strip().lower()
        issue_subject = request.form.get("issue_subject", "").strip()
        raw_order_id = request.form.get("order_id", "").strip()

        if category not in TICKET_CATEGORIES:
            flash("Please select a valid ticket category.", "danger")
            return render_template(
                "create_ticket.html",
                orders=client_orders,
                categories=TICKET_CATEGORIES,
            )

        if not issue_subject:
            flash("Please enter a subject for your issue.", "danger")
            return render_template(
                "create_ticket.html",
                orders=client_orders,
                categories=TICKET_CATEGORIES,
            )

        order_id = None
        if raw_order_id:
            try:
                candidate_id = int(raw_order_id)
            except ValueError:
                flash("Invalid order reference.", "danger")
                return render_template(
                    "create_ticket.html",
                    orders=client_orders,
                    categories=TICKET_CATEGORIES,
                )

            owned_ids = {o["order_id"] for o in client_orders}
            if candidate_id not in owned_ids:
                flash("You can only link a ticket to your own orders.", "danger")
                return render_template(
                    "create_ticket.html",
                    orders=client_orders,
                    categories=TICKET_CATEGORIES,
                )
            order_id = candidate_id

        ticket_id = database.add_support_ticket(
            client_id=session["user_id"],
            category=category,
            issue_subject=issue_subject,
            order_id=order_id,
        )
        flash(f"Support ticket #{ticket_id} submitted.", "success")
        return redirect(url_for("client_dashboard"))

    return render_template(
        "create_ticket.html",
        orders=client_orders,
        categories=TICKET_CATEGORIES,
    )


# ==================== STAFF: ORDERS & TICKETS ACTIONS ====================

@app.route("/staff/orders/<int:order_id>/assign", methods=["POST"])
@staff_required(("admin", "manager"))
def staff_assign_order(order_id):
    raw_admin_id = request.form.get("assigned_to", "").strip()
    try:
        admin_id = int(raw_admin_id)
    except ValueError:
        flash("Please select a valid staff member.", "danger")
        return redirect(url_for("staff_dashboard"))

    active_staff_ids = {a["admin_id"] for a in database.get_all_admins(active_only=True)}
    if admin_id not in active_staff_ids:
        flash("Selected staff member is not active.", "danger")
        return redirect(url_for("staff_dashboard"))

    if database.assign_order(order_id, admin_id):
        flash(f"Order #{order_id} assigned successfully.", "success")
    else:
        flash("Order not found.", "danger")
    return redirect(url_for("staff_dashboard"))


@app.route("/staff/orders/<int:order_id>/update", methods=["POST"])
@staff_required(("admin", "manager", "specialist"))
def staff_update_order(order_id):
    order = database.get_order_by_id(order_id)
    if not order:
        flash("Order not found.", "danger")
        return redirect(url_for("staff_dashboard"))

    if session["role"] == "specialist" and order["assigned_to"] != session["user_id"]:
        flash("You can only update orders assigned to you.", "danger")
        return redirect(url_for("staff_dashboard"))

    new_status = request.form.get("status", "").strip().lower()
    delivery_link = request.form.get("delivery_link", "").strip() or None

    if new_status not in ORDER_STATUSES:
        flash("Invalid order status.", "danger")
        return redirect(url_for("staff_dashboard"))

    database.update_order_status(order_id, new_status, delivery_link=delivery_link)
    flash(f"Order #{order_id} updated to '{new_status}'.", "success")
    return redirect(url_for("staff_dashboard"))


@app.route("/staff/tickets/<int:ticket_id>/assign", methods=["POST"])
@staff_required(("admin", "manager"))
def staff_assign_ticket(ticket_id):
    raw_admin_id = request.form.get("assigned_to", "").strip()
    try:
        admin_id = int(raw_admin_id)
    except ValueError:
        flash("Please select a valid staff member.", "danger")
        return redirect(url_for("staff_dashboard"))

    active_staff_ids = {a["admin_id"] for a in database.get_all_admins(active_only=True)}
    if admin_id not in active_staff_ids:
        flash("Selected staff member is not active.", "danger")
        return redirect(url_for("staff_dashboard"))

    if database.assign_ticket(ticket_id, admin_id):
        flash(f"Ticket #{ticket_id} assigned successfully.", "success")
    else:
        flash("Ticket not found.", "danger")
    return redirect(url_for("staff_dashboard"))


@app.route("/staff/tickets/<int:ticket_id>/update", methods=["POST"])
@staff_required(("admin", "manager", "support"))
def staff_update_ticket(ticket_id):
    if session["role"] == "support":
        my_tickets = database.get_all_tickets(assigned_to=session["user_id"])
        if ticket_id not in {t["ticket_id"] for t in my_tickets}:
            flash("You can only update tickets assigned to you.", "danger")
            return redirect(url_for("staff_dashboard"))

    new_status = request.form.get("status", "").strip().lower()
    resolution_note = request.form.get("resolution_note", "").strip() or None

    if new_status not in TICKET_STATUSES:
        flash("Invalid ticket status.", "danger")
        return redirect(url_for("staff_dashboard"))

    if database.update_ticket_status(ticket_id, new_status, resolution_note=resolution_note):
        flash(f"Ticket #{ticket_id} updated to '{new_status}'.", "success")
    else:
        flash("Ticket not found.", "danger")
    return redirect(url_for("staff_dashboard"))


# ==================== STAFF: SERVICES, PROMOS & PAYMENTS ====================

@app.route("/staff/services")
@staff_required(("admin", "manager"))
def staff_services():
    all_services = database.get_all_services(active_only=False)
    return render_template(
        "staff_services.html",
        services=all_services,
        categories=SERVICE_CATEGORIES,
    )


@app.route("/staff/services/add", methods=["POST"])
@staff_required(("admin", "manager"))
def staff_add_service():
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "").strip().lower()
    description = request.form.get("description", "").strip() or None

    try:
        price = float(request.form.get("price", ""))
    except ValueError:
        flash("Price must be a valid number.", "danger")
        return redirect(url_for("staff_services"))

    if not title or category not in SERVICE_CATEGORIES or price < 0:
        flash("Please provide a valid title, category, and non-negative price.", "danger")
        return redirect(url_for("staff_services"))

    database.add_service(title, category, price, description)
    flash(f"Service '{title}' added successfully.", "success")
    return redirect(url_for("staff_services"))


@app.route("/staff/services/<int:service_id>/toggle", methods=["POST"])
@staff_required(("admin", "manager"))
def staff_toggle_service(service_id):
    service = database.get_service_by_id(service_id)
    if not service:
        flash("Service not found.", "danger")
        return redirect(url_for("staff_services"))

    if service["is_active"] == 1:
        database.deactivate_service(service_id)
        flash(f"Service '{service['title']}' deactivated.", "info")
    else:
        database.update_service(
            service_id,
            service["title"],
            service["category"],
            service["price"],
            service["description"],
            1,
        )
        flash(f"Service '{service['title']}' activated.", "success")
    return redirect(url_for("staff_services"))


@app.route("/staff/promos")
@staff_required(("admin", "manager"))
def staff_promos():
    promos = database.get_all_promo_codes(active_only=False)
    return render_template("staff_promos.html", promos=promos)


@app.route("/staff/promos/add", methods=["POST"])
@staff_required(("admin", "manager"))
def staff_add_promo():
    code = request.form.get("code", "").strip().upper()
    expiry_date = request.form.get("expiry_date", "").strip() or None

    try:
        discount_percent = float(request.form.get("discount_percent", ""))
    except ValueError:
        flash("Discount percent must be a valid number.", "danger")
        return redirect(url_for("staff_promos"))

    if not code or not (0 < discount_percent <= 100):
        flash("Enter a code and a discount between 1 and 100.", "danger")
        return redirect(url_for("staff_promos"))

    if expiry_date:
        try:
            date.fromisoformat(expiry_date)
        except ValueError:
            flash("Expiry date must use YYYY-MM-DD format.", "danger")
            return redirect(url_for("staff_promos"))

    try:
        database.add_promo_code(
            code=code,
            discount_percent=discount_percent,
            created_by=session["user_id"],
            expiry_date=expiry_date,
        )
        flash(f"Promo code '{code}' created.", "success")
    except sqlite3.IntegrityError:
        flash("This promo code already exists.", "danger")
    return redirect(url_for("staff_promos"))


@app.route("/staff/promos/<int:promo_id>/deactivate", methods=["POST"])
@staff_required(("admin", "manager"))
def staff_deactivate_promo(promo_id):
    if database.deactivate_promo_code(promo_id):
        flash("Promo code deactivated.", "info")
    else:
        flash("Promo code not found.", "danger")
    return redirect(url_for("staff_promos"))


@app.route("/staff/payments")
@staff_required(("admin", "manager"))
def staff_payments():
    payments = database.get_all_payments()
    return render_template(
        "staff_payments.html",
        payments=payments,
        payment_statuses=PAYMENT_STATUSES,
    )


@app.route("/staff/payments/<int:payment_id>/status", methods=["POST"])
@staff_required(("admin", "manager"))
def staff_update_payment_status(payment_id):
    new_status = request.form.get("payment_status", "").strip().lower()
    if new_status not in PAYMENT_STATUSES:
        flash("Invalid payment status.", "danger")
        return redirect(url_for("staff_payments"))

    if database.update_payment_status(payment_id, new_status):
        flash(f"Payment #{payment_id} updated to '{new_status}'.", "success")
    else:
        flash("Payment not found.", "danger")
    return redirect(url_for("staff_payments"))


if __name__ == "__main__":
    database.init_db()
    # Port 5001 avoids macOS AirPlay Receiver conflicts on port 5000
    app.run(debug=True, port=5001)
