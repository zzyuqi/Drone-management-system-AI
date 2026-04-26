# 无人机管理智能助手

基于 MiniMax-M2.7 大模型的无人机管理问答系统，支持知识库问答和数据库查询。

## 功能特性

- 🤖 **AI 对话**：基于 MiniMax-M2.7 模型的智能对话
- 📚 **知识库问答**：内置无人机相关知识，支持关键词匹配检索
- 🗄️ **数据库查询**：自动将自然语言转换为 SQL 查询数据库
- 💬 **Web 界面**：美观的支持 iframe 嵌入的 Web 界面
- 📋 **常见问题侧边栏**：预设常见问题快速入口

## 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/zzyuqi/Drone-management-system-AI.git
cd Drone-management-system-AI
```

### 2. 配置 API Key

将 `.env.example` 复制为 `.env`，并填入你的 MiniMax API Key：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```
MINIMAX_API_KEY=your_api_key_here
```

### 3. 安装依赖

```bash
pip install flask requests pandas
```

### 4. 运行服务

```bash
python aipro.py
```

访问 http://127.0.0.1:6789 即可使用。

## 项目结构

```
.
├── aipro.py              # Web 应用主入口
├── config.py             # 配置文件
├── minimax_client.py     # MiniMax API 客户端
├── knowledge_base.py     # 知识库管理模块
├── db_manager.py         # 数据库管理模块
├── knowledge_data.json   # 知识库数据
├── .env.example          # 环境变量模板
├── .gitignore            # Git 忽略文件
└── README.md             # 本文档
```

## 修改知识库

知识库数据存储在 `knowledge_data.json` 文件中。

### 知识库格式

```json
{
  "knowledge_base": [
    {
      "id": "唯一ID",
      "question": "常见问题",
      "answer": "标准回答",
      "keywords": ["关键词1", "关键词2"],
      "category": "分类名称"
    }
  ]
}
```

### 添加新知识条目的步骤

1. 打开 `knowledge_data.json` 文件

2. 在 `knowledge_base` 数组中添加新对象：

```json
{
  "id": "19",
  "question": "新问题是什么",
  "answer": "新问题的标准回答内容",
  "keywords": ["关键词1", "关键词2", "相关词"],
  "category": "所属分类"
}
```

3. 保存文件

### 字段说明

| 字段 | 必填 | 说明 |
|------|------|------|
| id | 是 | 唯一标识符，建议使用递增数字 |
| question | 是 | 用户可能提问的问题 |
| answer | 是 | AI 应该回答的标准内容 |
| keywords | 是 | 用于匹配的关键词列表 |
| category | 否 | 知识分类（如：无人机档案、飞手管理等） |

### 示例

添加一条关于无人机续航的问题：

```json
{
  "id": "19",
  "question": "无人机的续航时间是多久",
  "answer": "不同型号无人机续航时间不同：\n- 消费级（如 Mini 4 Pro）：约45分钟\n- 工业级（如 Matrice 350 RTK）：约55分钟\n- 植保机（如 Agras T50）：约22分钟",
  "keywords": ["续航", "飞行时间", "时间", "多久"],
  "category": "无人机档案"
}
```

### 注意事项

1. **关键词匹配**：系统会基于关键词进行匹配，确保关键词覆盖用户可能的问法
2. **分类管理**：合理的分类有助于组织知识库，但不影响匹配结果
3. **答案格式**：答案支持换行，使用 `\n` 换行符
4. **JSON 格式**：请确保 JSON 格式正确，保存前建议用 JSON 验证器检查

## API 接口

### 对话接口

```
POST /api/chat
Content-Type: application/json

{
  "message": "用户问题",
  "session_id": "会话ID（可选）"
}
```

响应：

```json
{
  "success": true,
  "response": "AI 回复内容",
  "think": "思考过程（如果有）",
  "used_knowledge": true
}
```

### 清空对话历史

```
POST /api/clear
Content-Type: application/json

{
  "session_id": "会话ID"
}
```

### 健康检查

```
GET /api/health
```

## 配置说明

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| MINIMAX_API_KEY | MiniMax API Key | （必填） |

### 知识库配置（config.py）

```python
KNOWLEDGE_BASE_FILE = "knowledge_data.json"  # 知识库文件路径
KNOWLEDGE_TOP_K = 3                           # 返回最相关的 K 条知识
KNOWLEDGE_THRESHOLD = 0.1                     # 匹配分数阈值
```

## 常见问题

### Q: API Key 从哪里获取？

A: 需要从 MiniMax 平台申请 API Key。访问 https://platform.minimax.chat/ 注册并申请。

### Q: 如何嵌入到其他页面？

A: 由于配置了 `after_request` 移除了 X-Frame-Options 和 CSP 头，可以直接通过 iframe 嵌入：

```html
<iframe src="http://your-server:6789" width="100%" height="800"></iframe>
```

### Q: 如何添加更多无人机数据？

A: 可以修改 `db_manager.py` 中的 Excel 加载逻辑，或直接编辑 `drone_knowledge.db` 数据库。

### Q: 对话历史不保存？

A: 当前版本对话历史存储在内存中，重启服务后会清空。如需持久化，可对接 Redis。
