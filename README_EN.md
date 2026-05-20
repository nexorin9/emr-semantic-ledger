# Cross-Vendor EMR Semantic Ledger

## Project Overview

Cross-Vendor EMR Semantic Ledger (EMR Semantic Ledger) is a tool for hospital IT departments to resolve field semantic equivalence across different HIS/EMR system vendors.

**Core Scenario**: When a hospital migrates from HIS-A to HIS-B, IT engineers need to verify source-to-target field semantic mappings field by field. This tool takes field definitions (CSV/Excel/JSON) from both systems as input, and outputs a semantic equivalence matrix with conflict reports for pre-migration sign-off.

## Core Features

1. **Field Definition Parsing**: Supports CSV/Excel/JSON field definition parsing
2. **Semantic Equivalence Scoring**: Dual-track scoring with rule engine + RAG, outputting 0–1 equivalence scores
3. **Conflict Matrix Generation**: Generates field mapping conflict matrix, marking semantic conflicts, missing mappings, and ambiguous fields
4. **Sign-off Sheet PDF Export**: Generates sign-off confirmation sheets for workflow-based signatures
5. **Web Interface**: Field matrix visualization with conflict highlighting, one-click PDF export

## Tech Stack

- **Backend**: Python 3.10+, FastAPI, sentence-transformers, FAISS, Pydantic, ReportLab
- **Frontend**: React 18, TypeScript, Vite
- **Data**: Pandas, NumPy, scikit-learn

## Directory Structure

```
emr-semantic-ledger/
├── src/
│   ├── data/                # Data collection/parsing
│   │   ├── parser.py        # CSV/Excel/JSON field parser
│   │   └── validator.py     # Data contract validation
│   ├── engine/              # Business rules/analysis engine
│   │   ├── rag_kb.py        # RAG knowledge base
│   │   ├── rag_retriever.py # RAG retrieval augmentation
│   │   ├── rule_dsl.py      # Rule DSL
│   │   ├── rule_kb.py       # Rule knowledge base
│   │   └── equivalence_scorer.py  # Semantic equivalence scoring
│   ├── output/              # Output/report generation
│   │   ├── matrix_generator.py  # Conflict matrix generation
│   │   └── pdf_signer.py    # Sign-off sheet PDF
│   ├── api/
│   │   └── server.py        # FastAPI service
│   └── cli.py               # CLI entry point
├── web/                     # Node.js frontend
│   └── src/
│       ├── index.tsx        # Web entry point
│       ├── App.tsx          # Main application component
│       ├── FieldMatrix.tsx  # Field mapping matrix
│       ├── SignoffExport.tsx # Sign-off sheet export
│       └── api/
│           └── client.ts    # API client
├── data/                    # Sample data
│   ├── source_fields_hisa.csv
│   ├── target_fields_hisb.csv
│   ├── knowledge_base.json
│   └── rules.json
├── tests/                   # Tests
├── docs/                    # Documentation
├── requirements.txt         # Python dependencies
└── package.json             # Node.js dependencies
```

## Installation

### Python Dependencies

```bash
pip install -r requirements.txt
```

### Node.js Dependencies

```bash
cd web
npm install
```

## Usage

### Method 1: Command Line

```bash
# End-to-end execution
python -m src.cli e2e --source data/source_fields_hisa.csv --target data/target_fields_hisb.csv --pdf output/signoff.pdf

# Parse field definitions only
python -m src.cli parse --source data/source_fields_hisa.csv --target data/target_fields_hisb.csv

# Generate conflict matrix only
python -m src.cli score --matrix output/conflict_matrix.json

# Generate sign-off sheet PDF only
python -m src.cli pdf --output output/signoff.pdf
```

### Method 2: Web Interface

1. Start FastAPI server: `cd emr-semantic-ledger && uvicorn src.api.server:app --host 127.0.0.1 --port 8000`
2. Start web frontend: `cd emr-semantic-ledger/web && npm run dev`
3. Open http://localhost:5173, upload source/target system field definition CSV
4. View conflict matrix (red highlighted rows)
5. Click "Export PDF" to download sign-off sheet

### Method 3: REST API

- `POST /api/parse` - Parse field definitions
- `POST /api/score` - Semantic equivalence scoring
- `GET /api/matrix` - Get conflict matrix
- `GET /api/signoff/pdf` - Generate sign-off sheet PDF

## Demo Path

1. Prepare two field definition CSVs (source and target systems)
2. Run `python -m src.cli e2e --source <sourceCSV> --target <targetCSV> --pdf output/signoff.pdf`
3. Check conflict entries in `output/conflict_matrix.csv` (expected ≥ 3 entries)
4. Verify `output/signoff.pdf` contains signature fields

## Target Users

- Hospital IT department engineers
- HIS/EMR implementation engineers
- Medical informatization project managers

## License

MIT License

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
