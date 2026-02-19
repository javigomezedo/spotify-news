from __future__ import annotations

import smtplib
from email.message import EmailMessage
from typing import Optional

from ..config import get_settings
from ..schemas import EmailDigest


def _render_html(digest: EmailDigest) -> str:
    style = (
        "body{font-family:Arial,Helvetica,sans-serif;background:#f6f8fb;color:#1f2937;padding:16px;}"
        ".card{background:#fff;border-radius:10px;box-shadow:0 1px 4px rgba(0,0,0,.08);margin:12px 0;padding:16px;}"
        ".title{font-size:18px;margin:0 0 8px 0;color:#111827;}"
        ".artist{font-weight:600;margin-top:12px;}"
        ".pill{display:inline-block;background:#e5f0ff;color:#1e40af;border-radius:999px;padding:2px 8px;font-size:12px;margin-right:6px;}"
        ".section{margin-top:8px;}"
        "a{color:#2563eb;text-decoration:none;} a:hover{text-decoration:underline;}"
        "ul{margin:6px 0 0 18px;} li{margin:2px 0;}"
    )
    parts = [f"<html><head><meta charset='utf-8'><style>{style}</style></head><body>"]
    parts.append(
        f"<h2 class='title'>Spotify Digest – New releases on {digest.date_str}</h2>"
    )
    for group in digest.groups:
        parts.append("<div class='card'>")
        parts.append(f"<div class='artist'>🎤 {group.artist_name}</div>")
        if group.albums:
            parts.append("<div class='section'><span class='pill'>Albums</span><ul>")
            for a in group.albums:
                link = f"<a href='{a.spotify_url}'>link</a>" if a.spotify_url else ""
                meta = ""
                if a.release_date_text:
                    meta = f" – {a.release_date_text}"
                parts.append(f"<li><strong>{a.name}</strong>{meta} {link}</li>")
            parts.append("</ul></div>")
        if group.tracks:
            parts.append("<div class='section'><span class='pill'>Tracks</span><ul>")
            for t in group.tracks:
                link = f"<a href='{t.spotify_url}'>link</a>" if t.spotify_url else ""
                parts.append(f"<li>{t.name} {link}</li>")
            parts.append("</ul></div>")
        parts.append("</div>")
    parts.append("</body></html>")
    return "".join(parts)


def send_email_if_any(digest: Optional[EmailDigest]) -> bool:
    """Send digest email via Gmail; returns True if sent, False otherwise."""
    if not digest or not digest.groups:
        return False

    settings = get_settings()
    subject = f"Spotify Digest – New releases ({digest.date_str})"
    html_body = _render_html(digest)

    if settings.DRY_RUN:
        print("[DRY_RUN] Would send email to", settings.GMAIL_ADDRESS)
        print("Subject:", subject)
        print("HTML length:", len(html_body))
        return False

    msg = EmailMessage()
    msg["From"] = settings.GMAIL_ADDRESS
    msg["To"] = settings.GMAIL_ADDRESS
    msg["Subject"] = subject
    msg.set_content("This email requires an HTML-capable client.")
    msg.add_alternative(html_body, subtype="html")

    with smtplib.SMTP("smtp.gmail.com", 587) as smtp:
        smtp.starttls()
        smtp.login(settings.GMAIL_ADDRESS, settings.GMAIL_APP_PASSWORD)
        smtp.send_message(msg)
    return True
