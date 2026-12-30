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
LAST_SENT = {}
def send(m):
    try:
        requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", data={"chat_id": CHAT_ID, "text": m}, timeout=10)
    except:
        pass
def get_signal(pair):
    try:
        df = yf.download(pair, period="1d", interval="1m", progress=False, auto_adjust=True)
        if len(df) < 60:
            return [False, False, 50, 0, "", ""]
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
        rs = (sum(gains)/14+0.00001)/(sum(losses)/14+0.00001)
        rsi = 100 - (100/(1+rs))
        ema9 = sum(c[-9:])/9
        ema21 = sum(c[-21:])/21
        price = c[-1]
        last_o, last_c, last_h, last_l, prev_c = o[-1], c[-1], h[-1], l[-1], c[-2]
        lower_wick = min(last_o, last_c) - last_l
        body = abs(last_c - last_o
