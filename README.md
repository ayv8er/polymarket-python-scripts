# Polymarket Python Demo — Neg Risk Split / Merge / Redeem

Python scripts for interacting with Polymarket neg risk markets through a Safe wallet via the builder relay client (gasless).

Demonstrates the correct approach for neg risk markets: all CTF operations (split, merge, redeem) go through the **NegRiskAdapter** contract, NOT the CTF contract directly. Using the CTF contract gives raw unwrapped tokens that the CLOB API / positions endpoint won't recognize.

## Prerequisites

- Python 3.10+
- A Polymarket account with:
  - An EOA private key that has a Safe wallet deployed
  - Builder API credentials from [polymarket.com/settings?tab=builder](https://polymarket.com/settings?tab=builder)
  - USDC.e in the Safe wallet (for split/merge testing)

## Setup

```bash
git clone <repo>
cd python-demo

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env with your credentials
```

### `.env` format

```
PRIVATE_KEY=your_eoa_private_key
POLYGON_RPC_URL=https://polygon-rpc.com
BUILDER_API_KEY=your_builder_api_key
BUILDER_SECRET=your_builder_secret
BUILDER_PASSPHRASE=your_builder_passphrase
```

## Scripts

### `split_merge.py` — Split & Merge round-trip

Interactive script that splits USDC.e into YES/NO outcome tokens on a neg risk market, then merges them back. Proves the full round-trip works with zero loss.

```bash
python3 split_merge.py
```

What it does:
1. Connects to your Safe via the relay client
2. Checks USDC.e balance and token approvals (sets all 7 if missing)
3. Lists active neg risk markets — you pick one
4. Splits your chosen amount into YES + NO tokens via `NegRiskAdapter.splitPosition()`
5. Merges them back via `NegRiskAdapter.mergePositions()`
6. Prints before/after balances and polygonscan links

### `redeem.py` — Redeem resolved positions

Redeems outcome tokens back to USDC.e after a neg risk market resolves.

```bash
# Interactive — prompts for conditionId
python3 redeem.py

# Provide conditionId directly
python3 redeem.py --condition-id 0xabc123...

# Non-interactive (for scripting)
python3 redeem.py --condition-id 0xabc123... --no-confirm
```

## Project structure

```
polymarket/           Shared module
  config.py           Env vars, contract addresses, constants
  contracts.py        ABIs, SafeTransaction builders (split, merge, redeem, approvals)
  market.py           Gamma API helpers (fetch neg risk markets, token lookups)
  client.py           Relay client init, RPC setup, execute+wait wrapper
split_merge.py        Executable: interactive split → merge
redeem.py             Executable: redeem resolved positions
```

## Key contracts (Polygon mainnet)

| Contract | Address | Used for |
|----------|---------|----------|
| USDC.e | `0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174` | Collateral |
| CTF | `0x4D97DCd97eC945f40cF65F87097ACe5EA0476045` | Conditional tokens (regular markets) |
| NegRiskAdapter | `0xd91E80cF2E7be2e162c6513ceD06f1dD0dA35296` | Split/merge/redeem for neg risk markets |
| CTF Exchange | `0x4bFb41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E` | Order book (regular) |
| NegRisk CTF Exchange | `0xC5d563A36AE78145C45a50134d48A1215220f80a` | Order book (neg risk) |

## Common mistakes

**Using CTF contract for neg risk markets** — This gives raw unwrapped tokens. The `/positions` API won't recognize them. Always use NegRiskAdapter for neg risk markets.

**Recovery if you split through the wrong contract** — Merge on the CTF contract to get USDC.e back, then re-split through NegRiskAdapter.
