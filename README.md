# OmniMind

OmniMind is a multimodal, local-first personal AI assistant with dynamic multi-model routing, per-thread RAG, persistent cross-chat memory, and a custom React frontend. It runs entirely from a single command and requires no cloud infrastructure beyond API keys.

---

## Features

### Multi-Model Routing
Requests are automatically classified and routed to the most appropriate model:

| Task Type | Primary Model | Fallback |
|-----------|--------------|---------|
| Quick / conversational | `groq/llama-3.1-8b-instant` | `groq/llama-3.3-70b-versatile` |
| Complex / code / reasoning | `groq/llama-3.3-70b-versatile` | `groq/mixtral-8x7b-32768` |
| Image understanding | `nvidia_nim/llama-3.2-90b-vision-instruct` | `nvidia_nim/llama-3.2-11b-vision-instruct` |
| PDF / document analysis | `nvidia_nim/nemotron-nano-12b-v2-vl` | `nvidia_nim/llama-3.2-90b-vision-instruct` |

The router infers task type from message content and attachment type — no manual selection needed.

### Retrieval-Augmented Generation (RAG)
- Uploaded text files (`.txt`, `.md`, `.py`, `.js`, etc.) are chunked and indexed into ChromaDB using `sentence-transformers/all-MiniLM-L6-v2` embeddings.
- Each conversation thread gets its own isolated ChromaDB collection, preventing cross-thread contamination.
- Relevant chunks are retrieved and injected into the system prompt automatically on each query.
- PDFs are excluded from RAG and handled separately via the document VLM pipeline.

### PDF Intelligence Pipeline
PDFs are not treated as text — they are rendered as page images (PyMuPDF, 150 DPI, up to 4 pages) and sent directly to NVIDIA's Nemotron Nano 12B v2 VL document model. This handles scanned PDFs, complex layouts, and tables that text extraction would mangle.

For text-extractable PDFs, a three-stage fallback chain runs: PyPDF2 → pdfminer.six → PyMuPDF.

### Persistent Cross-Chat Memory
After every 6 messages, an LLM extraction pass identifies durable facts about the user (name, preferences, project context, goals) and stores them in SQLite. These facts are injected into the system prompt of every future conversation, giving OmniMind persistent memory across sessions.

### File Uploads
- **Images** → routed to the vision model with base64 inline encoding
- **PDFs** → rendered as page images → sent to document VLM
- **Text files** → decoded, injected into context, and RAG-indexed for the thread

### Virtual Terminal & Code Sandbox
Code blocks in assistant responses include **Run** and **Preview** buttons:
- Python and JavaScript execute in a sandboxed subprocess (5s timeout)
- HTML renders live in an inline iframe preview

### Custom React Frontend
Built with Vite, React, TypeScript, TailwindCSS, and Framer Motion. Key UI features:
- SSE-based streaming with real-time token rendering
- Drag-and-drop file upload with image previews and file chips
- Full GFM markdown rendering (`react-markdown` + `remark-gfm`) — headings, tables, code blocks, blockquotes
- Collapsible sidebar with thread search and active highlight
- Floating settings panel: model selection, temperature, custom system prompt
- Light / dark theme toggle
- Auto-generated thread titles on first message
- Responsive layout — sidebars auto-collapse on mobile

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   React Frontend                     │
│  (Vite + TypeScript + TailwindCSS + Framer Motion)  │
└───────────────────────┬─────────────────────────────┘
                        │ HTTP / SSE
