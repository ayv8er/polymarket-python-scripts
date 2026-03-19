"""
Redeem resolved neg risk positions back to USDC.e.
Executes through your Safe wallet via the Polymarket relay (gasless).

Usage:
    python3 redeem.py                                          # interactive
    python3 redeem.py --condition-id 0xabc123...               # specific market
    python3 redeem.py --condition-id 0xabc123... --no-confirm  # skip prompts
"""

import sys
import argparse
from polymarket.config import validate_env, fmt_usdc, POLYGON_RPC
from polymarket.contracts import build_redeem_tx
from polymarket.market import get_market_tokens
from polymarket.client import create_relay_client, create_rpc, get_eoa_address, relay_execute


def main():
    parser = argparse.ArgumentParser(description="Redeem resolved neg risk positions")
    parser.add_argument("--condition-id", type=str, help="conditionId of the resolved market (0x-prefixed)")
    parser.add_argument("--no-confirm", action="store_true", help="Skip confirmation prompts")
    args = parser.parse_args()

    validate_env()

    # ── Init ───────────────────────────────────────────────────────────
    client = create_relay_client()
    rpc, usdc_rpc, ctf_rpc = create_rpc()

    safe_address = client.get_expected_safe()
    eoa_address = get_eoa_address()

    print(f"\n{'='*60}")
    print(f"  Polymarket Neg Risk — Redeem")
    print(f"  (via py-builder-relayer-client → Safe wallet)")
    print(f"{'='*60}")
    print(f"  RPC:      {POLYGON_RPC}")
    print(f"  EOA:      {eoa_address}")
    print(f"  Safe:     {safe_address}")

    usdc_before = usdc_rpc.functions.balanceOf(safe_address).call()
    print(f"  USDC.e:   {fmt_usdc(usdc_before)} (in Safe)")

    # ── Get condition ID ───────────────────────────────────────────────
    condition_id = args.condition_id
    if not condition_id:
        condition_id = input("\n  Enter conditionId (0x...): ").strip()
    if not condition_id or not condition_id.startswith("0x"):
        print("  Invalid conditionId. Must be 0x-prefixed hex.")
        sys.exit(1)

    # ── Look up market ─────────────────────────────────────────────────
    print(f"\n── Looking up market ──")
    try:
        market_info = get_market_tokens(condition_id)
    except ValueError as e:
        print(f"  ✗ {e}")
        sys.exit(1)

    print(f"  Question:     {market_info['question'][:70]}")
    print(f"  condition_id: {condition_id}")
    print(f"  neg_risk:     {market_info['neg_risk']}")

    if not market_info["neg_risk"]:
        print(f"\n  ⚠ This market is NOT neg risk.")
        print(f"  This script uses NegRiskAdapter for redemption.")
        print(f"  For regular markets, redeem through the CTF contract instead.")
        sys.exit(1)

    # ── Check outcome token balances ───────────────────────────────────
    print(f"\n── Outcome token balances in Safe ──")
    amounts = []
    for outcome, token_id in market_info["tokens"].items():
        bal = ctf_rpc.functions.balanceOf(safe_address, int(token_id)).call()
        amounts.append(bal)
        status = f"{bal} raw units" if bal > 0 else "0 (none held)"
        print(f"  {outcome}: {status}")

    if all(a == 0 for a in amounts):
        print(f"\n  ✗ No outcome tokens to redeem for this condition.")
        sys.exit(0)

    # ── Confirm ────────────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print(f"  REDEEM via NegRiskAdapter.redeemPositions()")
    print(f"  condition: {condition_id[:20]}...{condition_id[-8:]}")
    print(f"  amounts:   {amounts}")
    print(f"{'='*60}")
    print(f"\n  NOTE: This will only succeed if the condition is resolved.")
    print(f"  If the oracle hasn't reported yet, the tx will revert.")

    if not args.no_confirm:
        confirm = input("\n  Proceed with redemption? [y/N]: ").strip().lower()
        if confirm != "y":
            print("  Aborted.")
            sys.exit(0)

    # ── Execute ────────────────────────────────────────────────────────
    redeem_tx = build_redeem_tx(condition_id, amounts)
    tx_hash = relay_execute(
        client, [redeem_tx],
        "Redeem resolved neg risk position",
    )

    # ── Verify ─────────────────────────────────────────────────────────
    print(f"\n── Post-redeem balances (Safe) ──")
    usdc_after = usdc_rpc.functions.balanceOf(safe_address).call()
    print(f"  USDC.e: {fmt_usdc(usdc_after)}  (was {fmt_usdc(usdc_before)})")
    for outcome, token_id in market_info["tokens"].items():
        bal = ctf_rpc.functions.balanceOf(safe_address, int(token_id)).call()
        print(f"  {outcome}: {bal} raw units")

    usdc_gained = usdc_after - usdc_before
    print(f"\n  ✓ Redeemed! Gained {fmt_usdc(usdc_gained)} USDC.e")
    print(f"    https://polygonscan.com/tx/{tx_hash}")
    print()


if __name__ == "__main__":
    main()
