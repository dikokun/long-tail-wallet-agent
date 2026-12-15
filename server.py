#!/usr/bin/env python3
"""Long Tail Wallet Agent — Solana wallet exposure memo powered by CoinGecko.

Reads a Solana wallet's SOL + SPL balances from public RPC, prices every
mapped holding with the CoinGecko public API, and writes a decision-ready
memo: what moved the wallet in the last 24h, by how many dollars, and where
the concentration risk sits. Every number is traceable to its source.
No API key required. Python standard library only.
"""
import json
import os
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
SOLANA_RPC = os.environ.get("SOLANA_RPC", "https://api.mainnet-beta.solana.com")
COINGECKO = os.environ.get("COINGECKO_API", "https://api.coingecko.com/api/v3")
COINGECKO_KEY = os.environ.get("COINGECKO_API_KEY", "")
TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
TOKEN_2022_PROGRAM = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"

# Curated mint -> (symbol, CoinGecko id). Unmapped mints are labelled, never guessed.
MINT_MAP = {
    "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": ("USDC", "usd-coin"),
    "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB": ("USDT", "tether"),
    "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN": ("JUP", "jupiter-exchange-solana"),
    "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263": ("BONK", "bonk"),
    "EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm": ("WIF", "dogwifcoin"),
    "HZ1JovNiVvGrGNiiYvEozEVgZ58xaU3RKwX8eACQBCt3": ("PYTH", "pyth-network"),
    "jtojtomepa8beP8AuQc6eXt5FriJwfFMwQx2v2f9mCL": ("JTO", "jito-governance-token"),
    "4k3Dyjzvzp8eMZWUXbBCjEvwSkkk59S5iCNLY3QrkX6R": ("RAY", "raydium"),
    "orcaEKTdK7LKz57vaAYr9QeNsVEPfiu6QeMU1kektZE": ("ORCA", "orca"),
    "mSoLzYCxHdYgdzU16g5QSh3i5K3z3KZK7ytfqcJm7So": ("mSOL", "msol"),
    "bSo13r4TkiE4KumL71LsHTPpL2euBYLFx6h9HP3piy1": ("bSOL", "blazestake-staked-sol"),
    "7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr": ("POPCAT", "popcat"),
    "MEW1gQWJ3nEXg2qgERiKu7FAFj79PHvQVREQUzScPP5": ("MEW", "cat-in-a-dogs-world"),
    "hntyVP6YFm1Hg25TN9WGLqM12b8TQmcknKrdu1oxWux": ("HNT", "helium"),
    "rndrizKT3MK1iimdxRdWabcF7Zg7AR5T4nud4EkHBof": ("RENDER", "render-token"),
    "85VBFQZC9TZkfaptBWjvUw7YbZjy52A6mjtPGjstQAmQ": ("W", "wormhole"),
    "TNSRxcUxoT9xBG3de7PiJyTDYu7kskLqcpddxnEJAS6": ("TNSR", "tensor"),
    "KMNo3nJsBXfcpJTVhZcXLW7RmTwTt4GVFE7suUBo9sS": ("KMNO", "kamino"),
}


def http_json(url, payload=None, timeout=25):
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if COINGECKO_KEY and "coingecko" in url:
        headers["x-cg-demo-api-key"] = COINGECKO_KEY
    data = json.dumps(payload).encode() if payload is not None else None
    last_exc = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode())
        except Exception as exc:  # public RPC / API rate limits are transient
            last_exc = exc
            time.sleep(0.6 * (attempt + 1))
    raise last_exc


