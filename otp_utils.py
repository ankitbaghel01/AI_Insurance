# otp_utils.py
import random
import redis
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from dotenv import load_dotenv

load_dotenv()

# Redis for temporary storage (install redis-server or use Redis Cloud)
r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

# SMTP Config
SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER)

def send_otp(email: str, name: str) -> str:
    otp = random.randint(100000, 999999)
    r.setex(f"otp:{email}", 300, str(otp))
    r.setex(f"name:{email}", 300, name)    # Redis part
    print(f"email : {email}")
    subject = "Your OTP for Insurance Support Chat"
    body = f"""
    <html>
    <body>
        <p>Hi <strong>{name}</strong>,</p>
        <p>Your verification OTP is:</p>
        <h2 style="color: #2e6c80;">{otp}</h2>
        <p>This OTP is valid for <strong>5 minutes</strong>.</p>
        <p>Thank you,<br>Insurance Support Team</p>
    </body>
    </html>
    """

    msg = MIMEMultipart()
    msg['From'] = SMTP_FROM
    msg['To'] = email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'html'))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()                  # TLS encryption
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_FROM, email, msg.as_string())
        return "OTP sent successfully"
    except smtplib.SMTPAuthenticationError:
        raise Exception("SMTP Authentication failed. Check username and app password.")
    except Exception as e:
        print(f"SMTP Error: {e}")
        raise Exception("Failed to send email. Check SMTP settings.")
    
    
    

def verify_otp(email: str, otp: str) -> dict:
    stored_otp = r.get(f"otp:{email}")
    if stored_otp and stored_otp == otp.strip():
        name = r.get(f"name:{email}") or "Customer"
        r.delete(f"otp:{email}")
        return {"verified": True, "name": name, "email": email}
    return {"verified": False, "error": "Invalid or expired OTP"}