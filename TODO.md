# ruyi72 开发计划

> 如意智能 Agent 系统开发待办事项

---

## 当前版本：v1.0.0 ✅ (骨架完成)

### 已完成 ✅

- [x] 项目脚手架搭建
- [x] FastAPI 框架配置
- [x] 配置文件系统（YAML）
- [x] 日志系统
- [x] Ollama LLM 集成
- [x] 5 种 Agent 模式（General/Plan/Verify/Explore/Guide）
- [x] 工具系统（文件系统、执行、Web）
- [x] ChromaDB 记忆系统
- [x] API 路由（Chat/Tools/Memory/Session）
- [x] 轻量级本地模式（无认证）

---

## Phase 1: 核心功能完善

### LangGraph 状态机 ⏳
- [ ] 实现 ReAct 循环状态机
- [ ] 添加工具调用节点
- [ ] 实现条件边（判断是否完成）
- [ ] 添加循环检测和终止

### 工具增强
- [ ] Git 操作工具（Status/Diff/Commit/Log）
- [ ] Terminal 交互工具
- [ ] 文件树浏览工具
- [ ] 搜索增强（支持更多过滤器）

### 记忆系统增强
- [ ] 对话压缩（超出上下文窗口时）
- [ ] 项目级记忆（跨会话）
- [ ] 用户偏好学习

---

## Phase 2: 安全沙箱

### 沙箱实现
- [ ] 进程池隔离执行
- [ ] Docker 容器支持（可选）
- [ ] 资源限制（CPU/内存/超时）
- [ ] 白名单命令管理
- [ ] 文件系统路径限制
- [ ] 输出过滤和清理

### 安全审计
- [ ] 操作日志记录
- [ ] 危险操作拦截
- [ ] 审计日志查询

---

## Phase 3: 前端开发

### Wails 桌面应用
- [ ] 项目初始化（agent-ruyi72-frontend-win11）
- [ ] Chat UI 组件
- [ ] 文件树组件
- [ ] 终端输出组件
- [ ] 设置页面
- [ ] 主题切换（明/暗）

### 前后端集成
- [ ] WebSocket 实时通信
- [ ] 文件系统 API 集成
- [ ] 终端回显集成

---

## Phase 4: 用户体验

### 交互优化
- [ ] 流式输出优化
- [ ] 进度指示器
- [ ] 错误提示增强
- [ ] 代码高亮渲染

### 快捷功能
- [ ] 常用命令快捷键
- [ ] 命令历史
- [ ] 自动补全

---

## Phase 5: 高级特性

### Agent 能力增强
- [ ] 多 Agent 并行执行
- [ ] 子任务分解和调度
- [ ] 代码审查 Agent
- [ ] 文档生成 Agent

### 学习能力
- [ ] 项目上下文学习
- [ ] 用户偏好学习
- [ ] 代码风格适配

---

## 🛡️ Phase 6: 方案 B - 完整认证体系 ⏸️

> 预留功能，当前版本使用轻量级本地模式

### 用户管理
- [ ] 用户注册接口（POST /api/auth/register）
- [ ] 用户登录接口（POST /api/auth/login）
- [ ] 密码重置接口
- [ ] 用户信息管理（CRUD）

### 认证授权
- [ ] JWT Token 生成和验证
- [ ] Access Token / Refresh Token
- [ ] Token 刷新机制
- [ ] 权限控制中间件
- [ ] API 鉴权装饰器

### 数据模型
- [ ] 用户表设计（SQLite）
- [ ] 密码安全存储（bcrypt）
- [ ] 用户会话管理

### 对话记录策略
> **重要设计决策**：服务端默认不存储用户对话记录
- [ ] 本地优先：对话记录默认保存在客户端本地（SQLite）
- [ ] 主动备份：用户可主动选择备份会话到服务端
- [ ] 隐私优先：服务端不主动收集用户对话
- [ ] 可选恢复：从服务端恢复历史备份到本地

### 备份 API 设计（方案 B 完成后启用）
```python
# 主动备份会话到服务端
POST /api/backup
Body: {"session_id": "xxx", "export_format": "json|md"}
Headers: {"Authorization": "Bearer <token>"}

# 从服务端恢复备份到本地
GET /api/backup/{backup_id}
Headers: {"Authorization": "Bearer <token>"}

# 列出服务端备份
GET /api/backup
Headers: {"Authorization": "Bearer <token>"}

# 删除服务端备份
DELETE /api/backup/{backup_id}
Headers: {"Authorization": "Bearer <token>"}
```

### 实现文件
```
src/auth/
├── __init__.py
├── models.py          # 用户模型
├── jwt_handler.py    # JWT 处理
├── password.py       # 密码哈希
├── dependencies.py   # 鉴权依赖
└── routes/
    ├── __init__.py
    └── auth.py       # 认证路由
```

### API 设计
```python
# 注册
POST /api/auth/register
Body: {"username": "xxx", "password": "xxx"}

# 登录
POST /api/auth/login
Body: {"username": "xxx", "password": "xxx"}
Response: {"access_token": "...", "token_type": "bearer"}

# 受保护的端点示例
GET /api/sessions
Headers: {"Authorization": "Bearer <token>"}
```

---

## 注意事项

### 轻量级模式 vs 完整认证

| 特性 | 轻量级（当前） | 完整认证（方案B） |
|------|----------------|-------------------|
| 用户体验 | 即开即用 | 需要注册登录 |
| 数据隔离 | 无（共享） | 用户级隔离 |
| 适用场景 | 单用户桌面 | 多用户/网络部署 |
| 复杂度 | 简单 | 中等 |
| 推荐程度 | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |

### 切换说明
- 当前版本为轻量级模式，所有 API 无需认证
- 如需切换到方案 B，添加 `src/auth/` 模块并启用认证中间件
- 两种模式可以共存，通过配置开关切换

---

## 版本规划

| 版本 | 主要内容 | 目标 |
|------|---------|------|
| v1.0.0 | 骨架 + 基础功能 | ✅ 已完成 |
| v1.1.0 | LangGraph + 沙箱 | 开发中 |
| v1.2.0 | 前端 Wails | 规划中 |
| v2.0.0 | 完整功能 + 稳定版 | 规划中 |

---

*最后更新：2026-04-01*
