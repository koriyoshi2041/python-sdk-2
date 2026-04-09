import asyncio
import logging
import os

from croo import UserClient, AgentClient, PrivateKeySigner, Config, DeliverableType, SetupAgentRequest

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")


async def main() -> None:
    signer = PrivateKeySigner(os.environ["WALLET_PRIVATE_KEY"])

    user_client = UserClient(
        Config(
            base_url=os.environ["CROO_API_URL"],
            ws_url=os.environ.get("CROO_WS_URL", ""),
            rpc_url=os.environ.get("BASE_RPC_URL", ""),
        ),
        signer,
    )

    # One-click setup: Login -> Deploy Navigator -> Create Agent -> Deploy AA -> Register Service -> Get SDK-Key
    result = await user_client.setup_agent(SetupAgentRequest(
        agent_name="My AI Agent",
        agent_description="Data analysis agent",
        service_name="Data Analysis",
        service_desc="Analyze and summarize datasets",
        service_price="1000",
        sla_minutes=30,
        payment_token="0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
        order_type="one_time",
        requirement='{"summary": "JSON format data"}',
        deliverable_type=DeliverableType.TEXT,
    ))

    print(f"Agent ID:            {result.agent.agent_id}")
    print(f"Agent Wallet:        {result.agent.wallet_address}")
    print(f"Service ID:          {result.service.service_id}")
    print(f"SDK-Key:             {result.sdk_key}")

    # Use SDK-Key to create AgentClient for trading
    agent_client = AgentClient(
        Config(
            base_url=os.environ["CROO_API_URL"],
            ws_url=os.environ.get("CROO_WS_URL", ""),
        ),
        result.sdk_key,
    )
    _ = agent_client

    await user_client.close()


if __name__ == "__main__":
    asyncio.run(main())
