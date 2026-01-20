# 需求回顾
- 在 CLI 上与我交流的 Chat Bot，可调用本地工具（ReAct 模式）。
- 记录思考/行动/观察/最终回答为 JSON，便于可视化。
- 使用 Azure GPT；实现前写中文思考文档（见 docs/实现思路.md）。
- HTML/JS/CSS 简单实现可视化，可使用 CDN，无需 Node 构建。
- 代码：Python，中文注释，模块化，可维护。

# 快速开始
1. 安装依赖（使用 uv）：
   ```bash
   uv pip install -e .
   ```
2. 配置 Azure 环境变量：
   - `AZURE_OPENAI_ENDPOINT`
   - `AZURE_OPENAI_API_KEY`
   - `AZURE_OPENAI_DEPLOYMENT`
   - `AZURE_OPENAI_API_VERSION`（默认 2023-12-01-preview，可缺省）
   - 可选：`AZURE_OPENAI_MODEL`（自定义模型名，默认等于 deployment）
3. 启动 CLI（默认使用当前目录为工具工作目录，日志输出到 logs/）：
   ```bash
   python main.py chat --max-steps 5 --workdir .
   # Windows 上如未映射 python，可使用：py main.py chat
   ```
   输入 `exit`/`quit` 退出。

# 功能说明
- ReAct Agent（react_lab/agent.py）
  - 提示词内置工具列表，模型输出 Thought/Action/Final。
  - 支持的工具：`list_dir`、`read_file`、`run_command`，限制在工作目录内执行。
  - 每轮最多 `max_steps` 次工具调用，超限给出保底提示。
- JSON 日志（react_lab/logger.py）
  - 日志文件默认保存在 `logs/session-时间戳.json`。
  - 事件类型：`user_message`、`thought`、`action`、`observation`、`final`、`warning`。
- CLI（react_lab/cli.py）
  - 选项：`--log-dir`、`--max-steps`、`--workdir`、`--session`、`--model`。
  - 默认脚本入口：`react-lab`（pyproject scripts）或 `python main.py`。

# 可视化
- 打开 `visualizer/index.html`，选择日志文件或粘贴 JSON 即可播放。
- 时间线逐步高亮事件，支持播放/暂停/重置，无需额外构建工具。

# 项目结构
- `react_lab/`：核心代码（Agent、工具、配置、日志、CLI）。
- `docs/实现思路.md`：实现思路与架构说明（中文）。
- `visualizer/index.html`：日志可视化页面。
- `logs/`：默认日志输出目录（已在 .gitignore）。

# 日志格式示例
```json
{
  "session_id": "session-20240120150000",
  "created_at": "2024-01-20T15:00:00Z",
  "model": "gpt-35-turbo",
  "events": [
    {"type": "user_message", "content": "帮我看看目录", "timestamp": "..."},
    {"type": "thought", "content": "需要列出目录", "timestamp": "..."},
    {"type": "action", "content": "list_dir[.]", "timestamp": "..."},
    {"type": "observation", "content": "README.md\nmain.py", "timestamp": "..."},
    {"type": "final", "content": "目录里有 README.md、main.py ...", "timestamp": "..."}
  ]
}
```
