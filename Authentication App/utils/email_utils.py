import smtplib
import os
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()

SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))


def send_otp_email(recipient, otp, purpose="verification"):
    """
    Send OTP via email.
    :param recipient: Email address of recipient
    :param otp: OTP code
    :param purpose: 'verification' (registration) or 'login'
    """
    subject_map = {
        "verification": "Email Verification OTP",
        "login": "Login OTP Verification"
    }
    subject = subject_map.get(purpose, "Your OTP Code")

    msg = MIMEText(
        f"Hello,\n\nYour OTP for {purpose} is: {otp}\n\n"
        f"This code is valid for 5 minutes.\n\n"
        f"If you did not request this, please ignore this email."
    )
    msg['Subject'] = subject
    msg['From'] = SMTP_USER
    msg['To'] = recipient

    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(SMTP_USER, recipient, msg.as_string())
        print(f"[EMAIL] OTP sent to {recipient} for {purpose}")
        return True
    except Exception as e:
        print(f"[EMAIL ERROR] Failed to send OTP to {recipient}: {e}")
        return False