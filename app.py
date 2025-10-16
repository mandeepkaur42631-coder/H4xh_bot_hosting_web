
import os
import subprocess
import threading
import time
from functools import wraps
from flask import Flask, request, redirect, url_for, render_template, send_from_directory, flash, session

from werkzeug.utils import secure_filename

UPLOAD_FOLDER = os.path.abspath("./uploads")
BOT_FILENAME = os.path.join(UPLOAD_FOLDER, "bot.py")
REQ_FILENAME = os.path.join(UPLOAD_FOLDER, "requirements.txt")
LOGFILE = os.path.join(UPLOAD_FOLDER, "bot.log")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.secret_key = os.environ.get("FLASK_SECRET", "change-me-secret")

# simple auth (change USER / PASS via env)
ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("ADMIN_PASS", "1234")

# Global process handle
bot_process = {"proc": None, "lock": threading.Lock()}

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)
    return decorated

def install_requirements():
    if os.path.exists(REQ_FILENAME):
        cmd = ["python3", "-m", "pip", "install", "-r", REQ_FILENAME]
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        with open(LOGFILE, "a", encoding="utf-8") as f:
            f.write("\n\n--- Installing requirements ---\n")
            for line in p.stdout:
                f.write(line)
        p.wait()
        return p.returncode
    return 0

def start_bot():
    with bot_process["lock"]:
        if bot_process["proc"] and bot_process["proc"].poll() is None:
            return False
        if not os.path.exists(BOT_FILENAME):
            raise FileNotFoundError("Bot file not found. Upload bot.py first.")
        logfile = open(LOGFILE, "a", encoding="utf-8")
        cmd = ["python3", BOT_FILENAME]
        proc = subprocess.Popen(cmd, stdout=logfile, stderr=subprocess.STDOUT, text=True)
        bot_process["proc"] = proc
        return True

def stop_bot():
    with bot_process["lock"]:
        proc = bot_process.get("proc")
        if not proc:
            return False
        if proc.poll() is None:
            try:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                return True
            except Exception as e:
                print("Error stopping bot:", e)
                return False
        return False

def bot_status():
    proc = bot_process.get("proc")
    if not proc:
        return "stopped"
    if proc.poll() is None:
        return "running"
    return f"exited (code={proc.returncode})"

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        user = request.form.get("username","")
        pw = request.form.get("password","")
        if user == os.environ.get("ADMIN_USER", ADMIN_USER) and pw == os.environ.get("ADMIN_PASS", ADMIN_PASS):
            session["logged_in"] = True
            flash("Logged in.")
            return redirect(url_for("index"))
        flash("Invalid credentials.")
        return redirect(url_for("login"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("logged_in", None)
    flash("Logged out.")
    return redirect(url_for("login"))

@app.route("/")
@login_required
def index():
    code = ""
    if os.path.exists(BOT_FILENAME):
        with open(BOT_FILENAME, "r", encoding="utf-8") as f:
            code = f.read()
    req = ""
    if os.path.exists(REQ_FILENAME):
        with open(REQ_FILENAME, "r", encoding="utf-8") as f:
            req = f.read()
    status = bot_status()
    logfile = ""
    if os.path.exists(LOGFILE):
        with open(LOGFILE, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.read().splitlines()
            logfile = "\n".join(lines[-200:])
    return render_template("index.html", code=code, requirements=req, status=status, logfile=logfile)

@app.route("/upload_bot", methods=["POST"])
@login_required
def upload_bot():
    file = request.files.get("botfile")
    if not file:
        flash("No file selected")
        return redirect(url_for("index"))
    filename = secure_filename(file.filename)
    if not filename.endswith(".py"):
        flash("Please upload a .py file as bot.")
        return redirect(url_for("index"))
    save_path = BOT_FILENAME
    file.save(save_path)
    flash("bot uploaded.")
    return redirect(url_for("index"))

@app.route("/upload_requirements", methods=["POST"])
@login_required
def upload_requirements():
    file = request.files.get("reqfile")
    if not file:
        flash("No file selected")
        return redirect(url_for("index"))
    filename = secure_filename(file.filename)
    if filename != "requirements.txt":
        filename = "requirements.txt"
    save_path = REQ_FILENAME
    file.save(save_path)
    flash("requirements uploaded. Installing...")
    threading.Thread(target=install_requirements, daemon=True).start()
    return redirect(url_for("index"))

@app.route("/start", methods=["POST"])
@login_required
def route_start():
    try:
        install_requirements()
        ok = start_bot()
        if ok:
            flash("Bot started.")
        else:
            flash("Bot already running.")
    except FileNotFoundError as e:
        flash(str(e))
    except Exception as e:
        flash("Start failed: " + str(e))
    return redirect(url_for("index"))

@app.route("/stop", methods=["POST"])
@login_required
def route_stop():
    ok = stop_bot()
    if ok:
        flash("Bot stopped.")
    else:
        flash("Bot not running.")
    return redirect(url_for("index"))

@app.route("/restart", methods=["POST"])
@login_required
def route_restart():
    stop_bot()
    time.sleep(1)
    try:
        install_requirements()
        start_bot()
        flash("Bot restarted.")
    except Exception as e:
        flash("Restart failed: " + str(e))
    return redirect(url_for("index"))

@app.route("/save_edit", methods=["POST"])
@login_required
def save_edit():
    code = request.form.get("code_area", "")
    with open(BOT_FILENAME, "w", encoding="utf-8") as f:
        f.write(code)
    flash("Code saved.")
    stop_bot()
    time.sleep(1)
    try:
        install_requirements()
        start_bot()
        flash("Bot restarted after save.")
    except Exception as e:
        flash("Saved but restart failed: " + str(e))
    return redirect(url_for("index"))

@app.route("/download_log")
@login_required
def download_log():
    if os.path.exists(LOGFILE):
        return send_from_directory(UPLOAD_FOLDER, os.path.basename(LOGFILE), as_attachment=True)
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
