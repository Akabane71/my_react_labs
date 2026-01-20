# -*- coding: utf-8 -*-
"""命令行入口，驱动交互式 Agent。"""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
import sys

import typer
from rich.console import Console
from rich.prompt import Prompt

from .agent import ReActAgent
from .config import AzureConfig
from .logger import AgentLogger

app = typer.Typer(help="基于 Azure GPT 的 ReAct CLI 助手")
console = Console()


def _build_session_id(custom: str | None = None) -> str:
    """生成会话 ID。"""
    if custom:
        return custom
    return f"session-{datetime.now().strftime('%Y%m%d%H%M%S')}"


@app.command()
def chat(
    log_dir: Path = typer.Option(Path("logs"), help="日志输出目录"),
    max_steps: int = typer.Option(5, help="单轮允许的最大工具调用步数"),
    workdir: Path = typer.Option(Path.cwd(), help="Agent 工具的工作目录"),
    session: str | None = typer.Option(None, help="自定义会话 ID"),
    model: str | None = typer.Option(None, help="覆盖默认模型/部署名"),
) -> None:
    """启动交互式对话。"""
    if not workdir.exists():
        console.print(f"[red]工作目录不存在[/red]: {workdir}")
        raise typer.Exit(code=1)  # noqa: B904
    workdir = workdir.resolve()

    try:
        config = AzureConfig.from_env()
    except ValueError as exc:  # 配置缺失
        console.print(f"[red]配置错误[/red]: {exc}")
        raise typer.Exit(code=1)  # noqa: B904

    if model:
        config.model = model
    session_id = _build_session_id(session)
    logger = AgentLogger(
        log_dir=log_dir,
        session_id=session_id,
        meta={"model": model or config.model or config.deployment},
    )
    agent = ReActAgent(
        config=config,
        logger=logger,
        workdir=workdir,
        max_steps=max_steps,
    )

    console.print(f"[bold cyan]开始对话，会话ID: {session_id}[/bold cyan]")
    console.print("输入 exit/quit 退出。")

    while True:
        try:
            user_input = Prompt.ask("[yellow]你[/yellow]")
        except (EOFError, KeyboardInterrupt):
            console.print("\n[red]已退出[/red]")
            break

        if user_input.strip().lower() in {"exit", "quit"}:
            console.print("[red]结束对话[/red]")
            break
        if not user_input.strip():
            continue

        reply = agent.handle_user_input(user_input.strip())
        console.print(f"[green]Agent[/green]: {reply}")


def main() -> None:
    """作为脚本的入口。"""
    app()


if __name__ == "__main__":
    sys.exit(main())
