# SOL-DDM — Solana Token Due-Diligence Memo Agent

Long Tail hackathon entry (CoinGecko API x Solana, Superteam Earn). Zero-dependency Python agent that turns any CoinGecko coin id into a structured due-diligence memo:

1. **CoinGecko API** = single source of market truth (price, mcap, 24h volume, ATH drawdown, sentiment) **and** the address mapping layer (`platforms.solana` → SPL mint).
2. **Solana JSON-RPC** = on-chain verification (mint authority / freeze authority revoked? decimals, program owner).
3. Deterministic 6-check risk score → markdown memo in `memos/`.

## Run

```bash
python app.py bonk            # mint auto-resolved via CoinGecko platforms
python app.py <cg_id> <mint>  # manual mint override
```

## Why it matters

Long-tail Solana tokens are where most rugpulls live. Traders currently eyeball DexScreens manually. SOL-DDM compresses "is this mint revokable / is liquidity sane / is the drawdown survivable" into a reproducible memo in one command, with every number traceable to a public API response.

## Checks
- liquidity: 24h volume / market cap >= 5%
- developer activity (CoinGecko developer score)
- community sentiment >= 50% upvotes
- not near-total ATH collapse (> -95%)
- mint authority revoked (on-chain)
- freeze authority revoked (on-chain)

Licence: MIT. Built for the Long Tail hackathon — CoinGecko API role: market data + coin→mint mapping; Solana role: on-chain mint verification.
