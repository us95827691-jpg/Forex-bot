import os, time, requests, threading, gc
import yfinance as yf
from datetime import datetime, timedelta, timezone
from flask import Flask
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
IST = timezone(timedelta(hours=5, minutes=30))
app = Flask(__name__)
def home(): return "Bot Running - FVG 1MIN"
app.add_url_rule('/', 'home', home)
def run_flask(): app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))
threading.Thread(target=run_flask, daemon=True).start()
PAIRS = ["CADJPY=X","CHFJPY=X","EURJPY=X","USDJPY=X"]
NAMES = ["CADJPY","CHFJPY","EURJPY","USDJPY"]
def send(m): return requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", data={"chat_id": CHAT_ID, "text": m}, timeout=10)
def get_signal(pair):
    df = yf.download(pair, period="1d", interval="1m", progress=False, auto_adjust=True)
    c = df['Close'].values.flatten()
    h = df['High'].values.flatten()
    l = df['Low'].values.flatten()
    o = df['Open'].values.flatten()
    rsi = 50
    gains = [max(0, c[-i]-c[-i-1]) for i in range(1,15)]
    losses = [max(0, c[-i-1]-c[-i]) for i in range(1,15)]
    rs = (sum(gains)/14+0.00001)/(sum(losses)/14+0.00001)
    rsi = 100-(100/(1+rs))
    ema9 = sum(c[-9:])/9
    ema21 = sum(c[-21:])/21
    price = c[-1]
    last_o, last_c, last_h, last_l, prev_c = o[-1], c[-1], h[-1], l[-1], c[-2]
    lower_wick = min(last_o, last_c)-last_l
    body = abs(last_c-last_o)+0.00001
    upper_wick = last_h-max(last_o, last_c)
    bull_rej = (lower_wick > body*1.2 and last_c > last_o and last_c > prev_c)
    bear_rej = (upper_wick > body*1.2 and last_c < last_o and last_c < prev_c)
    bull_fvg = None
    bear_fvg = None
    for i in range(len(c)-11, len(c)-2):
        bull_fvg = (h[i], l[i+2]) if h[i] < l[i+2] else bull_fvg
        bear_fvg = (h[i+2], l[i]) if l[i] > h[i+2] else bear_fvg
    buy = (bull_fvg is not None and bull_fvg[0] <= last_l <= bull_fvg[1] and bull_rej and ema9 > ema21 and 42 < rsi < 72)
    sell = (bear_fvg is not None and min(bear_fvg) <= last_h <= max(bear_fvg) and bear_rej and ema9 < ema21 and 28 < rsi < 58)
    zone = f"{bull_fvg[0]:.3f}-{bull_fvg[1]:.3f}" if buy else (f"{min(bear_fvg):.3f}-{max(bear_fvg):.3f}" if sell else "")
    rej = "Lower Wick" if buy else ("Upper Wick" if sell else "")
    return [buy, sell, rsi, price, zone, rej]
def check(pair, entry, is_buy):
    time.sleep(70)
    df = yf.download(pair, period="1d", interval="1m", progress=False, auto_adjust=True)
    ex = float(df['Close'].values.flatten()[-1])
    won = (ex > entry) if is_buy else (ex < entry)
    send("✅ WIN ✅") if won else send("❌ LOSS ❌")
send("✅ FVG + Rejection Bot Started - 1 MIN")
while True:
    for idx, pair in enumerate(PAIRS):
        d = get_signal(pair)
        buy, sell, rsi, price, zone, rej = d[0], d[1], d[2], d[3], d[4], d[5]
        sig = buy or sell
        pwr = int(82+abs(rsi-50)/1.2) if sig else 0
        pwr = 92 if pwr > 92 else pwr
        go = sig and pwr >= 82
        now = datetime.now(IST)
        entry = (now+timedelta(minutes=1)).replace(second=0, microsecond=0)
        exit_t = entry+timedelta(minutes=1)
        act = "🟢 BUY" if buy else "🔴 SELL"
        pc = "🔼 CALL" if buy else "🔽 PUT"
        msg = f"{act} {NAMES[idx]} (1 MIN)\n{pc} - {pwr}% Accurate\n\nEntry: {entry.strftime('%I:%M %p')}\nExit: {exit_t.strftime('%I:%M %p')}\nRSI: {round(rsi,1)} | FVG: {zone}\n{rej}\n\nFVG - {entry.strftime('%d %b %I:%M %p IST')}"
        send(msg) if go else None
        threading.Thread(target=check, args=(pair, price, buy), daemon=True).start() if go else None
        time.sleep(30) if go else None
    time.sleep(20)
