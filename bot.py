import yfinance as yf
import pandas as pd
import time
import requests
import os
import datetime

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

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

    # Last BAND hui candle = Rejection wali candle
    last = df.iloc[-2]
    prev = df.iloc[-3]

    # EMA ka average lete hain
    ema = (float(last['EMA9']) + float(last['EMA15'])) / 2
    prev_ema = (float(prev['EMA9']) + float(prev['EMA15'])) / 2

    o = float(last['Open']); h = float(last['High'])
    l = float(last['Low']); c = float(last['Close'])
    prev_o = float(prev['Open']); prev_c = float(prev['Close'])

    body = abs(c - o)
    if body == 0:
        return None

    # --- BUY - Jaisa tune photo me dikhaya ---
    # Point 1: Pichhli RED
    # Point 2: Ab wali GREEN, Lambi neeche Wick
    # Point 3: Pichhli candle EMA ke NICHE band hui ho
    # Point 4: Wick ne EMA touch kiya, Close EMA ke UPAR
    lower_wick = min(o, c) - l
    if prev_c < prev_o and prev_c < prev_ema and c > o and l <= ema and c > ema:
        if lower_wick > body * 1.2:
            return "BUY"

    # --- SELL - Ulta ---
    # Point 1: Pichhli GREEN
    # Point 2: Ab wali RED, Lambi upar Wick
    # Point 3: Pichhli candle EMA ke UPAR band hui ho
    # Point 4: Wick ne EMA touch kiya, Close EMA ke NICHE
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
        now = datetime.datetime.now()
        if now.minute % 5 == 0 and now.second < 5:
            return now
        time.sleep(2)

def main():
    send_msg("✅ Bot Restart - FINAL LOCKED VERSION\n📊 Sirf 5-Min Wick Rejection\n📍 Point 3: Pichhli Candle EMA ke Niche/Upar\n⏰ Sirf Fix Time :00, :05, :10...")
    print("Bot Started FINAL LOCKED")
    active = {}
    last_signal = {}
    while True:
        now = wait_till_next_5min()
        key = now.strftime("%H:%M")
        print(f"--- Boundary {key} ---")

        # 1. Purane Trade ka Result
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
                        send_msg(f"✅ {pair} 1st Trade WIN 🎉\n💰 Direct WIN, MTG Ki Zaroorat Nahi\n⏸️ Ab Ruko, Agle Signal Ka Wait Karo")
                        del active[pair]
                    else:
                        send_msg(f"❌ {pair} 1st Trade LOSS\n⚠️ Ab 1 MTG Lelo SAME {direction}\n⏰ {key} se agle 5 min tak\n💰 Amount Double Karo")
                        active[pair] = {'direction': direction, 'stage': 'MTG'}
                else:
                    if result == "WIN":
                        send_msg(f"✅ {pair} MTG WIN 🎉\n💰 1st Loss Cover + Profit Ho Gaya\n⏸️ Ab Ruko, Agle Signal Ka Wait Karo")
                    else:
                        send_msg(f"❌ {pair} MTG Bhi LOSS\n🛑 Is Pair Ko Chhod Do, 2 MTG Mat Lena\n⏸️ Agle Signal Ka Wait Karo")
                    del active[pair]
            except Exception as e:
                print(f"Result error {pair}: {e}")

        # 2. Naya Signal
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
                    send_msg(f"🔥 EMA REJECTION {sig} - {name}\n⏰ {start} se {end} tak (5 MIN)\n📊 Lambi Wick Rejection Confirm\n📍 Pichhli Candle EMA ke Niche/Upar Thi\n🎯 1st Trade Lo")
                    active[name] = {'direction': sig, 'stage': '1st'}
                    print(f"Signal {name} {sig}")
            except Exception as e:
                print(f"Signal error {name}: {e}")

        time.sleep(60)

if __name__ == "__main__":
    main()
