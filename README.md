# 🚚 物流询价记录系统 (Logistics Quotation System)

一个基于 Streamlit 的智能物流询价记录与分析平台，支持自由文本 LLM 提取、手动录入、数据检索、统计分析和数据管理。

---

## ✨ 功能概览

| Tab | 功能 | 说明 |
|-----|------|------|
| 📝 **智能录入** | LLM 自由文本提取 | 粘贴邮件/聊天记录，自动提取客户、路线、价格等关键字段 |
| ✍️ **手动录入** | 表单录入 + 路线预览 | 手动填写询价信息，支持路线距离自动估算 |
| 📋 **记录列表** | 搜索/筛选/查看 | 多条件筛选，查看所有历史询价记录 |
| 📊 **数据分析** | 热门路线、最佳供应商、距离价格比 | 可视化统计图表 |
| 🗺️ **路线管理** | 路线增删查改 | 管理物流路线库 |
| ⚙️ **数据管理** | 编辑/删除/备份恢复 | **🆕** 支持修改错误数据，删除自动备份防误删 |

---

## 🆕 最近更新 (v1.1)

### 数据管理增强 — 备份与 CRUD

- ✅ **编辑功能**：支持在线修改询价记录、客户、供应商、路线的核心字段
- ✅ **备份机制**：删除任意记录前自动写入备份表，误删可恢复
- ✅ **恢复面板**：查看所有备份记录，一键恢复或永久删除
- ✅ **级联保护**：删除客户/供应商/路线时，关联的询价记录一并备份

---

## 🛠️ 技术栈

| 组件 | 技术 |
|------|------|
| Web 框架 | [Streamlit](https://streamlit.io/) |
| ORM / 数据库 | SQLAlchemy + SQLite |
| LLM 集成 | OpenAI / 兼容 API |
| 地图 / 地理编码 | OpenRouteService / OSM |
| 数据分析 | Pandas |

---

## 📦 安装与运行

### 1. 环境要求

- Python 3.10+
- pip / uv

### 2. 安装依赖

```bash
cd quotation_system
pip install -r requirements.txt
```

### 3. 配置环境变量

复制 `.env.example` 为 `.env`，填写必要配置：

```bash
cp .env.example .env
```

| 变量 | 说明 | 必填 |
|------|------|------|
| `OPENAI_API_KEY` | LLM API 密钥（智能录入用） | 可选 |
| `OPENAI_BASE_URL` | LLM API 地址 | 可选 |
| `ORS_API_KEY` | OpenRouteService API 密钥（路线距离估算） | 可选 |

### 4. 启动应用

```bash
streamlit run app.py
```

浏览器访问 `http://localhost:8501`。

---

## 📁 项目结构

```
quotation_system/
├── app.py                 # Streamlit 主应用（6 个 Tab）
├── database.py            # SQLAlchemy 数据模型 + CRUD 操作
├── config.py              # 配置管理（环境变量）
├── route_engine.py        # 路线解析 + 距离估算
├── llm_extractor.py       # LLM 自由文本提取
├── analytics.py           # 数据分析函数
├── geo_utils.py           # 地理编码工具
├── main.py                # CLI 入口
├── requirements.txt       # Python 依赖
├── .env.example           # 环境变量模板
├── .gitignore
├── data/                  # SQLite 数据库文件目录
├── plan_quotation/        # 规划相关子模块
└── README.md
```

---

## 🗄️ 数据库模型

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Customer   │     │    Route    │     │   Supplier   │
│  (customers) │     │  (routes)   │     │  (suppliers) │
└──────┬──────┘     └──────┬──────┘     └──────┬──────┘
       │                   │                   │
       └───────────────────┼───────────────────┘
                           │
                    ┌──────▼──────┐
                    │  Quotation  │
                    │ (quotations)│
                    └──────┬──────┘
                           │ (删除时自动备份)
                    ┌──────▼──────────────┐
                    │   *_backup 表 (×4)   │
                    │ 可恢复 或 永久删除     │
                    └─────────────────────┘
```

---

## 🔄 Git 工作流

本项目遵循 Git Flow 分支策略：

```bash
# 新功能开发
git checkout -b feature/xxx
# ... 开发 & 测试 ...
git checkout master
git merge feature/xxx
```

---

## 📄 License

MIT