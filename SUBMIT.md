# Superteam Earn submission — Long Tail: AI Agents with CoinGecko Data

Deadline: 15 Dec 2026 23:59 UTC = 16 Dec 2026 06:59 WIB.

## Title
Long Tail Wallet Agent — what moved your Solana wallet today, in dollars, with receipts

## One-liner
Paste any Solana wallet; the agent reads live balances from Solana RPC, prices
them with CoinGecko, and writes the exposure memo: 24h dollar gain/loss, the
holding that drove it, concentration risk, every number linked to its source.

## Description (paste)
Long Tail Wallet Agent answers one question for Solana holders: what moved my
wallet today, by how many dollars, and where is my risk?

Paste a wallet address. The agent reads live SOL and SPL balances (Token and
Token-2022) from Solana public RPC, prices every mapped holding through the
CoinGecko API (`/coins/markets`, 24h/7d change + sparkline), and produces a
decision-ready memo: a headline with the total 24h dollar move and the single
holding that drove it, a per-holding table (balance, price, weight, dollar
impact, 7d sparkline, CoinGecko source link), and risk flags for single-token
concentration and stablecoin buffer. Unmapped tokens are shown unpriced — the
agent never guesses a price. It explains what moved the wallet; it does not
claim to know why the market moved.

Runs with one command and no API key: `python3 server.py`. Read-only; it never
asks for a private key and cannot move funds.

## Links
- Repo: https://github.com/dikokun/long-tail-wallet-agent
- Demo video (30s): https://github.com/dikokun/long-tail-wallet-agent/raw/master/demo.mp4
- Live app / demo: run from README (`python3 server.py`, then "Try a demo wallet")
- Track: Long Tail — AI Agents with CoinGecko Data
