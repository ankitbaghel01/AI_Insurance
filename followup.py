# followup.py - Run every 15 mins via cron
import time
from chatbot import app as langgraph_app
from otp_utils import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Check inactive sessions
configs = langgraph_app.checkpointer.list({})
for config in configs:
    state = langgraph_app.get_state(config).values
    if "last_active" in state and "user_email" in state:
        if time.time() - state["last_active"] > 600:  # 10 mins
            msg = MIMEMultipart()
            msg['From'] = SMTP_FROM
            msg['To'] = state["user_email"]
            msg['Subject'] = "We’re here to complete your inquiry"
            body = f"Hi {state['user_name']},\n\nYou recently asked about insurance/servicing. We're here to help! Revisit the chat to continue."
            msg.attach(MIMEText(body, 'plain'))

            server = smtplib.SMTP(SMTP_HOST, SMTP_PORT)
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_FROM, state["user_email"], msg.as_string())
            server.quit()