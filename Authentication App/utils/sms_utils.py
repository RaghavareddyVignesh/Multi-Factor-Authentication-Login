import os
from twilio.rest import Client
from dotenv import load_dotenv

# Load .env file
load_dotenv()

def send_otp_sms(phone_number, otp, purpose="verification"):
    """
    Send OTP via SMS using Twilio.

    :param phone_number: Recipient phone number in E.164 format (+1234567890)
    :param otp: OTP code
    :param purpose: 'verification' (registration) or 'login'
    :return: True if sent successfully, False otherwise
    """
    account_sid = os.getenv("TWILIO_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    from_number = os.getenv("TWILIO_PHONE")

    # Validate required environment variables
    missing_vars = []
    if not account_sid:
        missing_vars.append("TWILIO_SID")
    if not auth_token:
        missing_vars.append("TWILIO_AUTH_TOKEN")
    if not from_number:
        missing_vars.append("TWILIO_PHONE")

    if missing_vars:
        print(f"[SMS ERROR] Missing Twilio configuration: {', '.join(missing_vars)}")
        return False

    try:
        client = Client(account_sid, auth_token)
        message_body = (
            f"Your OTP for {purpose} is: {otp}. "
            f"This code will expire in 5 minutes."
        )
        message = client.messages.create(
            body=message_body,
            from_=from_number,
            to=phone_number
        )

        if message.sid:
            print(f"[SMS SUCCESS] OTP sent to {phone_number} for {purpose}")
            return True
        else:
            print(f"[SMS ERROR] Message SID not returned for {phone_number}")
            return False

    except Exception as e:
        print(f"[SMS ERROR] Failed to send OTP to {phone_number}: {e}")
        return False