def rpc(method, params):
    out = http_json(SOLANA_RPC, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    if "error" in out:
        raise RuntimeError(f"Solana RPC {method}: {out['error']}")
    return out["result"]


def wallet_balances(address):
    lamports = rpc("getBalance", [address])["value"]
    holdings = [{"mint": "SOL", "symbol": "SOL", "coingecko_id": "solana",
                 "amount": lamports / 1e9}]
    for program in (TOKEN_PROGRAM, TOKEN_2022_PROGRAM):
        try:
            accounts = rpc("getTokenAccountsByOwner",
                           [address, {"programId": program}, {"encoding": "jsonParsed"}])["value"]
        except Exception:
            accounts = []
        for acc in accounts:
            info = acc["account"]["data"]["parsed"]["info"]
            amount = info["tokenAmount"]["uiAmount"] or 0
            if amount <= 0:
                continue
            mint = info["mint"]
            symbol, cg_id = MINT_MAP.get(mint, (mint[:4] + "…" + mint[-4:], None))
            existing = next((h for h in holdings if h["mint"] == mint), None)
            if existing:
                existing["amount"] += amount
            else:
                holdings.append({"mint": mint, "symbol": symbol,
                                 "coingecko_id": cg_id, "amount": amount})
    return holdings


def coingecko_markets(ids):
    query = urllib.parse.urlencode({
        "vs_currency": "usd", "ids": ",".join(sorted(set(ids))),
        "price_change_percentage": "24h,7d", "sparkline": "true",
    })
    rows = http_json(f"{COINGECKO}/coins/markets?{query}")
    return {row["id"]: row for row in rows}


def build_memo(address):
    started = time.time()
    holdings = wallet_balances(address)
    ids = [h["coingecko_id"] for h in holdings if h["coingecko_id"]]
    markets = coingecko_markets(ids) if ids else {}
    priced, unmapped = [], []
    for h in holdings:
        row = markets.get(h["coingecko_id"] or "")
        if row is None:
            unmapped.append(h)
            continue
        price = row["current_price"]
        value = h["amount"] * price
        pct24 = row.get("price_change_percentage_24h_in_currency") or 0.0
        # Dollar impact: value now minus value 24h ago at the same balance.
        impact24 = value - value / (1 + pct24 / 100) if pct24 != -100 else -value
        priced.append({**h, "price": price, "value": value, "pct24": pct24,
                       "pct7d": row.get("price_change_percentage_7d_in_currency"),
                       "impact24": impact24,
                       "market_cap_rank": row.get("market_cap_rank"),
                       "sparkline": (row.get("sparkline_in_7d") or {}).get("price", [])[-48:],
                       "source": f"https://www.coingecko.com/en/coins/{h['coingecko_id']}"})
    priced.sort(key=lambda x: -x["value"])
    total = sum(p["value"] for p in priced)
    total_impact = sum(p["impact24"] for p in priced)
    for p in priced:
        p["weight"] = p["value"] / total if total else 0
        p["impact_share"] = (p["impact24"] / total_impact) if total_impact else 0
    movers = sorted(priced, key=lambda x: -abs(x["impact24"]))
    flags = []
    if priced and priced[0]["weight"] >= 0.5:
        flags.append(f"Concentration: {priced[0]['symbol']} is {priced[0]['weight']*100:.0f}% of priced value.")
    stables = sum(p["value"] for p in priced if p["symbol"] in ("USDC", "USDT"))
    if total and stables / total < 0.05:
        flags.append(f"Stablecoin buffer is {stables/total*100:.1f}% of priced value — almost fully exposed to market moves.")
    if unmapped:
        flags.append(f"{len(unmapped)} token(s) not in the curated mint map — shown unpriced, never guessed.")
    direction = "gained" if total_impact >= 0 else "lost"
    headline = (f"This wallet {direction} ${abs(total_impact):,.2f} in 24h on ${total:,.2f} of priced holdings."
                if priced else "No priced holdings found for this wallet.")
    if movers and total_impact:
        top = movers[0]
        headline += (f" {top['symbol']} drove {abs(top['impact_share'])*100:.0f}% of that move "
                     f"(${top['impact24']:+,.2f} on a {top['pct24']:+.2f}% day).")
    return {"address": address, "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "total_value": total, "total_impact24": total_impact, "headline": headline,
            "holdings": priced, "unmapped": sorted(unmapped, key=lambda x: -x["amount"])[:12],
            "unmapped_count": len(unmapped), "flags": flags,
            "sources": {"balances": f"Solana public RPC getBalance + getTokenAccountsByOwner ({SOLANA_RPC})",
                        "prices": "CoinGecko public API /coins/markets (24h + 7d change, sparkline)"},
            "elapsed_ms": int((time.time() - started) * 1000)}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_json(self, obj, status=200):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/wallet":
            address = (urllib.parse.parse_qs(parsed.query).get("address") or [""])[0].strip()
            if not (32 <= len(address) <= 44):
                return self.send_json({"error": "Paste a valid Solana wallet address."}, 400)
            try:
                return self.send_json(build_memo(address))
            except Exception as exc:
                return self.send_json({"error": str(exc)}, 502)
        path = ROOT / "static" / ("index.html" if parsed.path == "/" else parsed.path.lstrip("/"))
        if path.is_file() and ROOT in path.resolve().parents:
            body = path.read_bytes()
            ctype = "text/html" if path.suffix == ".html" else "text/plain"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_json({"error": "not found"}, 404)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8787"))
    print(f"Long Tail Wallet Agent on http://localhost:{port}")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
