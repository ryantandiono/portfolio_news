import os
import sys
import smtplib
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def main():
    # 1. Get current date for subject
    today = datetime.now().strftime('%d %b %Y')
    subject = f"Daily Portfolio Briefing | {today}"
    target_email = 'ryantandionoo@gmail.com'

    # 2. Read newsletter content
    newsletter_path = '.agent_memory/session_logs/final_newsletter.txt'
    try:
        with open(newsletter_path, 'r', encoding='utf-8') as f:
            body = f.read().strip()
    except FileNotFoundError:
        print(f"Error: '{newsletter_path}' not found.")
        sys.exit(1)
    except Exception as e:
        print(f"Error reading '{newsletter_path}': {e}")
        sys.exit(1)

    # 3. Load credentials
    gmail_address = 'ryantandionoo@gmail.com'
    gmail_app_password = os.getenv('GMAIL_APP_PASSWORD')
    if not gmail_app_password:
        print("Error: GMAIL_APP_PASSWORD environment variable is not set.")
        sys.exit(1)

    # 4. Construct email message
    msg = MIMEMultipart()
    msg['From'] = gmail_address
    msg['To'] = target_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))

    # 5. Send email via SMTP_SSL
    try:
        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.login(gmail_address, gmail_app_password)
        server.send_message(msg)
        server.quit()
        print('Email dispatched successfully')
    except Exception as e:
        print(f"Email sending failed: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()