"""
Split USDC.e → YES/NO tokens → Merge back on a neg risk market.
Executes through your Safe wallet via the Polymarket relay (gasless).

Usage:
    python3 split_merge.py
"""

import sys
from polymarket.config import validate_env, fmt_usdc, POLYGON_RPC, NEG_RISK_ADAPTER
from polymarket.contracts import (
    build_all_approval_txs, build_split_tx, build_merge_tx,
)
from polymarket.market import fetch_neg_risk_markets, get_market_tokens
from polymarket.client import create_relay_client, create_rpc, get_eoa_address, relay_execute


def main():
    validate_env()

    # ── Init ───────────────────────────────────────────────────────────
    client = create_relay_client()
    rpc, usdc_rpc, ctf_rpc = create_rpc()

    safe_address = client.get_expected_safe()
    eoa_address = get_eoa_address()

    print(f"\n{'='*60}")
    print(f"  Polymarket Neg Risk — Split & Merge")
    print(f"  (via py-builder-relayer-client → Safe wallet)")
    print(f"{'='*60}")
    print(f"  RPC:      {POLYGON_RPC}")
    print(f"  EOA:      {eoa_address}")
    print(f"  Safe:     {safe_address}")

    # ── Balances ───────────────────────────────────────────────────────
    usdc_bal = usdc_rpc.functions.balanceOf(safe_address).call()
    print(f"  USDC.e:   {fmt_usdc(usdc_bal)} (in Safe)")

    if usdc_bal == 0:
        print("\n✗ No USDC.e in Safe wallet — nothing to split. Exiting.")
        sys.exit(1)

    # ── Approvals ──────────────────────────────────────────────────────
    print(f"\n── Checking Safe approvals ──")

    usdc_allowance = usdc_rpc.functions.allowance(safe_address, NEG_RISK_ADAPTER).call()
    erc1155_approved = ctf_rpc.functions.isApprovedForAll(safe_address, NEG_RISK_ADAPTER).call()
    needs_approvals = usdc_allowance < usdc_bal or not erc1155_approved

    print(f"  USDC.e → NegRiskAdapter:  {fmt_usdc(usdc_allowance)}  {'✓' if usdc_allowance >= usdc_bal else '✗'}")
    print(f"  ERC-1155 → NegRiskAdapter: {erc1155_approved}  {'✓' if erc1155_approved else '✗'}")

    if needs_approvals:
        print(f"\n  Approvals missing. Will send all 7 approvals via relay client.")
        print(f"  (4x USDC.e approve + 3x ERC-1155 setApprovalForAll)")
        confirm = input("  Send approval batch now? [y/N]: ").strip().lower()
        if confirm != "y":
            print("  Cannot proceed without approvals. Exiting.")
            sys.exit(1)

        print(f"\n  Sending 7 approval transactions (batched via Safe multiSend)...")
        relay_execute(client, build_all_approval_txs(), "Batch approve all Polymarket contracts")
        print(f"  ✓ All 7 approvals set!")
    else:
        print(f"\n  ✓ Approvals already in place.")

    # ── Market selection ───────────────────────────────────────────────
    print(f"\n── Fetching active neg risk markets ──")
    markets = fetch_neg_risk_markets(limit=15)
    if not markets:
        print("  No active neg risk markets found!")
        sys.exit(1)

    print(f"  Found {len(markets)} neg risk markets:\n")
    for i, m in enumerate(markets):
        question = m.get("question", "???")
        event = m.get("_event_title", "")
        cid = m.get("conditionId", "???")
        q_display = question[:55] + "..." if len(question) > 58 else question
        print(f"  [{i:2d}] [NEG_RISK] {q_display}")
        if event:
            print(f"       event: {event[:50]}")
        print(f"       condition: {cid[:16]}...{cid[-8:]}")

    print()
    choice = input("Pick a market [0]: ").strip()
    idx = int(choice) if choice else 0
    if idx < 0 or idx >= len(markets):
        print("Invalid choice")
        sys.exit(1)

    condition_id = markets[idx]["conditionId"]
    market_info = get_market_tokens(condition_id)

    if not market_info["neg_risk"]:
        print(f"\n✗ Market is NOT neg risk. Exiting.")
        sys.exit(1)

    print(f"\n  Selected: {market_info['question'][:80]}")
    print(f"  condition_id: {condition_id}")
    print(f"  neg_risk: True ✓")
    print(f"  tokens:")
    for outcome, token_id in market_info["tokens"].items():
        bal = ctf_rpc.functions.balanceOf(safe_address, int(token_id)).call()
        print(f"    {outcome}: {token_id[:16]}...{token_id[-8:]}  (balance: {bal})")

    # ── Amount ─────────────────────────────────────────────────────────
    max_usdc = usdc_bal / 1e6
    print(f"\n  Safe USDC.e balance: {fmt_usdc(usdc_bal)}")
    amount_str = input(f"  Amount to split in USD (max {max_usdc:.2f}) [1.00]: ").strip()
    amount = float(amount_str) if amount_str else 1.00
    amount_raw = int(amount * 1e6)

    if amount_raw > usdc_bal:
        print(f"  Insufficient balance!")
        sys.exit(1)
    if amount_raw <= 0:
        print("  Amount must be positive")
        sys.exit(1)

    # ── Split ──────────────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print(f"  STEP 1: SPLIT {fmt_usdc(amount_raw)} → YES + NO tokens")
    print(f"  via relay → Safe → NegRiskAdapter.splitPosition()")
    print(f"{'='*60}")

    confirm = input("  Proceed? [y/N]: ").strip().lower()
    if confirm != "y":
        print("  Aborted.")
        sys.exit(0)

    split_hash = relay_execute(
        client, [build_split_tx(condition_id, amount_raw)],
        "Split USDC.e into outcome tokens",
    )

    print(f"\n── Post-split balances (Safe) ──")
    usdc_after_split = usdc_rpc.functions.balanceOf(safe_address).call()
    print(f"  USDC.e: {fmt_usdc(usdc_after_split)}  (was {fmt_usdc(usdc_bal)})")
    for outcome, token_id in market_info["tokens"].items():
        bal = ctf_rpc.functions.balanceOf(safe_address, int(token_id)).call()
        print(f"  {outcome}: {bal} raw units")
    print(f"\n  ✓ Split complete!")
    print(f"    https://polygonscan.com/tx/{split_hash}")

    # ── Merge ──────────────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print(f"  STEP 2: MERGE YES + NO → {fmt_usdc(amount_raw)} USDC.e")
    print(f"  via relay → Safe → NegRiskAdapter.mergePositions()")
    print(f"{'='*60}")

    confirm = input("  Proceed with merge? [y/N]: ").strip().lower()
    if confirm != "y":
        print("  Skipped merge. Your outcome tokens remain split in Safe.")
        sys.exit(0)

    merge_hash = relay_execute(
        client, [build_merge_tx(condition_id, amount_raw)],
        "Merge outcome tokens back to USDC.e",
    )

    print(f"\n── Post-merge balances (Safe) ──")
    usdc_after_merge = usdc_rpc.functions.balanceOf(safe_address).call()
    print(f"  USDC.e: {fmt_usdc(usdc_after_merge)}  (started with {fmt_usdc(usdc_bal)})")
    for outcome, token_id in market_info["tokens"].items():
        bal = ctf_rpc.functions.balanceOf(safe_address, int(token_id)).call()
        print(f"  {outcome}: {bal} raw units")
    print(f"\n  ✓ Merge complete!")
    print(f"    https://polygonscan.com/tx/{merge_hash}")

    # ── Summary ────────────────────────────────────────────────────────
    usdc_diff = usdc_after_merge - usdc_bal
    print(f"\n{'='*60}")
    print(f"  SUMMARY")
    print(f"{'='*60}")
    print(f"  Starting USDC.e:  {fmt_usdc(usdc_bal)}")
    print(f"  After split:      {fmt_usdc(usdc_after_split)}")
    print(f"  After merge:      {fmt_usdc(usdc_after_merge)}")
    print(f"  Net change:       {fmt_usdc(usdc_diff)}")
    if usdc_diff == 0:
        print(f"  ✓ Perfect round-trip — no USDC.e lost (gasless!)")
    else:
        print(f"  ⚠ Difference of {fmt_usdc(abs(usdc_diff))}")
    print()


if __name__ == "__main__":
    main()
