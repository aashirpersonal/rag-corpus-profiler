# 🔍 RAG Corpus Profiler

**The "Linter" for your Retrieval-Augmented Generation (RAG) Data Pipeline.**

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Status: Production](https://img.shields.io/badge/Status-Production-green)](https://github.com/)
[![Code Style: Black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

> **"Garbage In, Garbage Out."** — *Every AI Engineer, ever.*

**RAG Corpus Profiler** is a pre-flight audit tool for your vector database. Before you embed 100,000 documents into Pinecone, Weaviate, or ChromaDB, run this tool to visualize data health, detect security risks, and estimate costs.

---

## ⚡️ The Problem

Building RAG is easy. Curating the dataset is hard. Most RAG failures occur because the source data contains:

1. **Semantic Duplicates:** 5 different versions of the same policy, confusing the retrieval.
2. **PII Leaks:** API Keys, Emails, and Phone Numbers accidentally indexed.
3. **Low-Information Noise:** Headers, footers, and "Page 1 of 5" artifacts.
4. **Coverage Gaps:** User questions that the knowledge base *cannot* answer.

**RAG Corpus Profiler** solves this by auditing your raw files (JSON, DOCX, TXT) *before* ingestion.

---

## 🏗 Architecture

```mermaid
graph LR
    A[Raw Data\n.docx / .txt / .json] --> B(Ingestion Layer\nChunking)
    B --> C{Profiler Engine}
    C -->|Sentence Transformers| D[Semantic Dedup]
    C -->|Regex Engine| E[PII Scanner]
    C -->|Heuristics| F[Quality Scorer]
    C -->|Query Matching| G[Coverage Analyzer]
    D & E & F & G --> H[HTML Dashboard\n& ROI Report]
    D & E & F & G --> I[CI/CD Exit Code]
```

---

## 🚀 Key Features

| Feature | Description | Business Impact |
|---------|-------------|-----------------|
| **💰 ROI Calculator** | Identifies redundant tokens used by duplicate chunks. | **Reduces embedding costs by 15-30%.** |
| **🛡️ PII Gatekeeper** | Scans for Emails, Phone Numbers, and Secrets (AWS/OpenAI Keys). | **Prevents GDPR violations and security leaks.** |
| **👯 Semantic Dedup** | Uses `all-MiniLM-L6-v2` to find chunks that *mean* the same thing, even if worded differently. | **Improves retrieval accuracy.** |
| **🕵️ Gap Analysis** | Compares your docs against a list of `queries.txt` to find "Blind Spots." | **Validates product utility before deployment.** |
| **📄 Format Agnostic** | Ingests **Word Docs (.docx)**, **Text (.txt)**, and **JSON**. | **Works with real-world enterprise data.** |

---
![Report Preview](report.png)
## 🛠 Installation

Requires Python 3.9+ and PyTorch (automatically installed).

```bash
# Clone the repository
git clone https://github.com/aashirpersonal/rag-corpus-profiler.git
cd rag-corpus-profiler

# Install in editable mode
pip install -e .
```

---

## 📖 Usage Guide

The tool comes with a CLI command `rag-profile`.

### 1. Basic Audit (The "Hello World")

Scan a Word document for quality issues and generate a report.

```bash
rag-profile documents/employee_handbook.docx --out report.html
```

> **Output:** Opens an interactive HTML dashboard showing quality scores and PII risks.

### 2. The "Coverage Gap" Analysis

Check if your dataset actually answers your users' questions.

```bash
# 1. Create a file with sample questions (one per line)
echo "What is the refund policy?" > queries.txt
echo "How do I reset my password?" >> queries.txt

# 2. Run the profiler
rag-profile knowledge_base.json --queries queries.txt
```

> **Output:** The report will highlight "Blind Spots" (Questions with no matching documents).

### 3. CI/CD Strict Mode (The "Gatekeeper")

Use this in your GitHub Actions or Jenkins pipeline. It returns an **exit code 1** if PII is found or duplicates exceed 20%, breaking the build to prevent bad data from reaching production.

```bash
rag-profile data_dump.json --strict

# Output if risky:
# ❌ CI/CD FAILED: Sensitive PII detected in strict mode.
```

---

## 📊 Understanding the Report

The tool generates a standalone HTML file (`report.html`).

* **ROI & Savings:** Shows `Total Tokens` vs `Wasted Tokens`. Show this to your manager to prove cost savings.
* **Severity Table:** Automatically sorts findings.
  * 🔴 **SENSITIVE:** Must fix immediately (PII/Secrets).
  * 🟥 **GAP:** User intent not covered by data.
  * 🟧 **DUPLICATE:** Wasted tokens/storage.
  * 🟨 **LOW_QUALITY:** Noise (headers, footers).

---

## ⚙️ Configuration

| Argument | Default | Description |
|----------|---------|-------------|
| `path` | *Required* | Path to input file (`.json`, `.txt`, `.docx`). |
| `--out` | `report.html` | Filename for the HTML dashboard. |
| `--queries` | `None` | Path to a `.txt` file of user questions for Gap Analysis. |
| `--threshold` | `0.85` | Cosine similarity threshold (0.0-1.0). Lower to 0.75 for stricter deduplication. |
| `--strict` | `False` | Enable CI/CD mode. Fails build on PII or High Duplication. |

---

## 👩‍💻 Who is this for?

* **AI Engineers:** To debug why their RAG retrieval is failing (usually because of noise).
* **ML Ops:** To set up automated quality gates in the data pipeline.
* **Compliance Teams:** To audit datasets for PII before they are sent to OpenAI/Anthropic.
* **Product Managers:** To verify if the knowledge base covers the necessary user intents.

---

## 🗺 Roadmap

- [ ] PDF Parsing support (via `pypdf` or `unstructured`).
- [ ] Custom Embedding Model selection (currently defaults to `all-MiniLM-L6-v2`).
- [ ] "Fix it" mode: Automatically remove duplicates and redact PII in a new output file.

---

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.