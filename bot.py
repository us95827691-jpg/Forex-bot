import os, time
from flask import Flask
print("TEST START - Bot file sahi hai", flush=True)
app = Flask(__name__)
@app.route('/')
def home(): return "Test OK"
import threading
def run(): app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))
threading.Thread(target=run, daemon=True).start()
print("FLASK START HO GAYA", flush=True)
import requests
BOT = os.getenv("BOT_TOKEN")
CHAT = os.getenv("CHAT_ID")
print(f"BOT_TOKEN hai ya nahi: {bool(BOT)} CHAT_ID hai ya nahi: {bool(CHAT)}", flush=True)
try:
    requests.post(f"https://api.telegram.org/bot{BOT}/sendMessage", data={"chat_id": CHAT, "text": "TEST MESSAGE - Bot chal gaya ✅"}, timeout=10)
    print("TELEGRAM MESSAGE BHEJ DIYA", flush=True)
except Exception as e:
    print(f"TELEGRAM FAIL: {e}", flush=True)
while True:
    print("Bot zinda hai...", flush=True)
    time.sleep(60)
