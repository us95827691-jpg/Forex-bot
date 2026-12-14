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

    # Last BAND hui 5-min candle
    last = df.iloc[-2]
    ema9 = float(last['EMA9'])
    ema15 = float(last['EMA15'])
    o = float(last['Open']); h = float(last['High'])
    l = float(last['Low']); c = float(last['Close'])

    # EMA chipke hone chahiye
    if abs(ema9 - ema15) / c > 0.0005:
        return None

    body = abs(c - o)
    rng = h - l
    if rng == 0 or body / rng < 0.3:
        return None

    # BUY - 5 MIN Rejection
    if l <= min(ema9, ema15) and c > max(ema9, ema15) and c > o:
        if (min(o, c) - l) > body * 0.4:
            return "BUY"
    # SELL - 5 MIN Rejection
    if h >= max(ema9, ema15) and c < min(ema9, ema15) and c < o:
        if (h - max(o, c)) > body * 0.4:
            return "SELL"
    return None

def check_result(df, direction):
    # Abhi band hui candle = Trade wali candle
    # df[-2] = band hui candle
    last = df.iloc[-2]
    o = float(last['Open']); c = float(last['Close'])
    if direction == "BUY":
        return "WIN" if c > o else "LOSS"
    else:
        return "WIN" if c < o else "LOSS"

def main():
    send_msg("✅ Bot Restart - FINAL VERSION\n📊 Sirf 5-MIN Rejection\n⏰ Sirf Fix Time :00, :05, :10...\n📈 Auto WIN / LOSS / MTG WIN")
    print("Bot Started FINAL")

    # Active trades: {pair: {direction, stage: '1st' or 'MTG', signal_time}}
    active = {}
    last_signal_time = {}

    while True:
        now = datetime.datetime.now()
        # Sirf 5-min boundary pe
        if now.minute % 5 == 0 and now.second < 12:
            key = now.strftime("%H:%M")
            print(f"--- Boundary {key} ---")

            # 1. PEHLE PURANE TRADE KA RESULT CHECK KARO
            for pair in list(active.keys()):
                info = active[pair]
                symbol = PAIRS[pair]
                try:
                    df = get_df(symbol)
                    if df is None: continue
                    result = check_result(df, info['direction'])
                    direction = info['direction']

                    if info['stage'] == '1st':
                        if result == "WIN":
                            send_msg(f"✅ {pair} 1st Trade WIN 🎉\n💰 Direct WIN, MTG Ki Zaroorat Nahi\n⏸️ Ab Ruko, Agle Signal Ka Wait Karo")
                            del active[pair]
                        else:
                            # LOSS -> MTG bhejo
                            send_msg(f"❌ {pair} 1st Trade LOSS\n⚠️ Ab 1 MTG Lelo SAME {direction}\n⏰ {key} se agle 5 min tak\n💰 Amount Double Karo")
                            active[pair] = {'direction': direction, 'stage': 'MTG'}
                    else: # MTG stage
                        if result == "WIN":
                            send_msg(f"✅ {pair} MTG WIN 🎉\n💰 1st Loss Cover + Profit Ho Gaya\n⏸️ Ab Ruko, Agle Signal Ka Wait Karo")
                        else:
                            send_msg(f"❌ {pair} MTG Bhi LOSS\n🛑 Is Pair Ko Chhod Do, 2 MTG Mat Lena\n⏸️ Agle Signal Ka Wait Karo")
                        del active[pair]
                except Exception as e:
                    print(f"Result error {pair}: {e}")

            # 2. AB NAYE SIGNAL CHECK KARO - Sirf jinka active trade nahi hai
            for name, symbol in PAIRS.items():
                if name in active:
                    continue
                try:
                    df = get_df(symbol)
                    if df is None: continue
                    sig = check_5min_rejection(df)
                    if sig and last_signal_time.get(name) != key:
                        last_signal_time[name] = key
                        end = (now + datetime.timedelta(minutes=5)).strftime("%I:%M %p")
                        start = now.strftime("%I:%M %p")
                        send_msg(f"🔥 EMA REJECTION {sig} - {name}\n⏰ {start} se {end} tak (5 MIN)\n📊 5-Min Candle pe Rejection Confirm Hai\n🎯 1st Trade Lo")
                        active[name] = {'direction': sig, 'stage': '1st'}
                        print(f"Signal {name} {sig}")
                except Exception as e:
                    print(f"Signal error {name}: {e}")

            print("Sleeping till next 5-min...")
            time.sleep(290)
        else:
            time.sleep(5)

if __name__ == "__main__":
    main()
