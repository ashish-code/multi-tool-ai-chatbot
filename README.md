<div align="center">
  <img src="docs/banner.svg" alt="Multi-Tool AI Chatbot — LangGraph agent with baseline RAG, multi-agent consensus, and DeepSeek" width="100%">
</div>
# Multi-Tool AI Chatbot

A **LangGraph-orchestrated AI agent** with three progressively sophisticated variants: a baseline RAG chatbot, a **Multi-Agent Consensus Protocol (MCP)** resolver for conflicting knowledge sources, and a **DeepSeek LLM** variant with HuggingFace embeddings. Uses a corporate knowledge base (employees, projects, reports) as the demo domain.

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://python.org)
[![LangChain](https://img.shields.io/badge/LangChain-0.2%2B-green)](https://langchain.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.1%2B-orange)](https://langchain-ai.github.io/langgraph/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

---

## System Variants

```mermaid
graph TD
    U[User Query] --> A

    subgraph "Variant 1 — Baseline"
        A[LangGraph Workflow] --> B[OpenAI GPT-3.5]
        B --> C[FAISS Vector Search]
        C --> D[Pandas Agent\nEmployee Data]
        D --> E[DuckDuckGo Search]
    end

    subgraph "Variant 2 — MCP"
        F[Agent 1\nEmployee KB] --> H[MCP Resolver\nConsensus Vote]
        G[Agent 2\nProject KB] --> H
        H --> I[Conflict Detection\n+ Resolution]
    end

    subgraph "Variant 3 — DeepSeek"
        J[DeepSeek LLM] --> K[HuggingFace Embeddings]
        K --> L[FAISS + PDF + Text]
    end

    U --> F
    U --> J
```

| Variant | File | LLM | Embedding | Key Feature |
|---|---|---|---|---|
| Baseline | `agent_system.py` | GPT-3.5-turbo | OpenAI | RAG + Pandas + web search |
| MCP | `agent_system_mcp.py` | GPT-3.5-turbo | OpenAI | Multi-agent consensus on conflicts |
| DeepSeek | `agent_system_deepseek.py` | DeepSeek | HuggingFace | Open-weight LLM alternative |

---

## Project Structure

```
.
├── agent_system.py               # Variant 1: baseline LangGraph RAG agent
├── agent_system_mcp.py           # Variant 2: Multi-Agent Consensus Protocol
├── agent_system_deepseek.py      # Variant 3: DeepSeek LLM + HuggingFace
├── generate_data.py              # Generates synthetic employee/project demo data
├── generate_conflict_data.py     # Generates intentionally conflicting data (for MCP demo)
├── .env.example                  # API key template
└── requirements.txt
```

---

## Quick Start

### 1. Install dependencies

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure API keys

```bash
cp .env.example .env
# Edit .env and add your API keys
```

### 3. Generate demo data

```bash
python generate_data.py           # Creates employees.xlsx, projects.xlsx, etc.
python generate_conflict_data.py  # Creates conflicting version for MCP demo
```

### 4. Run a variant

```bash
# Baseline RAG agent (Gradio UI on http://localhost:7860)
python agent_system.py

# MCP consensus resolver
python agent_system_mcp.py

# DeepSeek variant (Gradio UI on http://localhost:7860)
python agent_system_deepseek.py
```

---

## What Each Variant Demonstrates

### Variant 1 — Baseline
Standard LangGraph workflow with tool routing:
- **FAISS vector search** over employee profiles and project reports
- **Pandas DataFrame agent** for structured employee queries
- **DuckDuckGo web search** for real-time information

### Variant 2 — MCP (Multi-Agent Consensus Protocol)
Two specialised agents query separate knowledge bases independently, then a **MCP resolver** detects conflicts and produces a consensus answer. Demonstrates:
- Parallel agent execution
- Conflict detection between sources
- Weighted consensus resolution

### Variant 3 — DeepSeek
Drop-in replacement using **DeepSeek LLM** with **HuggingFace sentence-transformers** for embeddings — no OpenAI dependency. Shows portability of the LangGraph architecture to open-weight models.

---

## Environment Variables

| Variable | Required For | Description |
|---|---|---|
| `OPENAI_API_KEY` | Variants 1 & 2 | OpenAI API key |
| `DEEPSEEK_API_KEY` | Variant 3 | DeepSeek API key |

---

## License

MIT © 2026 Ashish Gupta
