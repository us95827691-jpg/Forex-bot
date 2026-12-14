import yfinance as yf
import pandas as pd
import time
import requests
import os
import datetime
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

# --- Render ko khush karne ke liye Port wala jugaad ---
# Web Service ko Port chahiye hota hai, isliye ek chota server chala dete hain
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running")
    def log_message(self, format, *args):
        return

def run_server():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()

threading.Thread(target=run_server, daemon=True).start()
# --- Port fix khatam ---

PAIRS = {
    "EURUSD": "EURUSD=X",
    "AUDCHF": "AUDCHF=X",
    "AUDUSD": "AUD=X",
    "USDJPY": "USDJPY=X",
}

def send_msg(text):
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        requests.post(url, data={"chat_id": CHAT_ID, "text": text}, timeout=10)
    except Exception as e:
        print(f"Telegram error: {e}")

def get_df(symbol):
    df = yf.download(symbol, period="1d", interval="5m", progress=False, auto_adjust=True)
    if df.empty:
        return None
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df.dropna()

def check_5min_rejection(df):
    if len(df) < 30:
        return None
    df = df.copy()
    df['EMA9'] = df['Close'].ewm(span=9, adjust=False).mean()
    df['EMA15'] = df['Close'].ewm(span=15, adjust=False).mean()
    last = df.iloc[-2]
    prev = df.iloc[-3]
    ema = (float(last['EMA9']) + float(last['EMA15'])) / 2
    prev_ema = (float(prev['EMA9']) + float(prev['EMA15'])) / 2
    o = float(last['Open']); h = float(last['High'])
    l = float(last['Low']); c = float(last['Close'])
    prev_o = float(prev['Open']); prev_c = float(prev['Close'])
    body = abs(c - o)
    if body == 0:
        return None
    lower_wick = min(o, c) - l
    if prev_c < prev_o and prev_c < prev_ema and c > o and l <= ema and c > ema:
        if lower_wick > body * 1.2:
            return "BUY"
    upper_wick = h - max(o, c)
    if prev_c > prev_o and prev_c > prev_ema and c < o and h >= ema and c < ema:
        if upper_wick > body * 1.2:
            return "SELL"
    return None

def check_result(df, direction):
    last = df.iloc[-2]
    o = float(last['Open']); c = float(last['Close'])
    if direction == "BUY":
        return "WIN" if c > o else "LOSS"
    else:
        return "WIN" if c < o else "LOSS"

def wait_till_next_5min():
    while True:
        now = datetime.datetime.now(IST)
        if now.minute % 5 == 0 and now.second < 5:
            return now
        time.sleep(2)

def main():
    send_msg("✅ Bot Restart - FINAL + PORT FIX\n📊 5-Min Wick Rejection\n⏰ IST Time, Sirf :00, :05, :10 pe")
    print("Bot Started FINAL + PORT FIX")
    active = {}
    last_signal = {}
    while True:
        now = wait_till_next_5min()
        key = now.strftime("%H:%M")
        print(f"--- Boundary {key} ---")
        for pair in list(active.keys()):
            info = active[pair]
            try:
                df = get_df(PAIRS[pair])
                if df is None:
                    continue
                result = check_result(df, info['direction'])
                direction = info['direction']
                if info['stage'] == '1st':
                    if result == "WIN":
                        send_msg(f"✅ {pair} 1st Trade WIN 🎉")
                        del active[pair]
                    else:
                        send_msg(f"❌ {pair} 1st Trade LOSS\n⚠️ Ab 1 MTG Lelo SAME {direction}\n⏰ {key} se agle 5 min tak")
                        active[pair] = {'direction': direction, 'stage': 'MTG'}
                else:
                    if result == "WIN":
                        send_msg(f"✅ {pair} MTG WIN 🎉")
                    else:
                        send_msg(f"❌ {pair} MTG Bhi LOSS\n🛑 Is Pair Ko Chhod Do")
                    del active[pair]
            except Exception as e:
                print(f"Result error {pair}: {e}")
        for name, symbol in PAIRS.items():
            if name in active:
                continue
            try:
                df = get_df(symbol)
                if df is None:
                    continue
                sig = check_5min_rejection(df)
                if sig and last_signal.get(name) != key:
                    last_signal[name] = key
                    end = (now + datetime.timedelta(minutes=5)).strftime("%I:%M %p")
                    start = now.strftime("%I:%M %p")
                    send_msg(f"🔥 EMA REJECTION {sig} - {name}\n⏰ {start} se {end} tak (5 MIN)\n📊 Lambi Wick Rejection Confirm\n🎯 1st Trade Lo")
                    active[name] = {'direction': sig, 'stage': '1st'}
            except Exception as e:
                print(f"Signal error {name}: {e}")
        time.sleep(60)

if __name__ == "__main__":
    main()
