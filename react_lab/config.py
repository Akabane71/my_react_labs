# -*- coding: utf-8 -*-
"""配置读取与校验模块。"""

from dataclasses import dataclass
import os
from typing import Optional


@dataclass
class AzureConfig:
    """Azure OpenAI 的连接配置。"""

    endpoint: str
    api_key: str
    deployment: str
    api_version: str
    model: Optional[str] = None

    @classmethod
    def from_env(cls) -> "AzureConfig":
        """从环境变量读取配置，缺失字段抛出异常。"""
        endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "")
        api_key = os.getenv("AZURE_OPENAI_API_KEY", "")
        deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "")
        api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2023-12-01-preview")
        model = os.getenv("AZURE_OPENAI_MODEL")  # 可选，自定义模型名
        config = cls(
            endpoint=endpoint,
            api_key=api_key,
            deployment=deployment,
            api_version=api_version,
            model=model,
        )
        config.validate()
        return config

    def validate(self) -> None:
        """校验配置合法性。"""
        missing = [
            name
            for name, value in [
                ("AZURE_OPENAI_ENDPOINT", self.endpoint),
                ("AZURE_OPENAI_API_KEY", self.api_key),
                ("AZURE_OPENAI_DEPLOYMENT", self.deployment),
                ("AZURE_OPENAI_API_VERSION", self.api_version),
            ]
            if not value
        ]
        if missing:
            raise ValueError(f"缺少 Azure OpenAI 配置: {', '.join(missing)}")
