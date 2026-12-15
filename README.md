# Long Tail Wallet Agent

**What moved your Solana wallet today — in dollars, with receipts?**

Paste any Solana wallet. The agent reads live SOL + SPL balances from Solana
public RPC, prices every mapped holding with the CoinGecko API, and writes a
decision-ready exposure memo:

- Headline: total 24h gain/loss in dollars, and which single holding drove it.
- Per holding: balance, CoinGecko price, 24h/7d change, 7d sparkline, wallet
  weight, and dollar impact (`value now − value 24h ago` at the same balance).
- Risk flags: single-token concentration, stablecoin buffer, unmapped tokens.
- Every price links back to its CoinGecko coin page. Unmapped mints are shown
  unpriced — the agent never guesses a price.

Built for the CoinGecko **Long Tail** hackathon, AI Agents track (Superteam Earn).

## Run it (one command, no API key)

```bash
python3 server.py
# open http://localhost:8787 and click "Try a demo wallet"
```

Python 3 standard library only. Optional environment (see `.env.example`):
`COINGECKO_API_KEY` raises CoinGecko rate limits; `SOLANA_RPC` swaps the RPC.

## How CoinGecko API is used

- `GET /coins/markets` with `price_change_percentage=24h,7d` and `sparkline=true`
  prices all mapped holdings in one call and supplies the 24h change behind
  every impact figure, plus 7d sparklines rendered in the UI.
- A curated mint → CoinGecko ID map (USDC, USDT, JUP, BONK, WIF, PYTH, JTO,
  RAY, ORCA, mSOL, bSOL, POPCAT, MEW, HNT, RENDER, W, TNSR, KMNO) keeps
  pricing honest: anything outside the map is labelled unpriced.
- Data attributed in the UI footer and per-row source links, per CoinGecko's
  attribution guide.

## How Solana is used

- `getBalance` and `getTokenAccountsByOwner` (both Token and Token-2022
  programs, `jsonParsed`) against Solana mainnet public RPC read the wallet's
  real SOL and SPL balances, aggregated per mint.
- The agent is read-only: it never asks for a private key and cannot move funds.

## Demo

1. Click **Try a demo wallet** — a live mainnet wallet loads.
2. Read the headline: total 24h move and the holding that drove it.
3. Scan the table: weight bars show concentration; impact column shows dollars.
4. Click any **CoinGecko ↗** link to verify the price behind a row.

## Limits, stated plainly

- Impact assumes the same balance 24h ago; deposits/withdrawals inside the
  window are not reconstructed.
- The agent explains *what* moved the wallet. It does not claim to know *why*
  the market moved.
