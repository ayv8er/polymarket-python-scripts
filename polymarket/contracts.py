"""
ABI definitions, contract instances for encoding, and transaction builders.
"""

from web3 import Web3
from py_builder_relayer_client.models import SafeTransaction, OperationType

from .config import (
    USDC_E, CTF, NEG_RISK_ADAPTER, NEG_RISK_CTF_EXCHANGE, CTF_EXCHANGE,
    MAX_UINT256,
)

# ── Web3 instance for ABI encoding only (no RPC) ──────────────────────

_w3 = Web3()

# ── Contract instances for calldata encoding ───────────────────────────

usdc_contract = _w3.eth.contract(address=USDC_E, abi=[
    {
        "name": "approve",
        "type": "function",
        "inputs": [
            {"name": "spender", "type": "address"},
            {"name": "amount", "type": "uint256"},
        ],
        "outputs": [{"type": "bool"}],
    },
])

ctf_contract = _w3.eth.contract(address=CTF, abi=[
    {
        "name": "setApprovalForAll",
        "type": "function",
        "inputs": [
            {"name": "operator", "type": "address"},
            {"name": "approved", "type": "bool"},
        ],
        "outputs": [],
    },
])

adapter_contract = _w3.eth.contract(address=NEG_RISK_ADAPTER, abi=[
    {
        "name": "splitPosition",
        "type": "function",
        "inputs": [
            {"name": "conditionId", "type": "bytes32"},
            {"name": "amount", "type": "uint256"},
        ],
        "outputs": [],
    },
    {
        "name": "mergePositions",
        "type": "function",
        "inputs": [
            {"name": "conditionId", "type": "bytes32"},
            {"name": "amount", "type": "uint256"},
        ],
        "outputs": [],
    },
    {
        "name": "redeemPositions",
        "type": "function",
        "inputs": [
            {"name": "conditionId", "type": "bytes32"},
            {"name": "amounts", "type": "uint256[]"},
        ],
        "outputs": [],
    },
])

# ── Read-only ABIs (for balance/allowance checks via RPC) ─────────────

ERC20_BALANCE_ABI = [
    {
        "name": "balanceOf",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "account", "type": "address"}],
        "outputs": [{"name": "", "type": "uint256"}],
    },
    {
        "name": "allowance",
        "type": "function",
        "stateMutability": "view",
        "inputs": [
            {"name": "owner", "type": "address"},
            {"name": "spender", "type": "address"},
        ],
        "outputs": [{"name": "", "type": "uint256"}],
    },
]

ERC1155_BALANCE_ABI = [
    {
        "name": "balanceOf",
        "type": "function",
        "stateMutability": "view",
        "inputs": [
            {"name": "account", "type": "address"},
            {"name": "id", "type": "uint256"},
        ],
        "outputs": [{"name": "", "type": "uint256"}],
    },
    {
        "name": "isApprovedForAll",
        "type": "function",
        "stateMutability": "view",
        "inputs": [
            {"name": "account", "type": "address"},
            {"name": "operator", "type": "address"},
        ],
        "outputs": [{"name": "", "type": "bool"}],
    },
]


# ── Transaction builders ──────────────────────────────────────────────


def build_all_approval_txs() -> list[SafeTransaction]:
    """
    Build 7 approval transactions for Polymarket trading:
      4x USDC.e approve  → CTF, NegRiskAdapter, CTF Exchange, NegRisk CTF Exchange
      3x ERC-1155 setApprovalForAll → CTF Exchange, NegRisk CTF Exchange, NegRiskAdapter
    """
    txs = []

    for spender in [CTF, NEG_RISK_ADAPTER, CTF_EXCHANGE, NEG_RISK_CTF_EXCHANGE]:
        txs.append(SafeTransaction(
            to=USDC_E,
            operation=OperationType.Call,
            data=usdc_contract.encode_abi(
                abi_element_identifier="approve",
                args=[spender, MAX_UINT256],
            ),
            value="0",
        ))

    for operator in [CTF_EXCHANGE, NEG_RISK_CTF_EXCHANGE, NEG_RISK_ADAPTER]:
        txs.append(SafeTransaction(
            to=CTF,
            operation=OperationType.Call,
            data=ctf_contract.encode_abi(
                abi_element_identifier="setApprovalForAll",
                args=[operator, True],
            ),
            value="0",
        ))

    return txs


def build_split_tx(condition_id: str, amount_raw: int) -> SafeTransaction:
    """Build NegRiskAdapter.splitPosition(conditionId, amount) tx."""
    return SafeTransaction(
        to=NEG_RISK_ADAPTER,
        operation=OperationType.Call,
        data=adapter_contract.encode_abi(
            abi_element_identifier="splitPosition",
            args=[bytes.fromhex(condition_id[2:]), amount_raw],
        ),
        value="0",
    )


def build_merge_tx(condition_id: str, amount_raw: int) -> SafeTransaction:
    """Build NegRiskAdapter.mergePositions(conditionId, amount) tx."""
    return SafeTransaction(
        to=NEG_RISK_ADAPTER,
        operation=OperationType.Call,
        data=adapter_contract.encode_abi(
            abi_element_identifier="mergePositions",
            args=[bytes.fromhex(condition_id[2:]), amount_raw],
        ),
        value="0",
    )


def build_redeem_tx(condition_id: str, amounts: list[int]) -> SafeTransaction:
    """
    Build NegRiskAdapter.redeemPositions(conditionId, amounts[]) tx.

    For neg risk markets, redemption MUST go through NegRiskAdapter,
    NOT the CTF contract directly.

    Args:
        condition_id: 0x-prefixed conditionId hex
        amounts: Token amounts per outcome. e.g. [5_000_000, 0] for 5 USDC YES, 0 NO.
    """
    return SafeTransaction(
        to=NEG_RISK_ADAPTER,
        operation=OperationType.Call,
        data=adapter_contract.encode_abi(
            abi_element_identifier="redeemPositions",
            args=[bytes.fromhex(condition_id[2:]), amounts],
        ),
        value="0",
    )
