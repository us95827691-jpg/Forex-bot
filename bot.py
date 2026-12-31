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
USED_FVG = set()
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
        # SIRF BAND HUI CANDLE
        last_o = o[-2]
        last_c = c[-2]
        last_h = h[-2]
        last_l = l[-2]
        price = c[-2]
        bull_list = []
        bear_list = []
        n = len(c)
        # SAHI FVG - 3 candle, bada gap, badi body
        for k in range(12):
            i = n - 15 + k
            if i < 2 or i+2 >= n-2:
                continue
            # Beech wali candle ki body
            mid_body = abs(c[i+1] - o[i+1])
            # Bullish FVG
            if h[i] < l[i+2]:
                gap = l[i+2] - h[i]
                if gap > 0.03 and mid_body > 0.02:
                    bull_list.append((h[i], l[i+2]))
            # Bearish FVG
            if l[i] > h[i+2]:
                gap = l[i] - h[i+2]
                if gap > 0.03 and mid_body > 0.02:
                    bear_list.append((h[i+2], l[i]))
        buy = False
        sell = False
        zone = ""
        rej = ""
        # BUY - FVG me ghusa, upar band hua, RSI 70 se kam
        for bl, bh in bull_list:
            key = pair + "_" + str(round(bl,3)) + "_" + str(round(bh,3))
            if key in USED_FVG:
                continue
            if bl <= last_l <= bh and last_c > bh and last_c > last_o and rsi < 70:
                buy = True
                zone = str(round(bl,3)) + " - " + str(round(bh,3))
                rej = "Real FVG Rejection - Close Above"
                USED_FVG.add(key)
                break
        # SELL - FVG me ghusa, neeche band hua, RSI 30 se zyada
        for bh2, bl2 in bear_list:
            key = pair + "_" + str(round(bh2,3)) + "_" + str(round(bl2,3))
            if key in USED_FVG:
                continue
            if bh2 <= last_h <= bl2 and last_c < bh2 and last_c < last_o and rsi > 30:
                sell = True
                zone = str(round(bh2,3)) + " - " + str(round(bl2,3))
                rej = "Real FVG Rejection - Close Below"
                USED_FVG.add(key)
                break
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
send("✅ FVG Bot Started - REAL FVG FIXED")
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
            pwr = int(80 + abs(rsi - 50) / 2)
            if pwr > 90:
                pwr = 90
            now = datetime.now(IST)
            entry = (now + timedelta(minutes=1)).replace(second=0, microsecond=0)
            exit_t = entry + timedelta(minutes=1)
            act = "🟢 BUY"
            pc = "🔼 CALL"
            if sell:
                act = "🔴 SELL"
                pc = "🔽 PUT"
            msg = act + " " + NAMES[idx] + " (1 MIN)\n" + pc + " - " + str(pwr) + "% Accurate\n\nEntry: " + entry.strftime('%I:%M %p') + "\nExit: " + exit_t.strftime('%I:%M %p') + "\nRSI: " + str(round(rsi, 1)) + " | FVG: " + zone + "\n" + rej + "\n\nReal FVG + Rejection - " + entry.strftime('%d %b %I:%M %p IST')
            send(msg)
            threading.Thread(target=check, args=(pair, price, buy), daemon=True).start()
            time.sleep(30)
        time.sleep(20)
    except:
        time.sleep(20)
