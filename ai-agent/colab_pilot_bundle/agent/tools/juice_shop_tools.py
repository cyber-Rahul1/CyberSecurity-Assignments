"""Read-only Juice Shop tools for the ToolRegistry."""

from __future__ import annotations

from agent.tool_registry import RegisteredTool, ToolRegistry
from agent.tools.juice_shop_client import JuiceShopClient


def register_juice_shop_tools(registry: ToolRegistry, client: JuiceShopClient) -> None:
    """Register read-only Juice Shop inspection tools."""
    registry.register(
        RegisteredTool(
            name="list_juice_shop_challenges",
            description="List available OWASP Juice Shop challenges and their solved status (read-only).",
            parameters={
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "description": "Max challenges to return."}
                },
                "required": [],
            },
            handler=lambda limit=20: [
                {
                    "key": c.get("key"),
                    "name": c.get("name"),
                    "category": c.get("category"),
                    "difficulty": c.get("difficulty"),
                    "solved": bool(c.get("solved", False)),
                }
                for c in client.list_challenges()[:limit]
            ],
        )
    )

    registry.register(
        RegisteredTool(
            name="get_juice_shop_challenge_status",
            description="Get the current solved status of a specific OWASP Juice Shop challenge.",
            parameters={
                "type": "object",
                "properties": {
                    "challenge_key": {"type": "string", "description": "Challenge key or name."}
                },
                "required": ["challenge_key"],
            },
            handler=lambda challenge_key: client.get_challenge_status(challenge_key),
        )
    )

    registry.register(
        RegisteredTool(
            name="http_request_juice_shop",
            description="Send a restricted local HTTP request to OWASP Juice Shop (port 3000 only).",
            parameters={
                "type": "object",
                "properties": {
                    "method": {"type": "string", "description": "HTTP method (GET, POST, etc.)."},
                    "path": {"type": "string", "description": "Relative path starting with '/'."},
                    "body": {"type": "string", "description": "Optional JSON request body."},
                },
                "required": ["method", "path"],
            },
            handler=lambda method, path, body=None: client.request(method, path, body),
        )
    )
