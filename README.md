# DompetSehat — Solana wallet digest (Long Tail hackathon)

Paste a Solana wallet address and get a plain-Indonesian digest: total value,
biggest holding, 24h movers, realized/unrealized PnL, and safety flags for
tokens CoinGecko could not value (often look-alike/airdrop tokens). A second
panel checks any Solana token before buying (GT Score, mint/freeze authority,
holders, liquidity) in plain language.

Built for the CoinGecko × Superteam **Long Tail** hackathon, Consumer Apps
track. It differs from the Builder Kit `consumer-wallet` recipe: instead of a
generic wallet interface, DompetSehat produces a shareable weekly digest plus
a pre-buy safety check, written for Indonesian everyday users.

## CoinGecko API use (core of the product)
- `GET /onchain/wallets/{address}/balances?networks=solana` — holdings priced
  by value (native SOL included; `null` value = unvalued/look-alike token,
  surfaced as a warning instead of hidden).
- `GET /onchain/wallets/{address}/pnl?networks=solana` — realized/unrealized PnL.
- `GET /onchain/networks/solana/tokens/{address}/info` — GT Score, mint/freeze
  authority, holders for the pre-buy check.
- `GET /onchain/networks/solana/tokens/{address}` — liquidity
  (`total_reserve_in_usd`) for the pre-buy check.
Base URL `https://pro-api.coingecko.com/api/v3`, header `x-cg-pro-api-key`.

## Solana use
All data is Solana onchain wallet/token data; the user pastes any Solana
address (no wallet connection or signing required — read-only and safe).

## Run it
No dependencies (Python 3 standard library only).

```bash
cp .env.example .env   # optional; demo mode works without a key
export COINGECKO_API_KEY=...   # Analyst key, never commit it
python3 app.py                  # http://localhost:8080
```

Without `COINGECKO_API_KEY` the app runs in clearly-labelled demo mode with
sample data, so the full flow can be judged end to end.

## Tests
```bash
python3 test_app.py
```

## Team
Solo build by GoodBoy-tech (X: @0xfine), built during the hackathon window
(1–15 Dec 2026).
