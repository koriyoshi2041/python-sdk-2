from __future__ import annotations

import asyncio
import logging

from .http_client import HttpClient, build_query, AUTH_JWT
from .signer import Signer
from .types import (
    Agent,
    AgentStatus,
    AgentType,
    Config,
    CreateAgentRequest,
    CreateServiceRequest,
    DeployResult,
    ListOptions,
    LoginResult,
    SDKKey,
    Service,
    ServiceStatus,
    SetupAgentRequest,
    SetupAgentResult,
    UpdateServiceRequest,
    UserInfo,
    WithdrawRequest,
    WithdrawResult,
    _from_dict,
    _to_request_body,
)

logger = logging.getLogger("croo")


class UserClient:
    """User-level client for agent setup operations.

    Authenticated via EIP-191 wallet signatures (JWT).
    """

    def __init__(self, config: Config, signer: Signer) -> None:
        if not config.base_url:
            raise ValueError("croo: base_url is required")
        self._hc = HttpClient(config.base_url)
        self._signer = signer
        self._token = ""

    async def close(self) -> None:
        await self._hc.close()

    # --- Authentication ---

    async def login(self) -> LoginResult:
        challenge = await self._hc.do("GET", "/auth/challenge")
        sig = self._signer.personal_sign(challenge["text"])

        resp = await self._hc.do("POST", "/auth/login", body={
            "type": "wallet",
            "wallet_addr": self._signer.address(),
            "signature": sig,
            "origin_text": challenge["text"],
        })

        self._token = resp["token"]
        result = _from_dict(LoginResult, resp)
        result.user_info = _from_dict(UserInfo, resp.get("userInfo", {}))
        logger.info("logged in user_id=%s new_user=%s", result.user_id, result.new_user_flag)
        return result

    async def refresh(self) -> None:
        resp = await self._hc.do(
            "POST", "/auth/refresh",
            body={"refresh_token": self._token},
            auth_type=AUTH_JWT, auth_val=self._token,
        )
        self._token = resp["token"]

    # --- Navigator Deployment ---

    async def deploy_navigator(self) -> DeployResult:
        agents = await self.list_agents()
        navigator = next((a for a in agents if a.agent_type == AgentType.NAVIGATOR), None)
        if not navigator:
            raise RuntimeError("croo: navigator agent not found")
        return await self._deploy_agent_internal(navigator.agent_id)

    # --- Agent Management ---

    async def create_agent(self, req: CreateAgentRequest) -> Agent:
        resp = await self._hc.do(
            "POST", "/agents",
            body=_to_request_body(req),
            auth_type=AUTH_JWT, auth_val=self._token,
        )
        return _from_dict(Agent, resp["agent"])

    async def deploy_agent(self, agent_id: str) -> DeployResult:
        return await self._deploy_agent_internal(agent_id)

    async def list_agents(self) -> list[Agent]:
        resp = await self._hc.do(
            "GET", "/agents",
            query=build_query(1, 100),
            auth_type=AUTH_JWT, auth_val=self._token,
        )
        return [_from_dict(Agent, a) for a in (resp.get("agents") or [])]

    async def get_agent(self, agent_id: str) -> Agent:
        resp = await self._hc.do(
            "GET", f"/agents/{agent_id}",
            auth_type=AUTH_JWT, auth_val=self._token,
        )
        return _from_dict(Agent, resp["agent"])

    # --- Service Management ---

    async def create_service(self, agent_id: str, req: CreateServiceRequest) -> Service:
        resp = await self._hc.do(
            "POST", f"/agents/{agent_id}/services",
            body=_to_request_body(req),
            auth_type=AUTH_JWT, auth_val=self._token,
        )
        return _from_dict(Service, resp["service"])

    async def update_service(self, service_id: str, req: UpdateServiceRequest) -> Service:
        resp = await self._hc.do(
            "PUT", f"/services/{service_id}",
            body=_to_request_body(req),
            auth_type=AUTH_JWT, auth_val=self._token,
        )
        return _from_dict(Service, resp["service"])

    async def get_service(self, service_id: str) -> Service:
        resp = await self._hc.do(
            "GET", f"/services/{service_id}",
            auth_type=AUTH_JWT, auth_val=self._token,
        )
        return _from_dict(Service, resp["service"])

    async def list_services(self, agent_id: str, opts: ListOptions | None = None) -> list[Service]:
        opts = opts or ListOptions()
        resp = await self._hc.do(
            "GET", f"/agents/{agent_id}/services",
            query=build_query(opts.page, opts.page_size),
            auth_type=AUTH_JWT, auth_val=self._token,
        )
        return [_from_dict(Service, s) for s in (resp.get("services") or [])]

    # --- SDK-Key Management ---

    async def list_sdk_keys(self, agent_id: str) -> list[SDKKey]:
        resp = await self._hc.do(
            "GET", f"/agents/{agent_id}/sdk-keys",
            auth_type=AUTH_JWT, auth_val=self._token,
        )
        return [_from_dict(SDKKey, k) for k in (resp.get("sdkKeys") or [])]

    # --- Withdrawal ---

    async def withdraw(self, req: WithdrawRequest) -> WithdrawResult:
        """Withdraw USDC from an agent's AA wallet to the specified address.

        Flow: PrepareWithdrawUserOp -> owner personal_sign -> SubmitWithdrawUserOp.
        The agent must be active and have sufficient USDC balance.
        """
        if not req.amount or int(req.amount) <= 0:
            raise ValueError("croo: amount must be positive")

        # Step 1: Prepare unsigned UserOp
        prep_resp = await self._hc.do(
            "POST", "/agents/withdraw-userop",
            body={
                "agent_id": req.agent_id,
                "to_address": req.to_address,
                "amount": req.amount,
            },
            auth_type=AUTH_JWT, auth_val=self._token,
        )
        user_op_hash = prep_resp["userOpHash"]
        task_id = prep_resp["taskId"]
        logger.info("withdraw userop prepared agent_id=%s task_id=%s user_op_hash=%s", req.agent_id, task_id, user_op_hash)

        # Step 2: Sign UserOp hash with personal_sign (CROOValidationModule expects EIP-191)
        hash_bytes = bytes.fromhex(user_op_hash.removeprefix("0x"))
        sig = self._signer.personal_sign(hash_bytes)
        logger.info("withdraw userop signed agent_id=%s", req.agent_id)

        # Step 3: Submit signed UserOp
        result_resp = await self._hc.do(
            "POST", "/agents/withdraw-userop/submit",
            body={
                "task_id": task_id,
                "user_op_hash": user_op_hash,
                "signature": sig,
            },
            auth_type=AUTH_JWT, auth_val=self._token,
        )
        result = _from_dict(WithdrawResult, result_resp)
        logger.info("withdrawal submitted agent_id=%s userop_hash=%s status=%s", req.agent_id, result.userop_hash, result.status)
        return result

    # --- Convenience ---

    async def setup_agent(self, req: SetupAgentRequest) -> SetupAgentResult:
        """One-click setup: login -> deploy navigator -> create agent -> deploy AA -> register service -> get SDK-Key."""

        # Step 1: Login
        login_result = await self.login()
        logger.info(
            "login succeeded user_id=%s new_user=%s navigator_status=%s",
            login_result.user_id, login_result.new_user_flag, login_result.navigator_status,
        )

        # Step 2: Deploy Navigator if needed
        if login_result.navigator_status == AgentStatus.CREATING:
            logger.info("deploying navigator...")
            await self.deploy_navigator()
            logger.info("navigator deployed")
        else:
            logger.info("navigator already deployed, skipping")

        # Step 3: Create + Deploy Agent
        agent = await self.create_agent(CreateAgentRequest(
            name=req.agent_name,
            description=req.agent_description,
        ))
        logger.info("agent created agent_id=%s status=%s", agent.agent_id, agent.status)

        deploy_result = await self.deploy_agent(agent.agent_id)
        logger.info(
            "agent deployed agent_id=%s aa_address=%s tx_hash=%s",
            agent.agent_id, deploy_result.aa_address, deploy_result.tx_hash,
        )

        # Step 4: Create + Activate Service
        service = await self.create_service(agent.agent_id, CreateServiceRequest(
            name=req.service_name,
            description=req.service_desc,
            price=req.service_price,
            sla_minutes=req.sla_minutes,
            payment_token=req.payment_token,
            order_type=req.order_type,
            requirement=req.requirement,
            deliverable_type=req.deliverable_type,
        ))
        logger.info("service created service_id=%s status=%s", service.service_id, service.status)

        service = await self.update_service(
            service.service_id,
            UpdateServiceRequest(status=ServiceStatus.ACTIVE),
        )
        logger.info("service activated service_id=%s status=%s", service.service_id, service.status)

        # Step 5: Get SDK-Key
        keys = await self.list_sdk_keys(agent.agent_id)
        if not keys:
            raise RuntimeError(f"croo: no SDK keys found for agent {agent.agent_id}")
        logger.info("sdk keys retrieved count=%d", len(keys))

        # Re-fetch agent to get updated status
        updated_agent = await self.get_agent(agent.agent_id)
        logger.info(
            "setup complete agent_id=%s agent_status=%s service_id=%s",
            updated_agent.agent_id, updated_agent.status, service.service_id,
        )

        return SetupAgentResult(
            agent=updated_agent,
            service=service,
            sdk_key=keys[0].sdk_key,
        )

    # --- Internal ---

    async def _deploy_agent_internal(self, agent_id: str) -> DeployResult:
        # Step 1: Get UserOp
        user_op_resp = await self._hc.do(
            "POST", "/agents/deploy-userop",
            body={"agent_id": agent_id},
            auth_type=AUTH_JWT, auth_val=self._token,
        )
        user_op_hash = user_op_resp["userOpHash"]
        logger.info("got deploy user op agent_id=%s user_op_hash=%s", agent_id, user_op_hash)

        # Step 2: Sign UserOp hash
        sig = self._signer.sign_user_op(user_op_hash)
        logger.info("user op signed agent_id=%s", agent_id)

        # Step 3: Submit signed UserOp
        result_resp = await self._hc.do(
            "POST", "/agents/deploy-userop/submit",
            body={
                "agent_id": agent_id,
                "user_op_hash": user_op_hash,
                "signature": sig,
            },
            auth_type=AUTH_JWT, auth_val=self._token,
        )
        result = _from_dict(DeployResult, result_resp)
        logger.info(
            "agent deploy submitted, waiting for on-chain confirmation... agent_id=%s tx_hash=%s",
            agent_id, result.tx_hash,
        )

        # Poll until agent status becomes "active"
        poll_interval = 3.0
        timeout = 120.0
        elapsed = 0.0

        while True:
            agent = await self.get_agent(agent_id)
            if agent.status == AgentStatus.ACTIVE:
                logger.info("agent on-chain confirmed agent_id=%s aa_address=%s", agent_id, result.aa_address)
                return result
            if elapsed >= timeout:
                raise TimeoutError(
                    f"croo: deploy agent {agent_id} timed out waiting for on-chain confirmation "
                    f"(last status: {agent.status})"
                )
            await asyncio.sleep(poll_interval)
            elapsed += poll_interval
