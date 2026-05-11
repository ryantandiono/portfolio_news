import os
import sys
import smtplib
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def main():
    # Load environment variables
    gmail_address = "ryantandionoo@gmail.com"
    gmail_app_password = os.getenv("GMAIL_APP_PASSWORD")
    if not gmail_app_password:
        print("Error: GMAIL_APP_PASSWORD not found in environment.")
        sys.exit(1)

    # Read the newsletter content
    newsletter_path = ".agent_memory/session_logs/final_newsletter.txt"
    try:
        with open(newsletter_path, "r", encoding="utf-8") as f:
            body = f.read().strip()
    except FileNotFoundError:
        print(f"Error: {newsletter_path} not found.")
        sys.exit(1)
    except Exception as e:
        print(f"Error reading {newsletter_path}: {e}")
        sys.exit(1)

    # Build email
    subject = f"Daily Portfolio Briefing | {datetime.now().strftime('%d %b %Y')}"
    msg = MIMEMultipart()
    msg["From"] = gmail_address
    msg["To"] = gmail_address
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    # Send email
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(gmail_address, gmail_app_password)
            server.send_message(msg)
        print("Email dispatched successfully")
    except Exception as e:
        print(f"Failed to send email: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()