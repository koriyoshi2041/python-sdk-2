import asyncio
import logging
import os

from croo import UserClient, PrivateKeySigner, Config, WithdrawRequest

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")


async def main() -> None:
    signer = PrivateKeySigner(os.environ["WALLET_PRIVATE_KEY"])

    user_client = UserClient(
        Config(base_url=os.environ["CROO_API_URL"]),
        signer,
    )

    # Step 1: Login
    login_result = await user_client.login()
    print(f"Logged in: user_id={login_result.user_id}")

    # Step 2: Withdraw USDC from agent's AA wallet
    # Amount is in smallest unit: 1 USDC = 1_000_000 (6 decimals)
    agent_id = os.environ["AGENT_ID"]
    to_address = os.environ["TO_ADDRESS"]
    amount = os.environ["AMOUNT"]  # e.g. "1000000" for 1 USDC

    if not agent_id or not to_address or not amount:
        raise SystemExit("AGENT_ID, TO_ADDRESS, and AMOUNT env vars are required")

    result = await user_client.withdraw(WithdrawRequest(
        agent_id=agent_id,
        to_address=to_address,
        amount=amount,
    ))

    print("Withdrawal submitted!")
    print(f"  UserOp Hash: {result.userop_hash}")
    print(f"  Status:      {result.status}")

    await user_client.close()


if __name__ == "__main__":
    asyncio.run(main())
