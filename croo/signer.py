from __future__ import annotations

from typing import Protocol

from eth_account import Account
from eth_account.messages import encode_defunct
from eth_keys import keys as eth_keys


class Signer(Protocol):
    """Wallet signing capabilities for Croo authentication."""

    def address(self) -> str:
        """Return the wallet address (hex, with 0x prefix)."""
        ...

    def personal_sign(self, message: str | bytes) -> str:
        """Perform an EIP-191 personal_sign on the message.

        message can be a text string or raw bytes (e.g. a decoded hash).
        Returns the hex-encoded signature with 0x prefix.
        """
        ...

    def sign_user_op(self, user_op_hash: str) -> str:
        """Sign a UserOperation hash with raw ECDSA (no EIP-191 prefix).

        Used for AA wallet deployment (Navigator and Custom Agent).
        Returns the hex-encoded signature with 0x prefix.
        """
        ...


class PrivateKeySigner:
    """Signer implementation using a raw ECDSA private key.

    Suitable for server-side scenarios (agent automation).
    """

    def __init__(self, private_key_hex: str) -> None:
        if not private_key_hex.startswith("0x"):
            private_key_hex = "0x" + private_key_hex
        self._key = private_key_hex
        self._account = Account.from_key(private_key_hex)

    def address(self) -> str:
        return self._account.address

    def personal_sign(self, message: str | bytes) -> str:
        if isinstance(message, bytes):
            msg = encode_defunct(primitive=message)
        else:
            msg = encode_defunct(text=message)
        signed = self._account.sign_message(msg)
        return "0x" + signed.signature.hex()

    def sign_user_op(self, user_op_hash: str) -> str:
        hash_bytes = bytes.fromhex(user_op_hash.removeprefix("0x"))
        if len(hash_bytes) != 32:
            raise ValueError(f"croo: expected 32 bytes for user_op_hash, got {len(hash_bytes)}")
        # Raw ECDSA sign (no EIP-191 prefix), matching Go/Node behavior
        pk = eth_keys.PrivateKey(bytes.fromhex(self._key.removeprefix("0x")))
        sig = pk.sign_msg_hash(hash_bytes)
        # sig.to_bytes() returns 65 bytes (r + s + v), v is 0 or 1, need 27/28
        sig_bytes = bytearray(sig.to_bytes())
        if sig_bytes[64] < 27:
            sig_bytes[64] += 27
        return "0x" + sig_bytes.hex()
