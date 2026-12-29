import os, time, requests, threading, gc
import yfinance as yf
from datetime import datetime, timedelta, timezone
from flask import Flask
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
IST = timezone(timedelta(hours=5, minutes=30))
app = Flask(__name__)
@app.route('/')
def home():
    return "Bot Running - FVG 1MIN"
def run_flask():
    app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))
threading.Thread(target=run_flask, daemon=True).start()
PAIRS = ["CADJPY=X","CHFJPY=X","EURJPY=X","USDJPY=X"]
NAMES = ["CADJPY","CHFJPY","EURJPY","USDJPY"]
def send(m):
    try:
        requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", data={"chat_id": CHAT_ID, "text": m}, timeout=10)
    except:
        pass
def get_round_time():
    now = datetime.now(IST)
    entry = (now + timedelta(minutes=1)).replace(second=0, microsecond=0)
    exit_t = entry + timedelta(minutes=1)
    return entry, exit_t
def get_fvg_signal(pair):
    try:
        df = yf.download(pair, period="1d", interval="1m", progress=False, auto_adjust=True)
        if len(df) < 60:
            del df
            gc.collect()
            return None
        c = df['Close'].values.flatten()
        h = df['High'].values.flatten()
        l = df['Low'].values.flatten()
        o = df['Open'].values.flatten()
        del df
        gc.collect()
        gains = []
        losses = []
        for i in range(1, 15):
            d = c[-i] - c[-i-1]
            if d > 0:
                gains.append(d)
            else:
                losses.append(abs(d))
        rs = (sum(gains) / 14 + 0.00001) / (sum(losses) / 14 + 0.00001)
        rsi = 100 - (100 / (1 + rs))
        ema9 = sum(c[-9:]) / 9
        ema21 = sum(c[-21:]) / 21
        price = c[-1]
        last_o = o[-1]
        last_c = c[-1]
        last_h = h[-1]
        last_l = l[-1]
        prev_c = c[-2]
        lower_wick = min(last_o, last_c) - last_l
        body
