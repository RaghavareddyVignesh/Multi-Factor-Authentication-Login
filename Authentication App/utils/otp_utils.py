import random
import time
import hashlib
from flask import session

OTP_EXPIRY_SECONDS = 300  # 5 minutes

def generate_otp(channel="generic"):
    """
    Generate a 6-digit OTP for a specific channel (email, phone, etc.),
    store its hash and timestamp in session, and return the raw OTP.
    
    :param channel: 'email', 'phone', or 'generic'
    :return: raw OTP string (to send to user)
    """
    otp = str(random.randint(100000, 999999))
    otp_key = f"otp_{channel}"
    otp_time_key = f"{otp_key}_time"

    session[otp_key] = hashlib.sha256(otp.encode()).hexdigest()
    session[otp_time_key] = time.time()

    return otp


def verify_otp(user_input, channel="generic", expected_otp=None):
    """
    Verify OTP for a specific channel.
    
    - If expected_otp is provided, do a direct string comparison (no hashing).
    - Otherwise, check against the hashed value stored in session.
    
    :param user_input: OTP entered by user
    :param channel: 'email', 'phone', or 'generic'
    :param expected_otp: plain OTP for direct comparison (optional)
    :return: True if OTP matches and is valid, False otherwise
    """
    if expected_otp is not None:
        return str(user_input).strip() == str(expected_otp).strip()

    otp_key = f"otp_{channel}"
    otp_time_key = f"{otp_key}_time"

    if otp_key not in session or otp_time_key not in session:
        return False

    if time.time() - session[otp_time_key] > OTP_EXPIRY_SECONDS:
        return False

    return hashlib.sha256(user_input.encode()).hexdigest() == session[otp_key]


def clear_otp(channel="generic"):
    """
    Remove OTP and timestamp from session for a given channel.
    Useful after successful verification to prevent reuse.
    """
    otp_key = f"otp_{channel}"
    otp_time_key = f"{otp_key}_time"
    session.pop(otp_key, None)
    session.pop(otp_time_key, None)