#!/usr/bin/env python3
"""Offline preflight validation for the IndexLab Sepolia metadata package.

This checks key fields against the public Uniswap Token Lists structure and
cross-checks all project/deployment files. It is not a substitute for running
the latest official JSON Schema validator before publishing.
"""
from __future__ import annotations
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_ADDRESS = "0x436016dB2aD9671f292Eb6E6a251AD353bF95c24"
EXPECTED_DEPLOYER = "0x017cF0d4D690DC99E68C29EE741de6BA9de12354"
EXPECTED_TX = "0x07e9e41cf97e4a28726f6a64a83e421bbefadcf173e85d39b9b84f7a975ec291"
EXPECTED_SUPPLY = "1000000000000000000000000"

def load(rel: str):
    with (ROOT / rel).open(encoding="utf-8") as f:
        return json.load(f)

def require(condition: bool, message: str):
    if not condition:
        raise AssertionError(message)

try:
    tokenlist = load("metadata/tokenlist-sepolia.json")
    info = load("metadata/project-info.json")
    deployment = load("metadata/deployment-record.json")

    # Token List top-level structure and required token fields.
    require(set(("name", "timestamp", "version", "tokens")).issubset(tokenlist),
            "Token List is missing a required top-level field")
    require(tokenlist["name"] == "IndexLab Pilot Token List", "Unexpected list name")
    require(re.fullmatch(r"\d{4}-\d\d-\d\dT.*(?:Z|[+-]\d\d:\d\d)", tokenlist["timestamp"]) is not None,
            "timestamp must be ISO 8601 with timezone")
    v = tokenlist["version"]
    require(all(isinstance(v.get(k), int) and v[k] >= 0 for k in ("major", "minor", "patch")),
            "Invalid semantic list version")
    require(len(tokenlist["tokens"]) == 1, "Expected exactly one pilot token")
    token = tokenlist["tokens"][0]
    require(set(("chainId", "address", "decimals", "name", "symbol")).issubset(token),
            "Token object is missing a required field")
    require(token["chainId"] == 11155111, "Wrong chainId; expected Sepolia 11155111")
    require(token["address"] == EXPECTED_ADDRESS, "Token list address differs from verified deployment")
    require(re.fullmatch(r"0x[0-9a-fA-F]{40}", token["address"]) is not None, "Malformed address")
    require(token["name"] == "IndexLab Pilot Token", "Unexpected token name")
    require(token["symbol"] == "ILPT", "Unexpected token symbol")
    require(token["decimals"] == 18, "Unexpected decimals")
    require("logoURI" not in token, "Do not publish a placeholder or local file path as logoURI")

    # Cross-file consistency.
    require(info["network"]["chainId"] == token["chainId"], "project-info chainId mismatch")
    require(info["contract"]["address"] == token["address"], "project-info address mismatch")
    require(info["contract"]["standard"] == "ERC-20", "Unexpected token standard")
    require(info["contract"]["decimals"] == token["decimals"], "project-info decimals mismatch")
    require(info["contract"]["totalSupplyBaseUnits"] == EXPECTED_SUPPLY, "project-info supply mismatch")
    require(deployment["chainId"] == token["chainId"], "deployment chainId mismatch")
    require(deployment["contractAddress"] == token["address"], "deployment address mismatch")
    require(deployment["deployerAddress"] == EXPECTED_DEPLOYER, "deployer address mismatch")
    require(deployment["deploymentTransaction"] == EXPECTED_TX, "deployment tx mismatch")
    require(str(deployment["deploymentBlock"]) == "12360206", "deployment block mismatch")

    for rel in ("assets/ilpt-logo-64.png", "assets/ilpt-logo.svg"):
        require((ROOT / rel).is_file(), f"Missing asset: {rel}")
    # Confirm PNG dimensions.
    from PIL import Image
    with Image.open(ROOT / "assets/ilpt-logo-64.png") as image:
        require(image.size == (64, 64), "PNG logo must be exactly 64x64")

    print("PASS: Token List structural preflight")
    print("PASS: Chain ID, contract address, name, symbol, decimals")
    print("PASS: Project info and deployment record agree")
    print("PASS: PNG logo exists and is 64x64")
    print("NOTE: logoURI intentionally omitted until the logo is hosted at a public HTTPS/IPFS URL.")
    print("NOTE: This offline preflight is not the full official Uniswap JSON Schema validator.")
    print("NOTE: This Sepolia list does not submit or register the token with MetaMask, Trust Wallet, or CoinGecko.")
except Exception as exc:
    print(f"FAIL: {exc}", file=sys.stderr)
    sys.exit(1)
