# -*- coding: utf-8 -*-
"""工具注册与执行模块。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import subprocess
from typing import Callable, Dict, List


def _safe_path(base: Path, relative: str) -> Path:
    """生成安全路径，避免跳出工作目录。"""
    target = (base / relative).resolve()
    if not str(target).startswith(str(base.resolve())):
        raise ValueError("禁止访问工作目录之外的路径")
    return target


def _truncate(text: str, limit: int = 4000) -> str:
    """限制输出长度，避免上下文过长。"""
    if len(text) <= limit:
        return text
    return text[:limit] + "\n...（输出已截断）"


@dataclass
class Tool:
    """工具抽象：名称、描述、执行函数。"""

    name: str
    description: str
    runner: Callable[[str, Path], str]

    def run(self, arguments: str, workdir: Path) -> str:
        return self.runner(arguments.strip(), workdir)


def list_dir(arg: str, base: Path) -> str:
    """列出指定目录的文件。"""
    path = _safe_path(base, arg or ".")
    if not path.exists() or not path.is_dir():
        return f"目录不存在: {path}"
    items = sorted(p.name for p in path.iterdir())
    return _truncate("\n".join(items))


def read_file(arg: str, base: Path) -> str:
    """读取文件内容。"""
    if not arg:
        return "请提供文件路径"
    path = _safe_path(base, arg)
    if not path.exists() or not path.is_file():
        return f"文件不存在: {path}"
    text = path.read_text(encoding="utf-8", errors="ignore")
    return _truncate(text)


def run_command(arg: str, base: Path) -> str:
    """运行 shell 命令（工作目录限制在项目内）。"""
    if not arg:
        return "请提供要执行的命令"
    try:
        result = subprocess.run(
            arg,
            cwd=base,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except subprocess.TimeoutExpired:
        return "命令超时"
    output_parts = []
    if result.stdout:
        output_parts.append(result.stdout.strip())
    if result.stderr:
        output_parts.append("stderr:\n" + result.stderr.strip())
    if not output_parts:
        output_parts.append("命令执行完成，无输出")
    return _truncate("\n".join(output_parts))


# 可扩展的工具列表
DEFAULT_TOOLS: List[Tool] = [
    Tool(
        name="list_dir",
        description="列出指定目录内容，参数为相对路径（默认当前目录）",
        runner=list_dir,
    ),
    Tool(
        name="read_file",
        description="读取文件内容，参数为相对路径",
        runner=read_file,
    ),
    Tool(
        name="run_command",
        description="执行 shell 命令，参数为命令字符串，工作目录被限制在项目根目录",
        runner=run_command,
    ),
]


def tool_prompt_block(tools: List[Tool]) -> str:
    """生成工具说明文本，供提示词使用。"""
    lines = ["可用工具："]
    for tool in tools:
        lines.append(f"- {tool.name}: {tool.description}")
    return "\n".join(lines)


def tool_registry(tools: List[Tool]) -> Dict[str, Tool]:
    """将工具列表转成字典，便于索引。"""
    return {tool.name: tool for tool in tools}
