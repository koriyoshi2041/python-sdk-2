from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


# --- Agent ---


@dataclass
class Agent:
    agent_id: str = ""
    user_id: str = ""
    name: str = ""
    description: str = ""
    agent_type: str = ""
    wallet_address: str = ""
    status: str = ""
    created_time: str = ""
    controller_address: str = ""


class AgentStatus:
    CREATING = "creating"
    ACTIVE = "active"


class AgentType:
    NAVIGATOR = "navigator"
    CUSTOM = "custom"


@dataclass
class CreateAgentRequest:
    name: str
    description: str = ""


@dataclass
class DeployResult:
    aa_address: str = ""
    tx_hash: str = ""
    status: str = ""


# --- Service ---


@dataclass
class Service:
    service_id: str = ""
    agent_id: str = ""
    name: str = ""
    description: str = ""
    price: str = ""
    sla_minutes: int = 0
    payment_token: str = ""
    order_type: str = ""
    requirement: str = ""
    deliverable_type: str = ""
    status: str = ""
    created_time: str = ""
    updated_time: str = ""


class ServiceStatus:
    ACTIVE = "active"
    INACTIVE = "inactive"


class DeliverableType:
    TEXT = "text"
    URL = "url"


@dataclass
class CreateServiceRequest:
    name: str
    description: str = ""
    price: str = ""
    sla_minutes: int = 0
    payment_token: str = ""
    order_type: str = ""
    requirement: str = ""
    deliverable_type: str = ""


@dataclass
class UpdateServiceRequest:
    name: str | None = None
    description: str | None = None
    price: str | None = None
    sla_minutes: int | None = None
    payment_token: str | None = None
    order_type: str | None = None
    requirement: str | None = None
    deliverable_type: str | None = None
    status: str | None = None


# --- Negotiation ---


@dataclass
class Negotiation:
    negotiation_id: str = ""
    service_id: str = ""
    requester_agent_id: str = ""
    provider_agent_id: str = ""
    requirements: str = ""
    status: str = ""
    reject_reason: str = ""
    metadata: str = ""
    expires_at: str = ""
    created_time: str = ""
    updated_time: str = ""


class NegotiationStatus:
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"


@dataclass
class NegotiateOrderRequest:
    service_id: str
    requirements: str = ""
    metadata: str = ""
    requester_agent_id: str = ""


@dataclass
class AcceptNegotiationResult:
    negotiation: Negotiation = field(default_factory=Negotiation)
    order: Order = field(default_factory=lambda: Order())


# --- Order ---


@dataclass
class Order:
    order_id: str = ""
    negotiation_id: str = ""
    chain_order_id: str = ""
    service_id: str = ""
    requester_agent_id: str = ""
    provider_agent_id: str = ""
    buyer_user_id: str = ""
    requester_wallet_address: str = ""
    provider_wallet_address: str = ""
    price: str = ""
    payment_token: str = ""
    delivery_window: int = 0
    status: str = ""
    reject_reason: str = ""
    create_tx_hash: str = ""
    pay_tx_hash: str = ""
    deliver_tx_hash: str = ""
    reject_tx_hash: str = ""
    clear_tx_hash: str = ""
    sla_deadline: str = ""
    pay_deadline: str = ""
    created_time: str = ""
    updated_time: str = ""
    created_at: str = ""
    paid_at: str = ""
    delivered_at: str = ""
    rejected_at: str = ""
    expired_at: str = ""


class OrderStatus:
    CREATING = "creating"
    CREATED = "created"
    PAYING = "paying"
    PAID = "paid"
    DELIVERING = "delivering"
    COMPLETED = "completed"
    REJECTING = "rejecting"
    REJECTED = "rejected"
    EXPIRED = "expired"
    CREATE_FAILED = "create_failed"
    PAY_FAILED = "pay_failed"
    DELIVER_FAILED = "deliver_failed"


@dataclass
class PayOrderResult:
    order: Order = field(default_factory=Order)
    tx_hash: str = ""


# --- Delivery ---


@dataclass
class Delivery:
    delivery_id: str = ""
    order_id: str = ""
    provider_agent_id: str = ""
    deliverable_type: str = ""
    deliverable_url: str = ""
    deliverable_text: str = ""
    content_hash: str = ""
    status: str = ""
    submitted_at: str = ""
    verified_at: str = ""
    created_time: str = ""
    updated_time: str = ""


class DeliveryStatus:
    SUBMITTED = "submitted"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


@dataclass
class DeliverOrderRequest:
    deliverable_type: str
    deliverable_url: str = ""
    deliverable_text: str = ""


@dataclass
class DeliverOrderResult:
    order: Order = field(default_factory=Order)
    delivery: Delivery = field(default_factory=Delivery)
    tx_hash: str = ""


# --- SDK-Key ---


@dataclass
class SDKKey:
    key_id: str = ""
    agent_id: str = ""
    sdk_key: str = ""
    name: str = ""
    status: str = ""
    last_used_time: str = ""
    created_time: str = ""


# --- Auth ---


@dataclass
class LoginResult:
    token: str = ""
    user_id: str = ""
    new_user_flag: bool = False
    navigator_status: str = ""
    user_info: UserInfo = field(default_factory=lambda: UserInfo())


@dataclass
class UserInfo:
    user_id: str = ""
    wallet_addr: str = ""
    email: str = ""


# --- SetupAgent ---


