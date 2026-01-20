# -*- coding: utf-8 -*-
"""Agent 过程的 JSON 日志记录模块。"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List


class AgentLogger:
    """负责记录会话中的事件并写入 JSON 文件。"""

    def __init__(self, log_dir: Path, session_id: str, meta: Dict[str, Any] | None = None) -> None:
        self.log_dir = log_dir
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.session_id = session_id
        self.path = self.log_dir / f"{session_id}.json"
        self.data: Dict[str, Any] = {
            "session_id": session_id,
            "created_at": datetime.utcnow().isoformat() + "Z",
            "events": [],
        }
        if meta:
            self.data.update(meta)
        self._flush()

    def log_event(self, event_type: str, content: Any, **extra: Any) -> None:
        """追加一条事件，包含时间戳，立刻刷盘。"""
        event = {
            "type": event_type,
            "content": content,
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }
        event.update(extra)
        self.data.setdefault("events", []).append(event)
        self._flush()

    def _flush(self) -> None:
        """写入 JSON 文件。"""
        with self.path.open("w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def to_dict(self) -> Dict[str, Any]:
        """返回当前日志数据。"""
        return self.data

    def events(self) -> List[Dict[str, Any]]:
        """方便测试或可视化的事件读取。"""
        return self.data.get("events", [])
