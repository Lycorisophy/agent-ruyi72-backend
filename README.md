# ruyi72 - 如意智能 Agent

如意 Agent（ruyi72）是一款本地化的智能编程助手，灵感来自《西游记》中孙悟空的如意金箍棒和七十二变。

## 技术栈

- **后端**: Python + FastAPI + LangChain + LangGraph
- **LLM**: Ollama (qwen3.5:35b-a3b-q8_0-nothink)
- **向量库**: ChromaDB
- **前端**: Wails (Go) - Windows 桌面

## 快速开始

### 1. 安装依赖

```bash
cd agent-ruyi72-backend
pip install -r requirements.txt
```

### 2. 配置

编辑 `config/config.yaml`：

```yaml
ollama:
  base_url: "http://localhost:11434"
  model: "qwen3.5:35b-a3b-q8_0-nothink"
```

### 3. 启动

```bash
python main.py
```

服务器将在 http://localhost:8000 启动

### 4. API 文档

访问 http://localhost:8000/docs 查看交互式 API 文档

## API 端点

### 对话

- `POST /api/chat` - 发送消息
- `POST /api/chat/stream` - 流式响应
- `WebSocket /api/chat/ws` - WebSocket 对话
- `GET /api/chat/modes` - 列出 Agent 模式

### 工具

- `GET /api/tools` - 列出可用工具
- `POST /api/tools/execute` - 执行工具

### 记忆

- `GET /api/memory/search` - 搜索记忆
- `POST /api/memory` - 保存记忆
- `GET /api/memory/history/{session_id}` - 获取会话历史

### 会话

- `POST /api/sessions` - 创建会话
- `GET /api/sessions/{session_id}` - 获取会话
- `DELETE /api/sessions/{session_id}` - 删除会话

## Agent 模式

| 模式 | 说明 |
|------|------|
| general | 通用对话 |
| plan | 任务规划 |
| verify | 结果验证 |
| explore | 代码探索 |
| guide | 用户引导 |

## 项目结构

```
agent-ruyi72-backend/
├── src/
│   ├── api/          # API 层
│   ├── agents/       # Agent 实现
│   ├── graph/        # LangGraph 状态机
│   ├── tools/        # 工具系统
│   ├── middleware/   # 中间件
│   ├── memory/       # 记忆系统
│   ├── sandbox/      # 安全沙箱
│   ├── llm/          # LLM 接口
│   └── utils/        # 工具类
├── config/           # 配置文件
├── tests/            # 测试
└── main.py           # 入口
```

## License

MIT
