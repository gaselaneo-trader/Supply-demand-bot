import os, json, urllib.request, urllib.parse, time

TOKEN = os.environ["BOTTOKEN"]
CHAT = os.environ["CHATID"]

SYMBOLS = {"GER30": "%5EGDAXI", "US30": "%5EDJI"}

def send(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": CHAT, "text": msg}).encode()
    urllib.request.urlopen(url, data=data, timeout=20)

def candles(sym):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=15m&range=5d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    j = json.load(urllib.request.urlopen(req, timeout=20))
    r = j["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    out = []
    for t, o, h, l, c in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"]):
        if None not in (o, h, l, c):
            out.append((t, o, h, l, c))
    return out

def check(name, sym):
    cs = candles(sym)
    if len(cs) < 30:
        return
    last = cs[-2]  # last closed candle
    # only alert on fresh candle, avoids repeats
    if time.time() - last[0] > 20 * 60:
        return
    bodies = [abs(c[4] - c[1]) for c in cs[-30:-2]]
    avg = sum(bodies) / len(bodies)
    price = last[4]

    for i in range(len(cs) - 25, len(cs) - 3):
        base = cs[i]
        move = cs[i + 1]
        body = abs(move[4] - move[1])
        if body < avg * 2:
            continue
        zone_low, zone_high = base[3], base[2]
        if not (zone_low <= price <= zone_high):
            continue
        # zone must be fresh: price did not return before now
        touched = any(zone_low <= c[4] <= zone_high for c in cs[i+2:-2])
        if touched:
            continue
        if move[4] > move[1] and last[4] > last[1]:  # demand + bullish confirm
            sl = zone_low - avg * 0.5
            tp = price + (price - sl) * 2
            send(f"{name} BUY - Demand zone M15\nEntry: {price:.1f}\nSL: {sl:.1f}\nTP: {tp:.1f}\nCheck Razor price before demo entry")
            return
        if move[4] < move[1] and last[4] < last[1]:  # supply + bearish confirm
            sl = zone_high + avg * 0.5
            tp = price - (sl - price) * 2
            send(f"{name} SELL - Supply zone M15\nEntry: {price:.1f}\nSL: {sl:.1f}\nTP: {tp:.1f}\nCheck Razor price before demo entry")
            return

for n, s in SYMBOLS.items():
    try:
        check(n, s)
    except Exception as e:
        print(n, e)
print("scan done")
