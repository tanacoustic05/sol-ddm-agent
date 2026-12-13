#!/usr/bin/env python3
"""SOL-DDM: Solana Token Due-Diligence Memo agent (Long Tail hackathon, CoinGecko API x Solana).

Usage: python app.py <coingecko_id> [solana_mint]
Emits a markdown risk memo to memos/<id>.md + prints a summary JSON line.
Stdlib only.
"""
import json, os, sys, urllib.request, datetime

CG = "https://api.coingecko.com/api/v3"
RPC = "https://api.mainnet-beta.solana.com"


def get(url, body=None):
    req = urllib.request.Request(url, headers={"Accept": "application/json",
                                               "User-Agent": "sol-ddm/0.1"})
    if body is not None:
        req.add_header("Content-Type", "application/json")
        req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                     headers=req.headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def cg_coin(cid):
    u = (f"{CG}/coins/{cid}?localization=false&tickers=false&market_data=true"
         f"&community_data=true&developer_data=true&sparkline=false")
    return get(u)


def solana_mint(mint):
    body = {"jsonrpc": "2.0", "id": 1, "method": "getAccountInfo",
            "params": [mint, {"encoding": "jsonParsed"}]}
    try:
        v = get(RPC, body)["result"]["value"]
        if v is None:
            return {"onchain": "mint_not_found"}
        d = v["data"]["parsed"]["info"]
        return {
            "onchain": "ok",
            "mintAuthority": d.get("mintAuthority"),
            "freezeAuthority": d.get("freezeAuthority"),
            "supply": d.get("supply"),
            "decimals": d.get("decimals"),
            "program": v.get("owner"),
        }
    except Exception as e:
        return {"onchain": f"rpc_error:{type(e).__name__}"}


def score(cg, sol):
    checks, pts = [], 0
    md = cg.get("market_data", {})
    ath = md.get("ath_change_percentage", {}).get("usd")
    vol = md.get("total_volume", {}).get("usd") or 0
    mc = md.get("market_cap", {}).get("usd") or 0
    if mc and vol / mc >= 0.05:
        pts += 1; checks.append(("liquidity vol/mcap>=5%", True))
    else:
        checks.append(("liquidity vol/mcap>=5%", False))
    if cg.get("developer_data", {}).get("developer_score", 0) > 0:
        pts += 1; checks.append(("developer activity", True))
    else:
        checks.append(("developer activity", False))
    sentiment = cg.get("sentiment_votes_up_percentage")
    if sentiment is not None and sentiment >= 50:
        pts += 1; checks.append(("community sentiment>=50%", True))
    else:
        checks.append(("community sentiment>=50%", False))
    if ath is not None and ath > -95:
        pts += 1; checks.append(("not near-total ATH collapse", True))
    else:
        checks.append(("not near-total ATH collapse", False))
    if sol.get("onchain") == "ok":
        if sol.get("mintAuthority") is None:
            pts += 1; checks.append(("mint authority revoked", True))
        else:
            checks.append(("mint authority revoked", False))
        if sol.get("freezeAuthority") is None:
            pts += 1; checks.append(("freeze authority revoked", True))
        else:
            checks.append(("freeze authority revoked", False))
    else:
        checks.append(("onchain mint check", False))
    return pts, checks


def main():
    if len(sys.argv) < 2:
        print("usage: app.py <coingecko_id> [solana_mint]")
        return 1
    cid = sys.argv[1]
    mint = sys.argv[2] if len(sys.argv) > 2 else None
    cg = cg_coin(cid)
    if mint is None:
        mint = (cg.get("platforms") or {}).get("solana")  # CoinGecko = address mapping layer
    sol = solana_mint(mint) if mint else {"onchain": "no_solana_platform"}
    pts, checks = score(cg, sol)
    md = cg.get("market_data", {})
    price = (md.get("current_price") or {}).get("usd")
    mcap = (md.get("market_cap") or {}).get("usd")
    vol = (md.get("total_volume") or {}).get("usd")
    ath = (md.get("ath_change_percentage") or {}).get("usd")
    lines = [
        f"# Due-Diligence Memo: {cg.get('name')} ({cg.get('symbol','').upper()})",
        f"_generated {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')} by SOL-DDM agent_",
        "",
        "## Market (CoinGecko API)",
        f"- price USD: {price}",
        f"- market cap USD: {mcap}",
        f"- 24h volume USD: {vol}",
        f"- ATH change %: {ath}",
        f"- sentiment up %: {cg.get('sentiment_votes_up_percentage')}",
        "",
    ]
    if mint:
        lines += ["## Solana on-chain", f"- mint: `{mint}`"]
        for k in ("onchain", "mintAuthority", "freezeAuthority", "decimals", "program"):
            if k in sol:
                lines.append(f"- {k}: {sol[k]}")
        lines.append("")
    lines += ["## Checks"]
    for name, ok in checks:
        lines.append(f"- [{'PASS' if ok else 'FAIL'}] {name}")
    lines += ["", f"## Score: {pts}/{len(checks)}"]
    verdict = "LOW risk" if pts >= len(checks) - 1 else ("MEDIUM risk" if pts >= len(checks) // 2 else "HIGH risk")
    lines += [f"Verdict: {verdict}"]
    os.makedirs("memos", exist_ok=True)
    path = f"memos/{cid}.md"
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(json.dumps({"coin": cid, "score": pts, "checks": len(checks),
                      "verdict": verdict, "memo": path, "mint_checked": bool(mint)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
