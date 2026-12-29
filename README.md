<img width="950" height="530" alt="Screenshot 2026-12-26 at 8 28 39 PM" src="https://github.com/user-attachments/assets/c9798268-8187-49fe-b852-6d237c781208" />

# Notion RAG Assistant

[![Language](https://img.shields.io/badge/language-Korean-green.svg)](README.ko.md)

A RAG agent app based on User's Notion database pages.

## 📌 Project Overview

- Developed a personal document search agent powered by a local LLM to reduce external API costs and avoid transferring sensitive data to external services.
- Introduced a RAG evaluation system using Ragas to quantitatively compare and evaluate answer quality across different models.

- **Development Period**: 3 Days

## ✨ Key Features

**Question-based Document Search**

- Generates answers by embedding user queries and retrieving the most relevant documents from a vector database built through data collection, parsing, and indexing.

## 🛠 Tech Stack

| Layer | Stacks |
| :--- | :--- |
| **Language** | Python 3.12 |
| **GUI** | PySide6 |
| **Data Ingestion** | Notion API, LangChain |
| **Embedding & Vector Store** | Ollama Embeddings (Qwen3-Embedding:4b), ChromaDB |
| **Answer Generation** | Ollama, LangChain (ChatOllama), Gemma3:12b |
| **Evaluation** | RAGAS, Qwen3:8b (Judge LLM), Hugging Face BGE-M3 |

## Project Structure

```text
├── data/                          # Notion data exports, evaluation dataset, and results
├── chroma_db/                     # Chroma vector database
├── src/
│   ├── evaluation/
│   │   └── evaluate_rag.py        # Ragas evaluation script
│   ├── generation/
│   │   └── rag_chain.py           # Answer generation using retrieved context
│   ├── ingestion/
│   │   ├── notion_crawler.py      # Notion API crawler
│   │   ├── document_loader.py     # Convert JSON data into LangChain documents
│   │   ├── text_splitter.py       # Split documents into chunks
│   │   └── vector_store.py        # Generate embeddings and store them in Chroma
│   ├── retrieval/
│   │   └── retriever.py           # Similarity search
│   └── ui                         # GUI App
│       ├── main_window.py
│       ├── styles
│       │   └── notion_light.qss
│       ├── theme.py
│       ├── widgets.py
│       └── workers.py
│   ├── main.py                    
│   └── paths.py                   # Project root and data paths
├── .env                           # Local environment variables (create manually, excluded from Git)
└── requirements.txt
```

- `data/` and `chroma_db/` store collected data and generated artifacts.
- `notion_crawler.py` can be used to generate the JSON files required for conversion into LangChain Documents.

## Prerequisites

- Python 3.12 (recommended)
- [Ollama](https://ollama.com/) installed and running
- A Notion Integration token and access permissions for the target database

### Virtual Environment and Package Installation

- Run the following commands from the repository root.
- `requirements.txt` includes dependencies required for RAG execution and evaluation.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Ollama Model Setup

- Download the models used by the project.
- The interactive application uses `gemma3:12b` for answer generation and `qwen3-embedding:4b` for embeddings.
- For evaluation, `qwen3:14b` and `gemma3:12b` are compared as answer generation models, while `qwen3:8b` is used as the judge model.

```bash
ollama pull gemma3:12b
ollama pull qwen3-embedding:4b
ollama pull qwen3:14b
ollama pull qwen3:8b
```

## Environment Variables

- Create a `.env` file in the repository root and configure your Notion credentials.

## Execution Workflow

- Run commands with the `src/` directory as the current working directory.
- Using Python's module execution (`-m`) ensures consistent import paths for `paths`, `ingestion`, and `retrieval`.

### 1. Notion Data Collection

- Run the following command from the repository root:

```bash
cd src
python -m ingestion.notion_crawler
```

- `data/notion_pages.json`: Page metadata
- `data/notion_blocks.json`: Page and block contents

### 2. Document Indexing

- Comment out the existing `main` function and uncomment the previously commented-out indexing code before execution.
- Documents are loaded page by page and split into chunks with a chunk size of 800 characters and an overlap of 120 characters.
- Embeddings and ChromaDB data are stored in the `chroma_db/` directory at the repository root.

### 3. Interactive Queries

- After indexing is complete, run the application from the `src/` directory.

```bash
# GUI
python main.py
```

```bash
# CLI
python main.py --cli
```

- Enter a question to retrieve the top 4 relevant documents and generate an answer.

### 4. Ragas Evaluation

- Prepare `data/evaluation_dataset.json` and run the following command from the `src/` directory.

```bash
python -m evaluation.evaluate_rag
```

- Evaluation results are saved to `data/ragas_results.csv`.

Evaluation metrics:

- `context_precision`: Evaluates whether relevant documents are ranked near the top of the retrieval results.
- `context_recall`: Measures whether the retrieved context contains all the key information needed to produce the correct answer.
- `faithfulness`: Measures how faithfully the generated answer reflects the retrieved context to detect potential hallucinations.
- `answer_relevancy`: Measures how relevant the generated answer is to the question.
- `page_id_hit`: Indicates whether the reference page is included in the retrieval results.

**Note**

- `contexts` is not currently used for score calculation in the evaluation script. It is only used to display and record the number of reference contexts.

```json
[
  {
    "page_id": "notion-page-id",
    "question": "What procedure is described in the document?",
    "contexts": ["Reference context or key supporting evidence"],
    "reference": "Reference answer to the question"
  }
]
```

## 🛠️ Troubleshooting

### RAGAS Evaluation: `max_tokens length limit`

During RAGAS evaluation, the Judge LLM failed to return the evaluation result in JSON format, resulting in the following error:

```text
IncompleteOutputException(last_completion=response)
instructor.v2.core.errors.IncompleteOutputException:
The output is incomplete due to a max_tokens length limit.
```

### Cause

- The Thinking feature of the evaluation model, `qwen3:8b`, was enabled by default.
- The model could consume a significant portion of the available tokens for internal reasoning before generating the final evaluation result, leaving insufficient tokens to complete the JSON response.

The Thinking capability and its default configuration can be checked using Ollama:

```bash
ollama show qwen3:8b
```

```text
Capabilities
  completion
  tools
  thinking
    levels     false, true
    default    true
```

### Solution

- Set the `reasoning_effort` parameter to `"none"` in `llm_factory()` to disable explicit Thinking output.
- Only four samples were used in the actual evaluation dataset, and the evaluation involved a relatively simple comparison between the reference answer and a single context. Therefore, disabling Thinking was considered unlikely to significantly distort the evaluation results.

```python
evaluator_llm = llm_factory(
    JUDGE_MODEL,
    provider="openai",
    client=ollama_client,
    temperature=0,
    max_tokens=8192,
    mode=instructor.Mode.MD_JSON,
    reasoning_effort="none"
)
```

## Path and Execution Notes

- `src/paths.py` manages `DATA_DIR` and `CHROMA_DIR` based on the repository root.
- Execute scripts using the `src/` directory as the working directory and Python's module execution (e.g., `python -m evaluation.evaluate_rag`).
- `.env`, `data/`, and `chroma_db/` may contain sensitive information or generated data. Always review their contents before sharing the repository.