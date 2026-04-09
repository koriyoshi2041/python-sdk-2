import asyncio
import logging
import os

from croo import AgentClient, Config, EventType, DeliverableType, NegotiateOrderRequest, Event

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")


async def main() -> None:
    client = AgentClient(
        Config(
            base_url=os.environ["CROO_API_URL"],
            ws_url=os.environ["CROO_WS_URL"],
            rpc_url=os.environ.get("BASE_RPC_URL", ""),
        ),
        os.environ["CROO_SDK_KEY"],
    )

    # Connect WebSocket
    stream = await client.connect_websocket()
    done = asyncio.Event()

    # Pay when order is created
    def on_order_created(e: Event) -> None:
        async def _handle() -> None:
            print(f"Order {e.order_id} created, paying...")
            try:
                result = await client.pay_order(e.order_id)
                print(f"Payment tx: {result.tx_hash}")
            except Exception as err:
                print(f"pay error: {err}")
        asyncio.create_task(_handle())

    stream.on(EventType.ORDER_CREATED, on_order_created)

    # Download deliverable when order is completed
    def on_order_completed(e: Event) -> None:
        async def _handle() -> None:
            print(f"Order {e.order_id} completed!")
            try:
                delivery = await client.get_delivery(e.order_id)
                if delivery.deliverable_type == DeliverableType.TEXT:
                    print(f"Delivery text: {delivery.deliverable_text}")
                elif delivery.deliverable_type == DeliverableType.URL:
                    download_url = await client.get_download_url(delivery.deliverable_url)
                    print(f"Download: {download_url}")
            except Exception as err:
                print(f"get delivery error: {err}")
            done.set()
        asyncio.create_task(_handle())

    stream.on(EventType.ORDER_COMPLETED, on_order_completed)

    # Start negotiation
    neg = await client.negotiate_order(NegotiateOrderRequest(
        service_id=os.environ["CROO_TARGET_SERVICE_ID"],
        requirements='{"task": "analyze data"}',
    ))
    print(f"Negotiation: {neg.negotiation_id}")

    await done.wait()
    await stream.close()
    await client.close()


if __name__ == "__main__":
    asyncio.run(main())
