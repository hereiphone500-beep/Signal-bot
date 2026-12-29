import os, json, time, urllib.request, urllib.parse

COINS = [c + "USDT" for c in
         "BTC ETH BNB SOL XRP DOGE ADA TRX AVAX LINK DOT LTC BCH SUI NEAR APT UNI ARB OP PEPE".split()]
TOKEN = os.environ["TG_TOKEN"]
CHAT = os.environ["TG_CHAT"]

def candles(symbol):
    url = f"https://data-api.binance.vision/api/v3/klines?symbol={symbol}&interval=15m&limit=200"
    with urllib.request.urlopen(url, timeout=20) as r:
        data = json.load(r)
    now = time.time() * 1000
    return [k for k in data if k[6] < now]  # sirf band ho chuki candles

def ema(values, n):
    out = [values[0]]
    for v in values[1:]:
        out.append(out[-1] + (v - out[-1]) * 2 / (n + 1))
    return out

def rsi(closes, n=14):
    gain = loss = 0.0
    for i in range(1, len(closes)):
        d = closes[i] - closes[i - 1]
        w = 1 / min(i, n)
        gain += (max(d, 0) - gain) * w
        loss += (max(-d, 0) - loss) * w
    return 100.0 if loss == 0 else 100 - 100 / (1 + gain / loss)

def signal(symbol, k):
    high = [float(x[2]) for x in k]
    low = [float(x[3]) for x in k]
    close = [float(x[4]) for x in k]
    fast, slow = ema(close, 9), ema(close, 21)
    up = fast[-2] <= slow[-2] and fast[-1] > slow[-1]
    down = fast[-2] >= slow[-2] and fast[-1] < slow[-1]
    vol = [float(x[5]) for x in k]
    busy = vol[-1] >= 2 * sum(vol[-21:-1]) / 20  # volume kam az kam 2 guna
    if not (up or down) or not busy:
        return None
    r, price = rsi(close), close[-1]
    atr = sum(max(high[i] - low[i], abs(high[i] - close[i-1]), abs(low[i] - close[i-1]))
              for i in range(-14, 0)) / 14
    side = 1 if up else -1
    sl, tp = price - side * 1.5 * atr, price + side * 3 * atr
    strong = 50 <= r <= 70 if up else 30 <= r <= 50
    if not strong:
        return None
    if up:
        spot = "BUY" if strong else "Ruko"
    else:
        spot = "SELL / nikal jao (agar coin hai)"
    fut = ("LONG" if up else "SHORT") if strong else "Koi trade nahi"
    text = f"{symbol}\nPrice: {price:.8g}\nRSI: {r:.0f}\nSpot: {spot}\nFutures: {fut}"
    if strong:
        text += f"\nFutures SL: {sl:.6g}\nFutures TP: {tp:.6g}\nLeverage: 2x se zyada nahi"
    return text

def send(text):
    body = urllib.parse.urlencode({"chat_id": CHAT, "text": text}).encode()
    urllib.request.urlopen(f"https://api.telegram.org/bot{TOKEN}/sendMessage", body, timeout=20)

if __name__ == "__main__":
    if os.environ.get("TEST") == "workflow_dispatch":
        send("Bot chal raha hai ✅")
    for c in COINS:
        try:
            msg = signal(c, candles(c))
        except Exception as e:
            print(c, "skip:", e)
            continue
        if msg:
            send(msg + "\n\nYe andaza hai, guarantee nahi.")
