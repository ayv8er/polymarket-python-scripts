"""
Shared configuration: env vars, contract addresses, constants.
"""

import os
import sys
from dotenv import load_dotenv
from web3 import Web3

load_dotenv()

# ── Environment ────────────────────────────────────────────────────────

POLYGON_RPC = os.getenv("POLYGON_RPC_URL", "https://polygon-rpc.com")
PRIVATE_KEY = os.getenv("PRIVATE_KEY", "")
BUILDER_API_KEY = os.getenv("BUILDER_API_KEY", "")
BUILDER_SECRET = os.getenv("BUILDER_SECRET", "")
BUILDER_PASSPHRASE = os.getenv("BUILDER_PASSPHRASE", "")

RELAYER_URL = "https://relayer-v2.polymarket.com/"
CHAIN_ID = 137  # Polygon mainnet

# ── Contract addresses (Polygon mainnet) ───────────────────────────────

USDC_E = Web3.to_checksum_address("0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174")
CTF = Web3.to_checksum_address("0x4D97DCd97eC945f40cF65F87097ACe5EA0476045")
NEG_RISK_ADAPTER = Web3.to_checksum_address("0xd91E80cF2E7be2e162c6513ceD06f1dD0dA35296")
NEG_RISK_CTF_EXCHANGE = Web3.to_checksum_address("0xC5d563A36AE78145C45a50134d48A1215220f80a")
CTF_EXCHANGE = Web3.to_checksum_address("0x4bFb41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E")

MAX_UINT256 = 2**256 - 1

# ── Helpers ────────────────────────────────────────────────────────────


def fmt_usdc(raw: int) -> str:
    """Format raw USDC.e (6 decimals) to human-readable dollar string."""
    return f"${raw / 1e6:,.6f}"


def validate_env():
    """Check all required env vars are present. Exits if any missing."""
    missing = []
    if not PRIVATE_KEY:
        missing.append("PRIVATE_KEY")
    if not BUILDER_API_KEY:
        missing.append("BUILDER_API_KEY")
    if not BUILDER_SECRET:
        missing.append("BUILDER_SECRET")
    if not BUILDER_PASSPHRASE:
        missing.append("BUILDER_PASSPHRASE")
    if missing:
        print(f"ERROR: Missing env vars: {', '.join(missing)}")
        print("  cp .env.example .env  # then fill in all values")
        sys.exit(1)