┌───────────────────────▼─────────────────────────────┐
│              FastAPI Backend (server.py)             │
│                                                      │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────┐  │
│  │ LLM Manager │  │ Code Indexer │  │  Database  │  │
│  │  (routing)  │  │    (RAG)     │  │  (SQLite)  │  │
│  └──────┬──────┘  └──────┬───────┘  └────────────┘  │
│         │                │                           │
│  ┌──────▼──────┐  ┌──────▼───────┐                  │
│  │   LiteLLM   │  │   ChromaDB   │                  │
│  │ (Groq/NIM)  │  │ (per-thread) │                  │
│  └─────────────┘  └──────────────┘                  │
└─────────────────────────────────────────────────────┘
```

### Key Components

| File | Role |
|------|------|
| `src/server.py` | FastAPI server — all API routes, upload handling, chat orchestration, SSE streaming |
| `src/llm_manager.py` | Model routing, LiteLLM integration, memory extraction, thread title generation |
| `src/code_indexer.py` | ChromaDB per-thread indexing and RAG retrieval |
| `src/database.py` | SQLite persistence — threads, messages, memories, files |
| `frontend/src/App.tsx` | Root component — state, SSE logic, thread management |
| `frontend/src/components/` | ChatWindow, Sidebar, SettingsPanel, MessageBubble, CodeCanvas |
| `run.py` | Master launch script — builds frontend, starts backend |

---

## Tech Stack

**Backend**
- Python, FastAPI, SQLite
- LiteLLM (unified interface for Groq, NVIDIA NIM, Gemini)
- LangChain + ChromaDB + HuggingFace sentence-transformers
- PyPDF2, pdfminer.six, PyMuPDF (three-stage PDF extraction)

**Frontend**
- Vite, React, TypeScript, TailwindCSS, Framer Motion
- react-markdown + remark-gfm

**Models**
- Groq: Llama 3.1 8B, Llama 3.3 70B, Mixtral 8x7B
- NVIDIA NIM: Llama 3.2 Vision (11B / 90B), Nemotron Nano 12B v2 VL

---

## Setup

### Prerequisites
- Python 3.10+
- Node.js 18+
- API keys for at least one provider (Groq is free)

### 1. Clone and create a virtual environment

```bash
git clone <repo-url>
cd omnimind
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 3. Install frontend dependencies

```bash
cd frontend
npm install
cd ..
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in your keys:

```env
GROQ_API_KEY=your_groq_key          # Required — free at console.groq.com
NVIDIA_API_KEY=your_nvidia_key      # Required for image and PDF features
GEMINI_API_KEY=your_gemini_key      # Optional
```

### 5. Run

```bash
python run.py
```

This builds the React frontend and starts the FastAPI server. Open `http://localhost:8000` in your browser.

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/threads` | List all chat threads |
| `POST` | `/api/threads` | Create a new thread |
| `PATCH` | `/api/threads/{id}/title` | Update thread title |
| `DELETE` | `/api/threads/{id}` | Delete thread and all messages |
| `GET` | `/api/threads/{id}/messages` | Get messages for a thread |
| `POST` | `/api/chat` | Main SSE streaming chat endpoint |
| `POST` | `/api/upload` | Upload a file (image, PDF, or text) |
| `GET` | `/api/files/{file_id}` | Serve an uploaded file |
| `GET` | `/api/memories` | List all stored memories |
| `DELETE` | `/api/memories` | Clear all memories |
| `POST` | `/api/execute` | Execute Python/JS code in sandbox |

---

## Project Structure

```
omnimind/
├── src/
│   ├── server.py           # FastAPI server and all API routes
│   ├── llm_manager.py      # LiteLLM routing and model management
│   ├── code_indexer.py     # ChromaDB RAG indexing and retrieval
│   └── database.py         # SQLite persistence layer
├── frontend/
│   ├── src/
│   │   ├── App.tsx          # Root component
│   │   ├── components/      # UI components
│   │   ├── hooks/           # useThreads, useTheme
│   │   └── types/           # TypeScript type definitions
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.ts
├── data/
│   ├── chroma_db/           # Per-thread vector collections
│   ├── omnimind.db          # SQLite database
│   └── uploads/             # Uploaded files
├── run.py                   # Single-command launcher
├── requirements.txt
└── .env.example
```

---

## Roadmap

- [ ] **Agentic tool-calling** — allow the assistant to read/write files and execute shell commands in the local workspace autonomously
- [ ] **Semantic memory deduplication** — embed and deduplicate stored memories using cosine similarity before insertion
- [ ] **Token usage tracking** — persist per-thread token counts and estimated cost, expose via `/api/stats`
- [ ] **LLM observability** — integrate Langfuse or LangSmith for tracing LLM calls, RAG retrievals, and tool invocations
- [ ] **Cloud deployment** — Cloudflare R2 for file storage, containerized deployment via Docker

---

## License

MIT
