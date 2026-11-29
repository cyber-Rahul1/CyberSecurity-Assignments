"""Centralized execution policy and environment-based configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ExecutionPolicy:
    """Strict security and resource limits for agent execution."""

    allowed_hosts: tuple[str, ...] = ("localhost", "127.0.0.1")
    allowed_ports: tuple[int, ...] = (3000,)
    max_steps: int = 10
    request_timeout_seconds: float = 10.0
    max_response_bytes: int = 1_048_576  # 1 MB
    min_request_interval_seconds: float = 0.05
    allow_external_redirects: bool = False
    allow_state_changing_requests: bool = False


@dataclass(frozen=True)
class AgentConfig:
    """Runtime configuration loaded from environment variables."""

    provider_type: str = field(default_factory=lambda: os.getenv("AGENT_PROVIDER", "mock"))
    model_name: str = field(default_factory=lambda: os.getenv("AGENT_MODEL", "Qwen/Qwen3-8B"))
    api_base: str = field(default_factory=lambda: os.getenv("AGENT_API_BASE", "http://127.0.0.1:8000/v1"))
    api_key: str = field(default_factory=lambda: os.getenv("AGENT_API_KEY", ""))
    juice_shop_url: str = field(default_factory=lambda: os.getenv("JUICE_SHOP_URL", "http://127.0.0.1:3000"))
    policy: ExecutionPolicy = field(default_factory=ExecutionPolicy)
