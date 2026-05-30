"""Gmail SMTP helpers for HTML email delivery."""

from __future__ import annotations

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def _gmail_config(
    address: str | None = None,
    app_password: str | None = None,
    recipient: str | None = None,
) -> tuple[str, str, str] | None:
    sender = address or os.getenv("GMAIL_ADDRESS", "")
    password = app_password or os.getenv("GMAIL_APP_PASSWORD", "")
    if not sender or not password:
        return None
    to_addr = recipient or os.getenv("GMAIL_RECIPIENT") or sender
    return sender, password, to_addr


def send_html_email(
    subject: str,
    html_body: str,
    *,
    address: str | None = None,
    app_password: str | None = None,
    recipient: str | None = None,
) -> str:
    """Send an HTML email via Gmail SMTP. Returns the recipient address."""
    config = _gmail_config(address, app_password, recipient)
    if config is None:
        raise RuntimeError("GMAIL_ADDRESS and GMAIL_APP_PASSWORD must be set")

    sender, password, to_addr = config
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_addr
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.sendmail(sender, [to_addr], msg.as_string())

    return to_addr
