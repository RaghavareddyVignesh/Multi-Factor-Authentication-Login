from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_session import Session
import os
from dotenv import load_dotenv

# Local utils
from utils.db_utils import init_db, get_user_by_email_or_phone, insert_user, verify_password
from utils.otp_utils import generate_otp, verify_otp
from utils.email_utils import send_otp_email
from utils.sms_utils import send_otp_sms

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "supersecretkey")

# Session config
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

# Initialize SQLite DB
init_db()

def format_phone(phone):
    phone = phone.strip().replace(" ", "")
    if not phone.startswith("+"):
        phone = "+91" + phone
    return phone

@app.route("/")
def index():
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.is_json:
            data = request.get_json()
            identifier = data.get("email") or data.get("identifier")
            password = data.get("password")
        else:
            identifier = request.form.get("identifier") or request.form.get("email")
            password = request.form.get("password")

        user = get_user_by_email_or_phone(identifier)
        if not user:
            msg = "Invalid credentials, please register to continue."
            if request.is_json:
                return jsonify({"success": False, "message": msg}), 400
            flash(msg, "error")
            return redirect(url_for("register"))

        if not verify_password(user["password"], password):
            msg = "Invalid credentials"
            if request.is_json:
                return jsonify({"success": False, "message": msg}), 400
            flash(msg, "error")
            return redirect(url_for("login"))

        session["pending_user"] = identifier
        if request.is_json:
            return jsonify({"success": True})
        return redirect(url_for("mfa_choice"))

    return render_template("login.html")

@app.route("/mfa-choice", methods=["GET", "POST"])
def mfa_choice():
    if "pending_user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        method = request.form["method"]
        session["mfa_method"] = method
        user = get_user_by_email_or_phone(session["pending_user"])
        otp = generate_otp()

        if method == "email":
            send_otp_email(user["email"], otp)
        else:
            send_otp_sms(format_phone(user["phone"]), otp)

        flash(f"OTP sent to your {method}", "info")
        return redirect(url_for("mfa_verify"))

    return render_template("mfa_choice.html")

from datetime import datetime

@app.route("/otp-choice", methods=["GET", "POST"])
def otp_choice():
    if "pending_user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        if "method" in request.form:
            # User just chose the OTP method
            method = request.form["method"]
            session["mfa_method"] = method
            user = get_user_by_email_or_phone(session["pending_user"])
            otp = generate_otp()
            session["current_otp"] = otp  # Store OTP in session to verify later

            if method == "email":
                send_otp_email(user["email"], otp)
            else:
                send_otp_sms(format_phone(user["phone"]), otp)

            flash(f"OTP sent to your {method}", "info")
            return render_template("otp_choice.html", show_otp_form=True)

        elif "otp" in request.form:
            # User submitted OTP to verify
            otp_input = request.form.get("otp")
            if not otp_input:
                flash("OTP is required", "error")
                return render_template("otp_choice.html", show_otp_form=True)

            # Compare with stored OTP
            if otp_input == session.get("current_otp"):
                session["logged_in"] = True
                
                # === Added code starts ===
                session["user_email"] = session.get("pending_user")
                session["login_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                session["login_count"] = session.get("login_count", 0) + 1
                session["account_status"] = "Active"
                # === Added code ends ===

                flash("Login successful!", "success")
                session.pop("pending_user", None)
                session.pop("mfa_method", None)
                session.pop("current_otp", None)
                return redirect(url_for("dashboard"))
            else:
                flash("Invalid OTP", "error")
                return render_template("otp_choice.html", show_otp_form=True)

    # GET request: show method choice form
    return render_template("otp_choice.html", show_otp_form=False)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form["email"]
        phone = format_phone(request.form["phone"])
        password = request.form["password"]

        otp_email = generate_otp()
        otp_phone = generate_otp()

        send_otp_email(email, otp_email)
        send_otp_sms(phone, otp_phone)

        session["reg_data"] = {
            "email": email,
            "phone": phone,
            "password": password,
            "otp_email": otp_email,
            "otp_phone": otp_phone
        }
        flash("OTP sent to your email and phone for verification.", "info")
        return redirect(url_for("verify_registration_otp"))

    return render_template("register.html")

@app.route("/verify-registration-otp", methods=["GET", "POST"])
def verify_registration_otp():
    if "reg_data" not in session:
        return redirect(url_for("register"))

    if request.method == "POST":
        otp_email_input = request.form["otp_email"]
        otp_phone_input = request.form["otp_phone"]

        reg = session["reg_data"]
        if verify_otp(otp_email_input, expected_otp=reg["otp_email"]) and verify_otp(otp_phone_input, expected_otp=reg["otp_phone"]):
            # Check if user already exists by email or phone
            existing_user = get_user_by_email_or_phone(reg["email"]) or get_user_by_email_or_phone(reg["phone"])
            if existing_user:
                flash("User with this email or phone already exists. Please login.", "error")
                session.pop("reg_data", None)
                return redirect(url_for("login"))

            insert_user(reg["email"], reg["phone"], reg["password"])
            session.pop("reg_data", None)
            flash("Registration successful! Please login.", "success")
            return redirect(url_for("login"))
        else:
            flash("Invalid OTP(s). Please try again.", "error")

    return render_template("verify_registration_otp.html")

# NEW — Resend OTP for registration
@app.route("/resend-registration-otp")
def resend_registration_otp():
    if "reg_data" not in session:
        flash("Please start registration again.", "error")
        return redirect(url_for("register"))

    reg = session["reg_data"]
    reg["otp_email"] = generate_otp()
    reg["otp_phone"] = generate_otp()

    send_otp_email(reg["email"], reg["otp_email"])
    send_otp_sms(reg["phone"], reg["otp_phone"])

    flash("New OTP sent to your email and phone.", "info")
    return redirect(url_for("verify_registration_otp"))

@app.route("/dashboard")
def dashboard():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    return render_template("dashboard.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully", "info")
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)