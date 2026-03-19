"""
Relay client initialization, RPC setup, and execute wrapper.
"""

import sys
from web3 import Web3

from py_builder_relayer_client.client import RelayClient
from py_builder_relayer_client.models import SafeTransaction
from py_builder_signing_sdk.config import BuilderConfig, BuilderApiKeyCreds

from .config import (
    POLYGON_RPC, PRIVATE_KEY, BUILDER_API_KEY, BUILDER_SECRET, BUILDER_PASSPHRASE,
    RELAYER_URL, CHAIN_ID, USDC_E, CTF,
)
from .contracts import ERC20_BALANCE_ABI, ERC1155_BALANCE_ABI


def create_relay_client() -> RelayClient:
    """Create and return an authenticated RelayClient."""
    builder_config = BuilderConfig(
        local_builder_creds=BuilderApiKeyCreds(
            key=BUILDER_API_KEY,
            secret=BUILDER_SECRET,
            passphrase=BUILDER_PASSPHRASE,
        )
    )
    return RelayClient(
        relayer_url=RELAYER_URL,
        chain_id=CHAIN_ID,
        private_key=PRIVATE_KEY,
        builder_config=builder_config,
    )


def create_rpc():
    """
    Create RPC connection and return (rpc, usdc_contract, ctf_contract).
    Exits if connection fails.
    """
    rpc = Web3(Web3.HTTPProvider(POLYGON_RPC))
    if not rpc.is_connected():
        print(f"\n✗ Cannot connect to {POLYGON_RPC}")
        sys.exit(1)

    usdc_rpc = rpc.eth.contract(address=USDC_E, abi=ERC20_BALANCE_ABI)
    ctf_rpc = rpc.eth.contract(address=CTF, abi=ERC1155_BALANCE_ABI)
    return rpc, usdc_rpc, ctf_rpc


def get_eoa_address() -> str:
    """Derive EOA address from PRIVATE_KEY."""
    return Web3().eth.account.from_key(PRIVATE_KEY).address


def relay_execute(
    client: RelayClient,
    txs: list[SafeTransaction],
    metadata: str,
) -> str:
    """
    Submit transactions via relay, wait for mining, return tx hash.
    Exits on failure.
    """
    print(f"  Submitting to relay...")
    resp = client.execute(txs, metadata)
    print(f"  Relay tx id: {resp.transaction_id}")
    print(f"  Waiting for mining...", end="", flush=True)
    result = resp.wait()
    if result is None:
        print(f" FAILED ✗")
        print(f"  Transaction failed on-chain.")
        sys.exit(1)
    print(f" confirmed ✓")
    print(f"  tx hash: {resp.transaction_hash}")
    return resp.transaction_hash
