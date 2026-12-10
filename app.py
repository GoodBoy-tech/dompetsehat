#!/usr/bin/env python3
"""DompetSehat — Solana wallet digest in plain Indonesian.

Long Tail hackathon (CoinGecko x Superteam, Consumer Apps track).
Paste a Solana wallet address -> holdings priced by CoinGecko onchain
wallet data, 24h movers, PnL summary, and safety flags for tokens that
could not be valued (look-alike tokens) or carry risky token info.

Live mode needs COINGECKO_API_KEY (Analyst plan) in the environment.
Without a key the app serves clearly-labelled demo data so judges can
run it end to end from the README. The key is never committed.
"""
import json
import os
import re
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = "https://pro-api.coingecko.com/api/v3"
API_KEY = os.environ.get("COINGECKO_API_KEY", "").strip()
PORT = int(os.environ.get("PORT", "8080"))
SOLANA_ADDR = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")

MOCK_WALLET = {
    "address": "DEMO",
    "demo": True,
    "total_usd": 1284.52,
    "holdings": [
        {"symbol": "SOL", "name": "Solana", "balance": 8.42, "price_usd": 142.10,
         "value_usd": 1196.48, "change_24h": 3.8, "token_address": "11111111111111111111111111111111"},
        {"symbol": "USDC", "name": "USD Coin", "balance": 64.20, "price_usd": 1.00,
         "value_usd": 64.20, "change_24h": 0.0, "token_address": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"},
        {"symbol": "BONK", "name": "Bonk", "balance": 1250000, "price_usd": 0.000019,
         "value_usd": 23.84, "change_24h": -6.2, "token_address": "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263"},
        {"symbol": "SOL2", "name": "Solana (tiruan?)", "balance": 500, "price_usd": None,
         "value_usd": None, "change_24h": None, "token_address": "FakeAddr1111111111111111111111111111111111"},
    ],
    "pnl": {"realized_usd": 112.40, "unrealized_usd": -38.15},
}

MOCK_TOKEN = {
    "demo": True, "name": "Bonk", "symbol": "BONK", "gt_score": 82,
    "mint_authority": None, "freeze_authority": None, "holders": 812000,
    "liquidity_usd": 18400000, "verdict": "Umumnya aman: likuiditas besar, tidak ada mint/freeze authority.",
}


def cg_get(path):
    req = urllib.request.Request(BASE + path, headers={
        "x-cg-pro-api-key": API_KEY, "accept": "application/json",
        "user-agent": "DompetSehat/0.1 (Long Tail hackathon)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def _f(v):
    """CoinGecko onchain numbers arrive as strings; coerce to float/None."""
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def wallet_live(address):
    bal = cg_get(f"/onchain/wallets/{address}/balances?networks=solana")
    holdings, total = [], 0.0
    for item in (bal.get("data", {}).get("attributes", {}).get("balances", []) or []):
        value = _f(item.get("value_usd"))
        if value is not None:
            total += value
        holdings.append({
            "symbol": item.get("symbol") or "?", "name": item.get("name") or "",
            "balance": _f(item.get("balance")), "price_usd": _f(item.get("price_usd")),
            "value_usd": value,
            "change_24h": _f(item.get("h24_price_change_percentage")
                             if item.get("h24_price_change_percentage") is not None
                             else item.get("price_change_percentage_24h")),
            "token_address": item.get("address") or item.get("token_address") or ""})
    holdings.sort(key=lambda h: (h["value_usd"] is None, -(h["value_usd"] or 0)))
    pnl = {"realized_usd": None, "unrealized_usd": None}
    try:
        p = cg_get(f"/onchain/wallets/{address}/pnl?networks=solana")
        attrs = p.get("data", {}).get("attributes", {}) or {}
        pnl = {"realized_usd": _f(attrs.get("total_realized_pnl_usd")
                                  if attrs.get("total_realized_pnl_usd") is not None
                                  else attrs.get("realized_pnl_usd")),
               "unrealized_usd": _f(attrs.get("total_unrealized_pnl_usd")
                                    if attrs.get("total_unrealized_pnl_usd") is not None
                                    else attrs.get("unrealized_pnl_usd"))}
    except Exception:
        pass
    return {"address": address, "demo": False, "total_usd": round(total, 2),
            "holdings": holdings, "pnl": pnl}


def digest_id(w):
    """Plain-Indonesian weekly digest text, shareable as-is."""
    lines = []
    mode = " (data contoh/demo)" if w.get("demo") else ""
    lines.append(f"Ringkasan dompet Solana{mode}: total ±${w['total_usd']:,.2f}")
    priced = [h for h in w["holdings"] if h["value_usd"] is not None]
    if priced:
        top = max(priced, key=lambda h: h["value_usd"])
        lines.append(f"Terbesar: {top['symbol']} ${top['value_usd']:,.2f} "
                     f"({(top['change_24h'] or 0):+.1f}% 24 jam).")
        movers = [h for h in priced if h["change_24h"] is not None]
        if movers:
            best = max(movers, key=lambda h: h["change_24h"])
            worst = min(movers, key=lambda h: h["change_24h"])
            lines.append(f"Naik terbanyak: {best['symbol']} {best['change_24h']:+.1f}%. "
                         f"Turun terbanyak: {worst['symbol']} {worst['change_24h']:+.1f}%.")
    pnl = w.get("pnl") or {}
    if pnl.get("realized_usd") is not None:
        lines.append(f"PnL terealisasi ${pnl['realized_usd']:,.2f}, "
                     f"belum terealisasi ${pnl['unrealized_usd']:,.2f}.")
    unvalued = [h for h in w["holdings"] if h["value_usd"] is None]
    if unvalued:
        names = ", ".join(h["symbol"] for h in unvalued)
        lines.append(f"⚠️ {len(unvalued)} token tidak bisa dinilai ({names}) — "
                     "seringnya token tiruan/airdrop sampah. Jangan ditukar/diinteraksi sebelum cek alamat kontraknya.")
    lines.append("Data: CoinGecko API (onchain wallet balances + PnL, jaringan Solana).")
    return "\n".join(lines)


def _authority(v):
    """Token info reports "no" when no authority exists; an address = risky."""
    if v is None or (isinstance(v, str) and v.strip().lower() in ("", "no", "none")):
        return None
    return v


def token_live(address):
    info = cg_get(f"/onchain/networks/solana/tokens/{address}/info")
    a = info.get("data", {}).get("attributes", {}) or {}
    mint_auth = _authority(a.get("mint_authority"))
    freeze_auth = _authority(a.get("freeze_authority"))
    holders = a.get("holders")
    if isinstance(holders, dict):
        holders = holders.get("count")
    liquidity = _f(a.get("total_reserve_in_usd"))
    if liquidity is None:
        try:
            basic = cg_get(f"/onchain/networks/solana/tokens/{address}")
            liquidity = _f((basic.get("data", {}).get("attributes", {}) or {})
                           .get("total_reserve_in_usd"))
        except Exception:
            pass
    gt = _f(a.get("gt_score"))
    if a.get("is_honeypot") == "yes":
        verdict = "Bahaya: token ini terdeteksi honeypot — kemungkinan tidak bisa dijual kembali."
    elif mint_auth or freeze_auth:
        verdict = ("Hati-hati: masih ada mint/freeze authority — pemilik kontrak bisa mencetak atau membekukan token.")
    else:
        verdict = "Tidak ada mint/freeze authority terdeteksi."
    return {"demo": False, "name": a.get("name"), "symbol": a.get("symbol"),
            "gt_score": round(gt, 1) if gt is not None else None,
            "mint_authority": mint_auth, "freeze_authority": freeze_auth,
            "holders": holders, "liquidity_usd": liquidity, "verdict": verdict}


class H(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/":
            html = (Path(__file__).parent / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        if path.startswith("/api/wallet/"):
            addr = path[len("/api/wallet/"):]
            if not SOLANA_ADDR.match(addr):
                return self._json({"error": "Alamat Solana tidak valid."}, 400)
            try:
                w = wallet_live(addr) if API_KEY else {**MOCK_WALLET, "address": addr}
            except Exception as e:
                return self._json({"error": f"Gagal mengambil data CoinGecko: {e}"}, 502)
            w["digest"] = digest_id(w)
            return self._json(w)
        if path.startswith("/api/token/"):
            addr = path[len("/api/token/"):]
            if not SOLANA_ADDR.match(addr):
                return self._json({"error": "Alamat token Solana tidak valid."}, 400)
            try:
                t = token_live(addr) if API_KEY else MOCK_TOKEN
            except Exception as e:
                return self._json({"error": f"Gagal mengambil data CoinGecko: {e}"}, 502)
            return self._json(t)
        return self._json({"error": "not found"}, 404)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    mode = "LIVE (CoinGecko Analyst)" if API_KEY else "DEMO (tanpa kunci API)"
    print(f"DompetSehat jalan di http://localhost:{PORT} — mode {mode}")
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
