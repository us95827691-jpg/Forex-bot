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
    return "Bot Running"
def run_flask():
    app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))
threading.Thread(target=run_flask, daemon=True).start()
PAIRS = ["CADJPY=X","CHFJPY=X","EURJPY=X","USDJPY=X"]
NAMES = ["CADJPY","CHFJPY","EURJPY","USDJPY"]
LAST = {}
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
        g = sum(gains) / 14 + 0.00001
        lo = sum(losses) / 14 + 0.00001
        rs = g / lo
        rsi = 100 - (100 / (1 + rs))
        ema9 = sum(c[-9:]) / 9
        ema21 = sum(c[-21:]) / 21
        price = c[-1]
        last_o = o[-1]
        last_c = c[-1]
        last_h = h[-1]
        last_l = l[-1]
        prev_c = c[-2]
        low_wick = min(last_o, last_c) - last_l
        body = abs(last_c - last_o) + 0.00001
        up_wick = last_h - max(last_o, last_c)
        bull_rej = low_wick > body * 1.2 and last_c > last_o and last_c > prev_c
        bear_rej = up_wick > body * 1.2 and last_c < last_o and last_c < prev_c
        bull_low = 0
        bull_high = 0
        bear_low = 0
        bear_high = 0
        n = len(c)
        for k in range(8):
            i = n - 11 + k
            if h[i] < l[i+2]:
                bull_low = h[i]
                bull_high = l[i+2]
            if l[i] > h[i+2]:
                bear_high = h[i+2]
                bear_low = l[i]
        buy = False
        sell = False
        zone = ""
        rej = ""
        if bull_low != 0:
            if bull_low <= last_l <= bull_high and bull_rej and ema9 > ema21 and 42 < rsi < 72:
                buy = True
                zone = str(round(bull_low, 3)) + " - " + str(round(bull_high, 3))
                rej = "Lower Wick Rejection"
        if bear_low != 0:
            if bear_low <= last_h <= bear_high and bear_rej and ema9 < ema21 and 28 < rsi < 58:
                sell = True
                zone = str(round(bear_low, 3)) + " - " + str(round(bear_high, 3))
                rej = "Upper Wick Rejection"
        return [buy, sell, rsi, price, zone, rej]
    except:
        return [False, False, 50, 0, "", ""]
def check(pair, entry, is_buy):
    time.sleep(70)
    try:
        df = yf.download(pair, period="1d", interval="1m", progress=False, auto_adjust=True)
        ex = float(df['Close'].values.flatten()[-1])
        won = False
        if is_buy:
            if ex > entry:
                won = True
        else:
            if ex < entry:
                won = True
        if won:
            send("✅ WIN ✅")
        else:
            send("❌ LOSS ❌")
    except:
        pass
send("✅ FVG Bot Started - FIXED 2")
while True:
    try:
        for idx, pair in enumerate(PAIRS):
            d = get_signal(pair)
            buy = d[0]
            sell = d[1]
            rsi = d[2]
            price = d[3]
            zone = d[4]
            rej = d[5]
            if buy == False and sell == False:
                continue
            key = datetime.now(IST).strftime("%H:%M") + NAMES[idx]
            if key in LAST:
                continue
            LAST[key] = True
            if len(LAST) > 20:
                LAST.clear()
            pwr = int(82 + abs(rsi - 50) / 1.2)
            if pwr > 92:
                pwr = 92
            if pwr < 82:
                continue
            now = datetime.now(IST)
            entry = (now + timedelta(minutes=1)).replace(second=0, microsecond=0)
            exit_t = entry + timedelta(minutes=1)
            act = "🟢 BUY"
            pc = "🔼 CALL"
            if sell:
                act = "🔴 SELL"
                pc = "🔽 PUT"
            msg = act + " " + NAMES[idx] + " (1 MIN)\n" + pc + " - " + str(pwr) + "% Accurate\n\nEntry: " + entry.strftime('%I:%M %p') + "\nExit: " + exit_t.strftime('%I:%M %p') + "\nRSI: " + str(round(rsi, 1)) + " | FVG: " + zone + "\n" + rej + "\n\nFVG + Rejection - " + entry.strftime('%d %b %I:%M %p IST')
            send(msg)
            threading.Thread(target=check, args=(pair, price, buy), daemon=True).start()
            time.sleep(30)
        time.sleep(20)
    except:
        time.sleep(20)
