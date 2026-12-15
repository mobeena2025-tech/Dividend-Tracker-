"""Daily dividend and distribution updates from NSE's corporate action feed.

  python tracker.py            show new declarations for companies you follow
  python tracker.py --all      every company
  python tracker.py --email    also email the update
"""
import argparse
import csv
import datetime as dt
import os
import re
import smtplib
import urllib.request
import xml.etree.ElementTree as ET
from email.message import EmailMessage
from pathlib import Path

HERE = Path(__file__).resolve().parent
FEED = "https://nsearchives.nseindia.com/content/RSS/Corporate_action.xml"
FIELDS = ["company", "purpose", "amount", "ex_date", "record_date"]
DATE = r"\d{1,2}-[A-Za-z]{3}-\d{4}"


def fetch(url=FEED):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def to_date(text):
    match = re.search(DATE, text or "")
    if not match:
        return ""
    return dt.datetime.strptime(match[0], "%d-%b-%Y").date().isoformat()


def amount(purpose):
    """Total rupees per share or unit; 'regular plus special' is added up."""
    found = re.findall(r"R[SE]\.?\s*(\d+(?:\.\d+)?)", purpose, re.I)
    return round(sum(map(float, found)), 4) if found else ""


def parse(xml):
    """Return the dividend and distribution entries in the feed."""
    rows = []
    for item in ET.fromstring(xml).iter("item"):
        title = item.findtext("title", "").strip()
        parts = {}
        for piece in item.findtext("description", "").split("|"):
            key, _, value = piece.partition(":")
            parts[key.strip().upper()] = value.strip()
        purpose = parts.get("PURPOSE", "")
        company = re.split(r"\s*-?\s*Ex-?\s*Date", title, flags=re.I)[0].strip(" -:|")
        trust = re.search(r"REIT|InvIT|Trust", company, re.I)
        wanted = r"DIVIDEND|DISTRIBUTION" + (r"|INTEREST|CAPITAL" if trust else "")
        if not re.search(wanted, purpose, re.I):
            continue
        rows.append({"company": company, "purpose": purpose,
                     "amount": amount(purpose), "ex_date": to_date(title),
                     "record_date": to_date(parts.get("RECORD DATE"))})
    return rows


def follows(company, names):
    return any(name in company.lower() for name in names)


def watch_names(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [n.strip().lower() for n in lines
            if n.strip() and not n.startswith("#")]


def read_history(path):
    if not Path(path).exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def key(row):
    return row["company"], row["purpose"], row["record_date"]


def save(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def line(row):
    money = f"Rs {row['amount']}" if row["amount"] != "" else row["purpose"]
    return (f"{row['company']}: {money} | ex-date {row['ex_date'] or '-'} "
            f"| record date {row['record_date'] or '-'}")


def report(new, history, today):
    upcoming = sorted((r for r in history if r["record_date"] >= today),
                      key=lambda r: r["record_date"])
    return "\n".join(
        ["NEW SINCE LAST RUN", *([line(r) for r in new] or ["Nothing new."]),
         "", "UPCOMING RECORD DATES",
         *([line(r) for r in upcoming] or ["None."])])


def send_email(text):
    user = os.environ["SMTP_USER"]
    message = EmailMessage()
    message["Subject"] = "Dividend update"
    message["From"] = user
    message["To"] = os.environ.get("MAIL_TO", user)
    message.set_content(text)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(user, os.environ["SMTP_APP_PASSWORD"])
        server.send_message(message)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--all", action="store_true")
    p.add_argument("--email", action="store_true")
    a = p.parse_args()

    rows = parse(fetch())
    if not a.all:
        names = watch_names(HERE / "watchlist.txt")
        rows = [r for r in rows if follows(r["company"], names)]

    path = HERE / "history.csv"
    history = read_history(path)
    seen = {key(r) for r in history}
    new = []
    for row in rows:
        if key(row) not in seen:
            seen.add(key(row))
            new.append(row)
    history += new

    shown = history
    if not a.all:
        shown = [r for r in history if follows(r["company"], names)]
    text = report(new, shown, dt.date.today().isoformat())
    print(text)
    if a.email:
        send_email(text)
    save(path, history)      # saved last, so a failed email is retried


if __name__ == "__main__":
    main()
