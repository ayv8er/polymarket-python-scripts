"""
Gamma API helpers for fetching market data.
"""

import json
import requests


def fetch_neg_risk_markets(limit: int = 10) -> list[dict]:
    """
    Fetch active neg risk markets via the /events endpoint.

    The /markets endpoint doesn't reliably expose negRisk,
    so we fetch events and flatten their nested markets.
    """
    url = (
        "https://gamma-api.polymarket.com/events"
        "?closed=false&active=true"
        "&limit=50"
    )
    resp = requests.get(url)
    resp.raise_for_status()
    events = resp.json()

    markets = []
    for event in events:
        if event.get("negRisk") is not True:
            continue
        for m in event.get("markets", []):
            if m.get("negRisk") is True and m.get("active") is True and m.get("closed") is not True:
                m["_event_title"] = event.get("title", "")
                markets.append(m)
            if len(markets) >= limit:
                break
        if len(markets) >= limit:
            break
    return markets


def get_market_tokens(condition_id: str) -> dict:
    """
    Look up a market by conditionId. Returns question, conditionId,
    neg_risk flag, and {outcome: tokenId} mapping.
    """
    url = f"https://gamma-api.polymarket.com/markets?condition_ids={condition_id}"
    resp = requests.get(url)
    resp.raise_for_status()
    markets = resp.json()
    if not markets:
        raise ValueError(f"No market found for {condition_id}")
    m = markets[0]
    tokens = json.loads(m["clobTokenIds"]) if isinstance(m["clobTokenIds"], str) else m["clobTokenIds"]
    outcomes = json.loads(m["outcomes"]) if isinstance(m["outcomes"], str) else m["outcomes"]
    return {
        "question": m.get("question", ""),
        "condition_id": m["conditionId"],
        "neg_risk": m.get("negRisk") is True,
        "tokens": dict(zip(outcomes, tokens)),
    }
