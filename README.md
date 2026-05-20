# 跨厂商病历语义对照台账

## 项目简介

跨厂商病历语义对照台账（EMR Semantic Ledger）是一款面向医院信息科的辅助工具，用于解决不同厂商 HIS/EMR 系统之间字段语义等价性判断的问题。

**核心场景**：当医院需要从 HIS-A 迁移至 HIS-B 时，信息科工程师需要逐字段确认源系统与目标系统的语义对应关系。本工具输入源/目标系统的字段定义（CSV/Excel/JSON），输出语义等价矩阵与冲突报告，供迁移前会签确认。

## 核心功能

1. **字段定义解析**：支持 CSV/Excel/JSON 格式的字段定义解析
2. **语义等价评分**：规则引擎 + RAG 双轨评分，输出 0-1 等价分数
3. **冲突矩阵生成**：生成字段对照冲突矩阵，标注语义冲突、缺失映射、歧义字段
4. **会签单 PDF 导出**：生成可流转签字的会签确认单
5. **Web 交互界面**：字段矩阵可视化，冲突高亮，一键导出 PDF

## 技术栈

- **后端**：Python 3.10+，FastAPI，sentence-transformers，FAISS，Pydantic，ReportLab
- **前端**：React 18，TypeScript，Vite
- **数据**：Pandas，NumPy，scikit-learn

## 目录结构

```
emr-semantic-ledger/
├── src/
│   ├── data/                # 数据采集/解析
│   │   ├── parser.py        # CSV/Excel/JSON 字段解析
│   │   └── validator.py     # 数据契约校验
│   ├── engine/              # 业务规则/分析引擎
│   │   ├── rag_kb.py        # RAG 知识库
│   │   ├── rag_retriever.py # RAG 检索增强
│   │   ├── rule_dsl.py      # 规则 DSL
│   │   ├── rule_kb.py       # 规则知识库
│   │   └── equivalence_scorer.py  # 语义等价评分
│   ├── output/              # 输出/报告生成
│   │   ├── matrix_generator.py  # 冲突矩阵生成
│   │   └── pdf_signer.py    # 会签单 PDF
│   ├── api/
│   │   └── server.py        # FastAPI 服务
│   └── cli.py               # CLI 入口
├── web/                     # Node.js 前端
│   └── src/
│       ├── index.tsx        # Web 入口
│       ├── App.tsx          # 主应用组件
│       ├── FieldMatrix.tsx  # 字段对照矩阵
│       ├── SignoffExport.tsx # 会签单导出
│       └── api/
│           └── client.ts    # API 客户端
├── data/                    # 样例数据
│   ├── source_fields_hisa.csv
│   ├── target_fields_hisb.csv
│   ├── knowledge_base.json
│   └── rules.json
├── tests/                   # 测试
├── docs/                    # 文档
├── requirements.txt         # Python 依赖
└── package.json             # Node.js 依赖
```

## 安装

### Python 依赖

```bash
pip install -r requirements.txt
```

### Node.js 依赖

```bash
cd web
npm install
```

## 使用方式

### 方式一：命令行

```bash
# 端到端执行
python -m src.cli e2e --source data/source_fields_hisa.csv --target data/target_fields_hisb.csv --pdf output/signoff.pdf

# 仅解析字段定义
python -m src.cli parse --source data/source_fields_hisa.csv --target data/target_fields_hisb.csv

# 仅生成冲突矩阵
python -m src.cli score --matrix output/conflict_matrix.json

# 仅生成会签单 PDF
python -m src.cli pdf --output output/signoff.pdf
```

### 方式二：Web 界面

1. 启动 FastAPI 服务：`cd emr-semantic-ledger && uvicorn src.api.server:app --host 127.0.0.1 --port 8000`
2. 启动 Web 前端：`cd emr-semantic-ledger/web && npm run dev`
3. 访问 http://localhost:5173，上传源/目标系统字段定义 CSV
4. 查看冲突矩阵（红色高亮行）
5. 点击「导出 PDF」下载会签单

### 方式三：REST API

- `POST /api/parse` - 解析字段定义
- `POST /api/score` - 语义等价评分
- `GET /api/matrix` - 获取冲突矩阵
- `GET /api/signoff/pdf` - 生成会签单 PDF

## 演示路径

1. 准备两套字段定义 CSV（源系统与目标系统）
2. 运行 `python -m src.cli e2e --source <源CSV> --target <目标CSV> --pdf output/signoff.pdf`
3. 检查 `output/conflict_matrix.csv` 中的冲突条目（预期 ≥ 3 条）
4. 检查 `output/signoff.pdf` 包含签字栏

## 适用对象

- 医院信息科工程师
- HIS/EMR 实施工程师
- 医疗信息化项目管理人员

## 许可

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |