import email
from email.header import decode_header
import imaplib
import os
import re
import requests

IMAP_HOST = os.getenv("IMAP_HOST", "imap.example.com")
IMAP_USER = os.getenv("IMAP_USER", "bot@example.com")
IMAP_PASS = os.getenv("IMAP_PASS", "geheim")
IMAP_MAILBOX = os.getenv("IMAP_MAILBOX", "INBOX")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "https://webhook.example.com/bestellbar")

PRICE_RE = re.compile(r"(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?\s*€|€\s*\d+(?:[.,]\d{2})?)")
URL_RE = re.compile(r"https?://[^\s<>\"')]+")


def decode_mime(value: str | None) -> str:
    if not value:
        return ""
    parts = decode_header(value)
    out = []
    for chunk, encoding in parts:
        if isinstance(chunk, bytes):
            out.append(chunk.decode(encoding or "utf-8", errors="replace"))
        else:
            out.append(chunk)
    return "".join(out)


def extract_body(msg: email.message.Message) -> str:
    if msg.is_multipart():
        text_parts = []
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = str(part.get("Content-Disposition") or "")
            if "attachment" in disp.lower():
                continue
            if ctype in ("text/plain", "text/html"):
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    text = payload.decode(charset, errors="replace")
                    if ctype == "text/html":
                        text = re.sub(r"<[^>]+>", " ", text)
                    text_parts.append(text)
        return "\n".join(text_parts)
    payload = msg.get_payload(decode=True) or b""
    return payload.decode(msg.get_content_charset() or "utf-8", errors="replace")


def pick_product_link(urls: list[str]) -> str | None:
    ignored = ("unsubscribe", "abmelden", "impressum", "datenschutz", "privacy", "bestell.bar")
    for url in urls:
        clean = url.rstrip(".,;")
        if not any(bad in clean.lower() for bad in ignored):
            return clean
    return urls[0].rstrip(".,;") if urls else None


def main() -> None:
    with imaplib.IMAP4_SSL(IMAP_HOST) as imap:
        imap.login(IMAP_USER, IMAP_PASS)
        imap.select(IMAP_MAILBOX)

        status, data = imap.search(None, '(UNSEEN FROM "bestell.bar")')
        if status != "OK" or not data[0]:
            return

        for msg_id in data[0].split():
            status, msg_data = imap.fetch(msg_id, "(RFC822)")
            if status != "OK":
                continue

            raw_email = msg_data[0][1]
            msg = email.message_from_bytes(raw_email)

            subject = decode_mime(msg.get("Subject"))
            body = extract_body(msg)
            combined = f"{subject}\n{body}"

            price_match = PRICE_RE.search(combined)
            urls = URL_RE.findall(combined)
            link = pick_product_link(urls)

            payload = {
                "source": "bestell.bar",
                "subject": subject,
                "price": price_match.group(1).strip() if price_match else None,
                "url": link,
            }

            resp = requests.post(WEBHOOK_URL, json=payload, timeout=10)
            resp.raise_for_status()

            imap.store(msg_id, "+FLAGS", "\\Seen")


if __name__ == "__main__":
    main()