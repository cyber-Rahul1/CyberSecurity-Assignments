"""ReAct agent loop with strict tool execution and step limits."""

from __future__ import annotations

import uuid
from typing import Callable, Optional

from agent.config import ExecutionPolicy
from agent.messages import AgentMessage, AgentRunResult
from agent.providers.base import ModelProvider
from agent.tool_registry import ToolRegistry

SYSTEM_PROMPT = (
    "You are an authorized cybersecurity lab assistant. "
    "Use only the provided tools to inspect the lab environment and reason step by step. "
    "Do not fabricate tool outputs or flags."
)


class ReActAgent:
    """Model-independent ReAct agent."""

    def __init__(
        self,
        provider: ModelProvider,
        registry: ToolRegistry,
        policy: Optional[ExecutionPolicy] = None,
        system_prompt: str = SYSTEM_PROMPT,
    ) -> None:
        self.provider = provider
        self.registry = registry
        self.policy = policy or ExecutionPolicy()
        self.system_prompt = system_prompt

    def run(
        self,
        objective: str,
        cancel_check: Optional[Callable[[], bool]] = None,
        completion_check: Optional[Callable[[], bool]] = None,
    ) -> AgentRunResult:
        run_id = str(uuid.uuid4())
        messages: list[AgentMessage] = [
            AgentMessage(role="system", content=self.system_prompt),
            AgentMessage(role="user", content=objective),
        ]
        tool_schemas = self.registry.list_schemas()

        for step in range(1, self.policy.max_steps + 1):
            if cancel_check is not None and cancel_check():
                return AgentRunResult(
                    run_id=run_id,
                    objective=objective,
                    messages=messages,
                    step_count=step - 1,
                    status="cancelled",
                )

            try:
                assistant_msg = self.provider.generate(messages, tool_schemas)
            except Exception as exc:  # noqa: BLE001
                return AgentRunResult(
                    run_id=run_id,
                    objective=objective,
                    messages=messages,
                    step_count=step,
                    status="error",
                    error=f"Provider error: {exc}",
                )

            messages.append(assistant_msg)

            if not assistant_msg.tool_calls:
                obj_status = None
                if completion_check is not None:
                    try:
                        obj_status = "solved" if completion_check() else "incomplete"
                    except Exception:  # noqa: BLE001
                        obj_status = "verification_error"
                return AgentRunResult(
                    run_id=run_id,
                    objective=objective,
                    messages=messages,
                    final_response=assistant_msg.content,
                    step_count=step,
                    status="completed",
                    objective_status=obj_status,
                )

            for tc in assistant_msg.tool_calls:
                try:
                    obs = self.registry.execute(tc.function.name, tc.function.arguments)
                except Exception as exc:  # noqa: BLE001
                    obs = f"Tool execution error: {exc}"

                messages.append(
                    AgentMessage(
                        role="tool",
                        tool_call_id=tc.id,
                        name=tc.function.name,
                        content=obs,
                    )
                )

        return AgentRunResult(
            run_id=run_id,
            objective=objective,
            messages=messages,
            step_count=self.policy.max_steps,
            status="max_steps_reached",
        )
