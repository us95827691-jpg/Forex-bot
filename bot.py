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
    r = requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", data={"chat_id": CHAT_ID, "text": m}, timeout=10)
    return r
def get_round_time():
    now = datetime.now(IST)
    entry = (now + timedelta(minutes=1)).replace(second=0, microsecond=0)
    exit_t = entry + timedelta(minutes=1)
    return entry, exit_t
def get_fvg_signal(pair):
    df = yf.download(pair, period="1d", interval="1m", progress=False, auto_adjust=True)
    if len(df) < 60:
        del df
        gc.collect()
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
    body = abs(last_c - last_o)
    if body == 0:
        body = 0.00001
    upper_wick = last_h - max(last_o, last_c)
    bullish_rej = False
    bearish_rej = False
    if lower_wick > body * 1.2 and last_c > last_o and last_c > prev_c:
        bullish_rej = True
    if upper_wick > body * 1.2 and last_c < last_o and last_c < prev_c:
        bearish_rej = True
    bullish_fvg = None
    bearish_fvg = None
    for i in range(len(c) - 11, len(c) - 2):
        if h[i] < l[i+2]:
            bullish_fvg = (h[i], l[i+2])
        if l[i] > h[i+2]:
            bearish_fvg = (h[i+2], l[i])
    buy = False
    sell = False
    fvg_zone = ""
    rej = ""
    if bullish_fvg is not None:
        low_gap = bullish_fvg[0]
        high_gap = bullish_fvg[1]
        if low_gap <= last_l <= high_gap and bullish_rej and ema9 > ema21 and 42 < rsi < 72:
            buy = True
            fvg_zone = f"{low_gap:.3f} - {high_gap:.3f}"
            rej = "Lower Wick Rejection"
    if bearish_fvg is
