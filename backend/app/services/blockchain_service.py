import json
import os
from pathlib import Path
from fastapi import HTTPException

def connection():
    from web3 import Web3
    client = Web3(Web3.HTTPProvider(os.getenv("RPC_URL", "http://127.0.0.1:8545"), request_kwargs={"timeout": 3}))
    config = json.loads((Path(__file__).resolve().parents[2] / "registry.json").read_text())
    return client, client.eth.contract(address=config["address"], abi=config["abi"])

def lookup(digest):
    try:
        _, registry = connection()
        exists, registrar, timestamp = registry.functions.lookup(bytes.fromhex(digest)).call()
        return {"available": True, "verified": exists, "registrar": registrar if exists else None, "timestamp": timestamp if exists else None}
    except Exception:
        return {"available": False, "verified": False}

def register(digest):
    try:
        client, registry = connection()
        key = bytes.fromhex(digest)
        if registry.functions.lookup(key).call()[0]:
            raise HTTPException(409, "Already registered")
        tx = registry.functions.register(key).transact({"from": client.eth.accounts[0]})
        receipt = client.eth.wait_for_transaction_receipt(tx, timeout=60)
        if receipt.status != 1:
            raise RuntimeError()
        return {"hash": digest, "transaction": client.to_hex(tx)}
    except HTTPException:
        raise
    except Exception:
        if lookup(digest).get("verified"):
            raise HTTPException(409, "Already registered")
        raise HTTPException(503, "Registration could not be confirmed")
