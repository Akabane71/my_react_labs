# -*- coding: utf-8 -*-
"""ReAct Agent 核心逻辑。"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from openai import AzureOpenAI

from .config import AzureConfig
from .logger import AgentLogger
from .tools import DEFAULT_TOOLS, Tool, tool_prompt_block, tool_registry


@dataclass
class ParsedReply:
    """解析模型回复后的结构。"""

    thought: Optional[str] = None
    action_name: Optional[str] = None
    action_input: str = ""
    final_answer: Optional[str] = None
    raw: str = ""


class ReActAgent:
    """基于 Azure GPT 的 ReAct Agent。"""

    def __init__(
        self,
        config: AzureConfig,
        logger: AgentLogger,
        tools: Optional[List[Tool]] = None,
        workdir: Optional[Path] = None,
        max_steps: int = 5,
    ) -> None:
        self.config = config
        self.logger = logger
        self.tools = tools or DEFAULT_TOOLS
        self.tool_map: Dict[str, Tool] = tool_registry(self.tools)
        self.workdir = workdir or Path.cwd()
        self.max_steps = max_steps
        self.client = AzureOpenAI(
            azure_endpoint=self.config.endpoint,
            api_key=self.config.api_key,
            api_version=self.config.api_version,
        )
        self.model = self.config.model or self.config.deployment
        self.messages: List[Dict[str, str]] = [
            {"role": "system", "content": self._system_prompt()},
        ]

    def _system_prompt(self) -> str:
        """构建系统提示词，约束 ReAct 输出格式。"""
        return (
            "你是一个可以调用本地工具的 CLI 助手，遵循 ReAct 思维链。"
            "与用户对话时，必须按以下格式输出：\n"
            "Thought: 对问题的思考\n"
            "Action: 工具名[参数] （当需要调用工具时）\n"
            "Observation: 工具返回的结果（由系统提供给你）\n"
            "Final: 最终回答给用户的话（当不再需要工具时）\n"
            f"{tool_prompt_block(self.tools)}\n"
            "请不要编造工具名。每次仅调用一个工具；若无需调用工具，直接输出 Thought + Final。"
        )

    def _messages_as_responses_input(self) -> List[Dict[str, Any]]:
        """将内部消息格式转换为 Responses API 的 input 结构（字符串 content，避免 messages 参数）。"""
        formatted: List[Dict[str, Any]] = []
        for msg in self.messages:
            content = msg.get("content", "")
            if not isinstance(content, str):
                content = str(content)
            formatted.append({"role": msg.get("role", "user"), "content": content})
        return formatted

    def _call_llm(self) -> str:
        """调用 Azure GPT Responses API，仅使用 input 参数。"""
        response = self.client.responses.create(
            model=self.model,
            input=self._messages_as_responses_input(),
            # gpt-5-mini 不支持这个参数
            # temperature=0.2,
            max_output_tokens=800,
            # Responses API 不接受 messages 字段，已转换为 input
        )
        # 优先尝试 output_text（SDK 便捷字段）
        text = getattr(response, "output_text", None)
        if text:
            return text
        if response.output:
            content = response.output[0].content
            if content:
                first = content[0]
                if isinstance(first, dict):
                    return first.get("text", "") or ""
                if hasattr(first, "text"):
                    return first.text or ""
        return ""

    def _parse_reply(self, text: str) -> ParsedReply:
        """解析模型输出，提取 Thought/Action/Final。"""
        thought_match = re.search(r"Thought:\s*(.*)", text, re.IGNORECASE)
        action_match = re.search(r"Action:\s*([a-zA-Z0-9_]+)\s*\[(.*)\]", text)
        final_match = re.search(r"Final:\s*(.*)", text, re.IGNORECASE | re.DOTALL)
        return ParsedReply(
            thought=thought_match.group(1).strip() if thought_match else None,
            action_name=action_match.group(1).strip() if action_match else None,
            action_input=action_match.group(2).strip() if action_match else "",
            final_answer=final_match.group(1).strip() if final_match else None,
            raw=text,
        )

    def handle_user_input(self, user_input: str) -> str:
        """处理单轮用户输入，返回最终回复文本。"""
        self.logger.log_event("user_message", user_input)
        self.messages.append({"role": "user", "content": user_input})

        for _ in range(self.max_steps):
            reply_text = self._call_llm()
            parsed = self._parse_reply(reply_text)

            if parsed.thought:
                self.logger.log_event("thought", parsed.thought)

            if parsed.action_name:
                # 记录模型原始动作
                self.logger.log_event("action", f"{parsed.action_name}[{parsed.action_input}]")
                observation = self._execute_action(parsed.action_name, parsed.action_input)
                self.logger.log_event("observation", observation)

                # 将模型输出与观察结果加入上下文，继续下一轮
                self.messages.append({"role": "assistant", "content": reply_text})
                self.messages.append(
                    {
                        "role": "user",
                        "content": f"Observation: {observation}\n请继续输出 Thought/Action 或 Final。",
                    }
                )
                continue

            if parsed.final_answer:
                self.logger.log_event("final", parsed.final_answer)
                self.messages.append({"role": "assistant", "content": parsed.final_answer})
                return parsed.final_answer

            # 无法解析，直接返回模型原文，避免空转
            warning = "未解析到 Action 或 Final，模型回复可能不符合格式。"
            self.logger.log_event("warning", {"message": warning, "raw": reply_text})
            return reply_text or warning

        fallback = "已达到最大推理步数，无法给出完整答案，请调整问题或提高 max_steps。"
        self.logger.log_event("final", fallback)
        self.messages.append({"role": "assistant", "content": fallback})
        return fallback

    def _execute_action(self, action_name: str, action_input: str) -> str:
        """执行指定工具。"""
        tool = self.tool_map.get(action_name)
        if not tool:
            return f"未知的工具: {action_name}"
        try:
            return tool.run(action_input, self.workdir)
        except Exception as exc:  # noqa: BLE001
            return f"调用工具出错: {exc}"
