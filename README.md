
# TG Bot Host
Ready-to-deploy Flask app for hosting a single Telegram (or other Python) bot with:
- Upload / edit bot.py
- Upload requirements.txt (auto pip install)
- Start / Stop / Restart bot
- Tail logs and download
- Simple login (default admin/1234). Change via env ADMIN_USER and ADMIN_PASS.

Deploy:
- Push this repo to GitHub and connect to Render / Railway / any host.
- For Render, set environment variables: ADMIN_USER, ADMIN_PASS, FLASK_SECRET
