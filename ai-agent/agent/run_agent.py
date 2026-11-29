"""CLI runner and read-only Juice Shop smoke test."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

AI_AGENT_DIR = Path(__file__).resolve().parent.parent
if str(AI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AI_AGENT_DIR))

from agent.config import AgentConfig  # noqa: E402
from agent.providers.base import ModelProvider, OpenAICompatibleProvider  # noqa: E402
from agent.providers.mock_provider import MockProvider  # noqa: E402
from agent.tools.juice_shop_client import JuiceShopClient  # noqa: E402


def build_provider(cfg: AgentConfig) -> ModelProvider:
    """Instantiate the configured ModelProvider from AgentConfig."""
    if cfg.provider_type == "openai_compatible":
        return OpenAICompatibleProvider(
            api_base=cfg.api_base,
            model_name=cfg.model_name,
            api_key=cfg.api_key,
            timeout=cfg.policy.request_timeout_seconds,
        )
    return MockProvider()


def smoke_test_juice_shop(url: str) -> int:
    """Read-only connectivity check against local OWASP Juice Shop."""
    client = JuiceShopClient(base_url=url)
    try:
        challenges = client.list_challenges()
        print(f"Connected to Juice Shop at {url}. Retrieved {len(challenges)} challenges.")
        for c in challenges[:5]:
            print(f"  - [{c.get('key')}] {c.get('name')} (solved={c.get('solved')})")
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"Juice Shop connection failed at {url}: {exc}")
        return 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Controlled ReAct Cybersecurity Agent CLI.")
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Run read-only connectivity check against local OWASP Juice Shop.",
    )
    args = parser.parse_args()
    cfg = AgentConfig()

    if args.smoke_test:
        sys.exit(smoke_test_juice_shop(cfg.juice_shop_url))

    parser.print_help()


if __name__ == "__main__":
    main()
