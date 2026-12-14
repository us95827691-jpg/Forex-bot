from flask import Flask
from threading import Thread
import os, time, requests, yfinance as yf
from datetime import datetime, timedelta, timezone

UTC = timezone(timedelta(hours=5, minutes=30))
app = Flask('')
@app.route('/')
def home(): return "EMA Rejection + MTG Bot Live"
def run(): app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))
Thread(target=run, daemon=True).start()

# Sirf 4 Pair - Final
PAIRS = ["EURUSD=X", "AUDCHF=X", "AUDUSD=X", "USDJPY=X"]
TOKEN = os.getenv("BOT_TOKEN")
CHAT = os.getenv("CHAT_ID")

active_trades = {}

def send(msg):
    try:
        requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage", data={"chat_id": CHAT, "text": msg}, timeout=15)
    except: pass

time.sleep(5)
send(f"✅ EMA 9/15 Rejection + 1 MTG Bot Started\nPairs: EURUSD, AUDCHF, AUDUSD, USDJPY\nTimeframe: 5 Min | Max 1 MTG")

while True:
    try:
        for PAIR in PAIRS:
            df = yf.download(PAIR, period="2d", interval="5m", progress=False, auto_adjust=True)
            if len(df) < 30: continue

            close = df['Close'].iloc[:,0] if 'DataFrame' in str(type(df['Close'])) else df['Close']
            open_p = df['Open'].iloc[:,0] if 'DataFrame' in str(type(df['Open'])) else df['Open']
            high = df['High'].iloc[:,0] if 'DataFrame' in str(type(df['High'])) else df['High']
            low = df['Low'].iloc[:,0] if 'DataFrame' in str(type(df['Low'])) else df['Low']

            ema9 = float(close.ewm(span=9).mean().iloc[-1])
            ema15 = float(close.ewm(span=15).mean().iloc[-1])
            ema50 = float(close.ewm(span=50).mean().iloc[-1])

            last_o = float(open_p.iloc[-1]); last_c = float(close.iloc[-1])
            last_h = float(high.iloc[-1]); last_l = float(low.iloc[-1])
            rng = last_h - last_l
            if rng == 0: continue

            ema_gap = abs(ema9 - ema15) / last_c * 100
            ema_close = ema_gap < 0.05
            touched_both = (last_l <= ema9 <= last_h) and (last_l <= ema15 <= last_h)

            upper_wick = last_h - max(last_o, last_c)
            lower_wick = min(last_o, last_c) - last_l
            upper_pct = (upper_wick / rng) * 100
            lower_pct = (lower_wick / rng) * 100

            now = datetime.now(UTC)
            name = PAIR.replace("=X","")

            # --- MTG CHECK ---
            if PAIR in active_trades:
                trade = active_trades[PAIR]
                if trade["side"] == "SELL" and last_c < trade["entry"]:
                    send(f"✅ WIN {name} - MTG {trade['mtg']} me WIN ho gaya! Agle signal ka wait karo.")
                    del active_trades[PAIR]
                    continue
                elif trade["side"] == "SELL" and last_c > trade["entry"]:
                    if trade["mtg"] == 0:
                        send(f"⚠️ 1st LOSS {name}\nAbhi 1 MTG Lelo SAME SELL Me\nAmount: 2.2x Karo\nTime: {now.strftime('%I:%M %p')} se 5 Min")
                        active_trades[PAIR] = {"side": "SELL", "entry": last_c, "mtg": 1}
                    else:
                        send(f"❌ 2nd LOSS {name} - Is pair ko aaj chhod do, 2 MTG ho gaye.")
                        del active_trades[PAIR]
                    continue
                elif trade["side"] == "BUY" and last_c > trade["entry"]:
                    send(f"✅ WIN {name} - MTG {trade['mtg']} me WIN ho gaya! Agle signal ka wait karo.")
                    del active_trades[PAIR]
                    continue
                elif trade["side"] == "BUY" and last_c < trade["entry"]:
                    if trade["mtg"] == 0:
                        send(f"⚠️ 1st LOSS {name}\nAbhi 1 MTG Lelo SAME BUY Me\nAmount: 2.2x Karo\nTime: {now.strftime('%I:%M %p')} se 5 Min")
                        active_trades[PAIR] = {"side": "BUY", "entry": last_c, "mtg": 1}
                    else:
                        send(f"❌ 2nd LOSS {name} - Is pair ko aaj chhod do, 2 MTG ho gaye.")
                        del active_trades[PAIR]
                    continue

            # --- NAYA SIGNAL ---
            sig = None
            if ema_close and touched_both and upper_pct > 50 and last_c < last_o and last_c < ema9 and last_c < ema15 and last_c < ema50:
                sig = "SELL"
            elif ema_close and touched_both and lower_pct > 50 and last_c > last_o and last_c > ema9 and last_c > ema15 and last_c > ema50:
                sig = "BUY"

            if sig:
                exit_t = now + timedelta(minutes=5)
                send(f"🔥 EMA REJECTION {sig} {name}\n⏰ {now.strftime('%I:%M %p')} se {exit_t.strftime('%I:%M %p')} tak (5 MIN)\n📊 1st Trade Lo - Loss hua to Bot khud MTG bolega")
                active_trades[PAIR] = {"side": sig, "entry": last_c, "mtg": 0}
                time.sleep(3)
        time.sleep(120)
    except Exception as e:
        print(f"Error: {e}"); time.sleep(30)
