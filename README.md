# Dividend and distribution tracker (India)

Reads NSE's corporate action feed, keeps the dividends and distributions for the companies, REITs and InvITs you follow, and shows what is new and which record dates are coming. Pure Python 3, no dependencies.

## Run it

```bash
python -m unittest
python tracker.py          # companies in watchlist.txt
python tracker.py --all    # everything in the feed
```

For email, set `SMTP_USER` and `SMTP_APP_PASSWORD` (a Gmail app password) as environment variables and add `--email`. Never put the password in the code.

## Run it daily on Windows

In PowerShell, from this folder:

```powershell
schtasks /Create /SC DAILY /ST 19:00 /TN "DividendTracker" /TR "python '$PWD\tracker.py' --email"
```

The task runs when the laptop is on and you are signed in.

## Limits

- The feed only holds recent entries, so history builds up from your first run. A missed day can mean a missed entry.
- To buy and still receive a dividend, you must buy before the ex-date.
- Check amounts against the company's filing before relying on them.