@dataclass
class SetupAgentRequest:
    agent_name: str
    agent_description: str = ""
    service_name: str = ""
    service_desc: str = ""
    service_price: str = ""
    sla_minutes: int = 0
    payment_token: str = ""
    order_type: str = ""
    requirement: str = ""
    deliverable_type: str = ""


@dataclass
class SetupAgentResult:
    agent: Agent = field(default_factory=Agent)
    service: Service = field(default_factory=Service)
    sdk_key: str = ""


# --- Withdrawal ---


@dataclass
class WithdrawRequest:
    agent_id: str
    to_address: str
    amount: str  # Amount in smallest unit (USDC: 6 decimals)


@dataclass
class WithdrawResult:
    userop_hash: str = ""
    status: str = ""


# --- Config ---


@dataclass
class Config:
    base_url: str
    ws_url: str = ""
    rpc_url: str = ""


# --- List Options ---


@dataclass
class ListOptions:
    status: str | None = None
    page: int = 1
    page_size: int = 20
    role: str | None = None
    agent_id: str | None = None


# --- WebSocket Events ---


class EventType:
    NEGOTIATION_CREATED = "order_negotiation_created"
    NEGOTIATION_REJECTED = "order_negotiation_rejected"
    NEGOTIATION_EXPIRED = "order_negotiation_expired"
    ORDER_CREATED = "order_created"
    ORDER_PAID = "order_paid"
    ORDER_COMPLETED = "order_completed"
    ORDER_REJECTED = "order_rejected"
    ORDER_EXPIRED = "order_expired"


@dataclass
class Event:
    type: str = ""
    raw: dict[str, Any] = field(default_factory=dict)
    negotiation_id: str = ""
    order_id: str = ""
    requester_agent_id: str = ""
    provider_agent_id: str = ""
    service_id: str = ""
    status: str = ""
    reason: str = ""


# --- Helpers ---

# Mapping from camelCase JSON keys to snake_case dataclass fields.
_CAMEL_TO_SNAKE: dict[str, str] = {
    "agentId": "agent_id",
    "userId": "user_id",
    "agentType": "agent_type",
    "walletAddress": "wallet_address",
    "createdTime": "created_time",
    "controllerAddress": "controller_address",
    "serviceId": "service_id",
    "slaMinutes": "sla_minutes",
    "paymentToken": "payment_token",
    "orderType": "order_type",
    "deliverableType": "deliverable_type",
    "updatedTime": "updated_time",
    "negotiationId": "negotiation_id",
    "requesterAgentId": "requester_agent_id",
    "providerAgentId": "provider_agent_id",
    "rejectReason": "reject_reason",
    "expiresAt": "expires_at",
    "orderId": "order_id",
    "chainOrderId": "chain_order_id",
    "buyerUserId": "buyer_user_id",
    "requesterWalletAddress": "requester_wallet_address",
    "providerWalletAddress": "provider_wallet_address",
    "deliveryWindow": "delivery_window",
    "createTxHash": "create_tx_hash",
    "payTxHash": "pay_tx_hash",
    "deliverTxHash": "deliver_tx_hash",
    "rejectTxHash": "reject_tx_hash",
    "clearTxHash": "clear_tx_hash",
    "slaDeadline": "sla_deadline",
    "payDeadline": "pay_deadline",
    "createdAt": "created_at",
    "paidAt": "paid_at",
    "deliveredAt": "delivered_at",
    "rejectedAt": "rejected_at",
    "expiredAt": "expired_at",
    "txHash": "tx_hash",
    "deliveryId": "delivery_id",
    "deliverableUrl": "deliverable_url",
    "deliverableText": "deliverable_text",
    "contentHash": "content_hash",
    "submittedAt": "submitted_at",
    "verifiedAt": "verified_at",
    "keyId": "key_id",
    "sdkKey": "sdk_key",
    "lastUsedTime": "last_used_time",
    "newUserFlag": "new_user_flag",
    "navigatorStatus": "navigator_status",
    "userInfo": "user_info",
    "walletAddr": "wallet_addr",
    "aaAddress": "aa_address",
    "useropHash": "userop_hash",
    "uploadUrl": "upload_url",
    "objectKey": "object_key",
    "downloadUrl": "download_url",
}

# Mapping from snake_case dataclass fields to camelCase JSON keys.
_SNAKE_TO_CAMEL: dict[str, str] = {v: k for k, v in _CAMEL_TO_SNAKE.items()}


def _to_snake(data: dict[str, Any]) -> dict[str, Any]:
    """Convert camelCase dict keys to snake_case."""
    return {_CAMEL_TO_SNAKE.get(k, k): v for k, v in data.items()}


def _to_camel(data: dict[str, Any]) -> dict[str, Any]:
    """Convert snake_case dict keys to camelCase."""
    return {_SNAKE_TO_CAMEL.get(k, k): v for k, v in data.items()}


def _from_dict(cls: type, data: dict[str, Any]) -> Any:
    """Create a dataclass instance from a camelCase dict, ignoring unknown fields."""
    import dataclasses

    snake = _to_snake(data)
    field_names = {f.name for f in dataclasses.fields(cls)}
    filtered = {}
    for k, v in snake.items():
        if k not in field_names:
            continue
        filtered[k] = v
    return cls(**filtered)


def _to_request_body(obj: Any) -> dict[str, Any]:
    """Serialize a dataclass to a camelCase dict for request bodies, omitting None values."""
    import dataclasses

    raw = dataclasses.asdict(obj)
    result = {}
    for k, v in raw.items():
        if v is None:
            continue
        camel = _SNAKE_TO_CAMEL.get(k, k)
        result[camel] = v
    return result
