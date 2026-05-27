import os
import json
import uuid
import base64
import datetime
import asyncio
import subprocess
import shlex
import tempfile
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional

from fastapi import FastAPI, Request, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.responses import StreamingResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from dotenv import load_dotenv

load_dotenv()

from llm_manager import LLMManager, TaskType
from database import Database
from code_indexer import CodeIndexer

def extract_pdf_text(data: bytes) -> str:
    """Extract text from a PDF bytes object.
    Tries PyPDF2 → pdfminer.six → PyMuPDF (fitz) in order.
    Returns the combined text of all pages, or empty string for image-only PDFs.
    """
    import io

    # --- Attempt 1: PyPDF2 ---
    try:
        import PyPDF2
        reader = PyPDF2.PdfReader(io.BytesIO(data))
        text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
        if text:
            return text
        print("[PDF extraction] PyPDF2 returned empty text, trying pdfminer fallback.")
    except Exception as e_py:
        print(f"[PDF extraction] PyPDF2 failed: {e_py}, trying pdfminer fallback.")

    # --- Attempt 2: pdfminer.six ---
    try:
        from pdfminer.high_level import extract_text as pdfminer_extract
        text = pdfminer_extract(io.BytesIO(data)).strip()
        if text:
            return text
        print("[PDF extraction] pdfminer returned empty text, trying PyMuPDF fallback.")
    except Exception as e_pm:
        print(f"[PDF extraction] pdfminer failed: {e_pm}, trying PyMuPDF fallback.")

    # --- Attempt 3: PyMuPDF (fitz) — best for complex layouts ---
    try:
        import fitz  # pymupdf
        doc = fitz.open(stream=data, filetype="pdf")
        text = "\n".join(page.get_text() for page in doc).strip()
        doc.close()
        if text:
            return text
        print("[PDF extraction] PyMuPDF also returned empty (scanned/image-only PDF).")
        return ""
    except Exception as e_fitz:
        print(f"[PDF extraction] PyMuPDF failed: {e_fitz}")
        raise RuntimeError(
            f"PDF text extraction failed — all three extractors (PyPDF2, pdfminer, PyMuPDF) errored. "
            f"Last error: {e_fitz}"
        )


def pdf_to_page_images(file_path: str, max_pages: int = 4, dpi: int = 150) -> List[str]:
    """Render PDF pages to base64-encoded PNG images using PyMuPDF.
    Returns a list of base64 strings (one per page, up to max_pages).
    DPI of 150 gives ~1240×1754px for A4 — good quality without being huge.
    """
    import fitz  # pymupdf
    doc = fitz.open(file_path)
    images = []
    zoom = dpi / 72  # fitz default is 72 dpi
    mat = fitz.Matrix(zoom, zoom)
    for i, page in enumerate(doc):
        if i >= max_pages:
            break
        pix = page.get_pixmap(matrix=mat)
        images.append(base64.b64encode(pix.tobytes("png")).decode())
    doc.close()
    return images


app = FastAPI(title="OmniMind Server")
db = Database()
code_indexer = CodeIndexer()

@app.middleware("http")
async def catch_exceptions_middleware(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception as e:
        import traceback
        print(f"!!! CRITICAL SERVER ERROR: {str(e)}")
        print(traceback.format_exc())
        return JSONResponse(
            status_code=500,
            content={"detail": f"Internal Server Error: {str(e)}"}
        )

# Ensure uploads dir exists
UPLOADS_DIR = Path(__file__).parent.parent / "data" / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

PROJECT_ROOT = Path(__file__).parent.parent.resolve()

@app.on_event("startup")
async def startup_event():
    # Trigger background codebase indexing of PROJECT_ROOT on server startup
    asyncio.create_task(run_codebase_indexing_silent())

async def run_codebase_indexing_silent():
    print("[RAG] Background codebase indexing initiated...")
    try:
        stats = await asyncio.to_thread(code_indexer.index_directory, str(PROJECT_ROOT))
        print(f"[RAG] Startup indexing complete! Indexed {stats['files_indexed']} files, created {stats['chunks_created']} chunks.")
    except Exception as e:
        print(f"[RAG] Startup codebase indexing failed: {e}")

SUPPORTED_TEXT_EXTS = {".txt", ".md", ".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".json", ".yaml", ".yml", ".csv", ".xml", ".sh", ".env"}

# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------

class ExecuteRequest(BaseModel):
    code: str
    language: str

@app.post("/api/execute")
async def execute_code(req: ExecuteRequest):
    """Executes code in a sandbox (subprocess) and returns stdout/stderr."""
    lang = req.language.lower()
    
    if lang not in ["python", "javascript", "js", "html"]:
        raise HTTPException(status_code=400, detail="Unsupported language")

    if lang == "html":
        # For HTML, we just return it to be previewed in an iframe
        return {"output": req.code, "is_html": True}

    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{lang if lang != 'javascript' else 'js'}") as tmp:
        tmp.write(req.code.encode('utf-8'))
        tmp_path = tmp.name

    try:
        if lang == "python":
            cmd = [sys.executable, tmp_path]
        elif lang in ["javascript", "js"]:
            cmd = ["node", tmp_path]
        else:
            return {"output": "Execution not supported for this language."}

        # Run with timeout and capture output
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=5.0)
            output = stdout.decode() + stderr.decode()
        except asyncio.TimeoutError:
            process.kill()
            output = "Execution timed out (5s limit)."

        return {"output": output, "is_html": False}
    except Exception as e:
        return {"output": f"Execution error: {str(e)}", "is_html": False}
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

class ChatRequest(BaseModel):
    messages: List[Dict[str, Any]]
    settings: Dict[str, Any]
    thread_id: str
    file_ids: List[str] = []  # uploaded file IDs to attach as multimodal content

class ThreadCreate(BaseModel):
    id: str
    title: str

class MessageCreate(BaseModel):
    id: str
    thread_id: str
    role: str
    content: str
    timestamp: str

class ThreadTitleUpdate(BaseModel):
    title: str

# ---------------------------------------------------------------------------
# Background tasks
# ---------------------------------------------------------------------------

def _run_memory_extraction(messages: List[Dict[str, Any]], message_count: int):
    """Extract memories every 6 messages (background task)."""
    if message_count % 6 != 0:
        return
    try:
        llm = LLMManager()
        clean = [{"role": m["role"], "content": str(m["content"])} for m in messages if m["role"] in ("user", "assistant")]
        facts = llm.extract_memories_from_conversation(clean)
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        for fact in facts:
            db.add_memory(str(uuid.uuid4()), fact, now)
    except Exception as e:
        print(f"[Memory extraction error]: {e}")

def _run_auto_title(thread_id: str, first_message: str):
    """Generate and persist an auto title for a new thread."""
    try:
        # Only auto-title threads that still have the default name
        threads = db.get_threads()
        thread = next((t for t in threads if t["id"] == thread_id), None)
        if thread and thread["title"] == "New conversation":
            llm = LLMManager()
            title = llm.generate_thread_title(first_message)
            if title:
                with db._get_connection() as conn:
                    conn.execute("UPDATE threads SET title = ? WHERE id = ?", (title, thread_id))
                    conn.commit()
    except Exception as e:
        print(f"[Auto-title error]: {e}")

# ---------------------------------------------------------------------------
# API routes
# ---------------------------------------------------------------------------

@app.get("/api/threads")
async def get_threads():
    return db.get_threads()

@app.post("/api/threads")
async def create_thread(thread: ThreadCreate):
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    db.create_thread(thread.id, thread.title, now)
    return {"status": "ok"}

@app.patch("/api/threads/{thread_id}/title")
async def update_thread_title(thread_id: str, body: ThreadTitleUpdate):
    with db._get_connection() as conn:
        conn.execute("UPDATE threads SET title = ? WHERE id = ?", (body.title, thread_id))
        conn.commit()
    return {"status": "ok"}

@app.delete("/api/threads/{thread_id}")
async def delete_thread(thread_id: str):
    with db._get_connection() as conn:
        conn.execute("DELETE FROM messages WHERE thread_id = ?", (thread_id,))
        conn.execute("DELETE FROM threads WHERE id = ?", (thread_id,))
        conn.commit()
    return {"status": "ok"}

@app.get("/api/threads/{thread_id}/messages")
async def get_messages(thread_id: str):
    return db.get_messages(thread_id)

@app.post("/api/messages")
async def save_message(message: MessageCreate):
    db.add_message(message.id, message.thread_id, message.role, message.content, message.timestamp)
    db.update_thread_timestamp(message.thread_id, message.timestamp)
    return {"status": "ok"}

@app.get("/api/memories")
async def get_memories():
    return db.get_all_memories()

@app.delete("/api/memories")
async def clear_memories():
    with db._get_connection() as conn:
        conn.execute("DELETE FROM memories")
        conn.commit()
    return {"status": "ok"}

# ---------------------------------------------------------------------------
# File Upload
# ---------------------------------------------------------------------------

@app.post("/api/upload")
async def upload_file(thread_id: str, file: UploadFile = File(...)):
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    file_id = str(uuid.uuid4())
    suffix = Path(file.filename or "upload").suffix.lower()
    safe_name = f"{file_id}{suffix}"
    dest = UPLOADS_DIR / safe_name

    raw_bytes = await file.read()
    dest.write_bytes(raw_bytes)

    content_type = file.content_type or "application/octet-stream"
    extracted_text = None
    is_image = content_type.startswith("image/")

    if suffix == ".pdf":
        try:
            extracted_text = extract_pdf_text(raw_bytes)
            if not extracted_text:
                extracted_text = "[This PDF appears to be image-only or scanned. No text could be extracted.]"
        except Exception as e:
            print(f"[PDF extraction error]: {e}")
            extracted_text = f"[PDF text extraction failed: {str(e)}]"
    elif suffix in SUPPORTED_TEXT_EXTS:
        try:
            extracted_text = raw_bytes.decode("utf-8", errors="replace")
        except Exception:
            extracted_text = "[Could not decode file as text]"

    db.add_file(
        file_id=file_id,
        thread_id=thread_id,
        filename=file.filename or safe_name,
        file_path=str(dest),
        content_type=content_type,
        extracted_text=extracted_text,
        created_at=now,
    )

    # Index text-based documents (NOT PDFs — those are handled as page images by the VLM)
    # into the per-thread RAG collection for follow-up queries.
    if extracted_text and not is_image and suffix != ".pdf":
        try:
            code_indexer.index_text(extracted_text, source_name=file.filename or safe_name, thread_id=thread_id)
            print(f"[RAG] Indexed '{file.filename}' into thread '{thread_id}' collection.")
        except Exception as e:
            print(f"[RAG] Indexing error for '{file.filename}': {e}")

    # Build response
    response = {
        "file_id": file_id,
        "filename": file.filename,
        "content_type": content_type,
        "is_image": is_image,
        "file_path": f"/api/files/{file_id}",
    }
    # Include extracted_text for PDFs (useful for debugging) if present
    if suffix == ".pdf":
        response["extracted_text"] = extracted_text
    return response

@app.get("/api/files/{file_id}")
async def serve_file(file_id: str):
    with db._get_connection() as conn:
        row = conn.execute("SELECT * FROM files WHERE id = ?", (file_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(row["file_path"], filename=row["filename"])

# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------

@app.post("/api/chat")
async def api_chat(req: ChatRequest, background_tasks: BackgroundTasks):
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    user_msg = req.messages[-1]
    user_content = user_msg.get("content", "")

    db.add_message(
        message_id=user_msg.get("id") or str(uuid.uuid4()),
        thread_id=req.thread_id,
        role="user",
        content=str(user_content) if isinstance(user_content, str) else json.dumps(user_content),
        timestamp=now
    )
    db.update_thread_timestamp(req.thread_id, now)

    # Check for codebase indexing trigger command
    is_indexing_cmd = False
    index_target_path = str(PROJECT_ROOT)
    if isinstance(user_content, str):
        lower_content = user_content.strip().lower()
        if lower_content == "/index" or lower_content.startswith("/index ") or lower_content in ["reindex codebase", "index codebase", "reindex repository", "index repository"]:
            is_indexing_cmd = True
            if lower_content.startswith("/index "):
                arg = user_content[7:].strip()
                if arg:
                    path_candidate = Path(arg)
                    if not path_candidate.is_absolute():
                        path_candidate = (PROJECT_ROOT / arg).resolve()
                    if path_candidate.exists():
                        index_target_path = str(path_candidate)

    if is_indexing_cmd:
        assistant_msg_id = str(uuid.uuid4())
        async def index_stream_generator():
            import time
            start_time = time.time()
            yield f"data: {json.dumps({'type': 'token', 'content': '🔍 **OmniMind Codebase Indexer** initiated...\\n\\n'})}\n\n"
            yield f"data: {json.dumps({'type': 'token', 'content': f'Target folder: `{index_target_path}`\\n'})}\n\n"
            yield f"data: {json.dumps({'type': 'token', 'content': 'Scanning files (skipping standard build & dependency directories)...\\n'})}\n\n"
            
            full_response = f"🔍 **OmniMind Codebase Indexer** initiated...\n\nTarget folder: `{index_target_path}`\nScanning files (skipping standard build & dependency directories)...\n"
            
            try:
                stats = await asyncio.to_thread(code_indexer.index_directory, index_target_path)
                elapsed = time.time() - start_time
                done_content = (
                    f"\n✅ **Codebase Indexing Complete!**\n"
                    f"- **Files Indexed**: {stats['files_indexed']}\n"
                    f"- **Chunks Created**: {stats['chunks_created']}\n"
                    f"- **Time Elapsed**: {elapsed:.2f} seconds\n\n"
                    f"OmniMind has loaded the repository structure into memory and is ready for codebase-aware queries!"
                )
                yield f"data: {json.dumps({'type': 'token', 'content': done_content})}\n\n"
                full_response += done_content
            except Exception as e:
                err_content = f"\n❌ **Indexing failed:** `{str(e)}`"
                yield f"data: {json.dumps({'type': 'token', 'content': err_content})}\n\n"
                full_response += err_content
                
            yield "data: [DONE]\n\n"
            
            # Save assistant indexing response to thread database history
            end_time = datetime.datetime.now(datetime.timezone.utc).isoformat()
            db.add_message(
                message_id=assistant_msg_id,
                thread_id=req.thread_id,
                role="assistant",
                content=full_response,
                timestamp=end_time,
            )
            db.update_thread_timestamp(req.thread_id, end_time)

        return StreamingResponse(
            index_stream_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
                "Connection": "keep-alive",
            },
        )

    # Auto-title when first user message arrives
    current_messages = db.get_messages(req.thread_id)
    user_messages_count = sum(1 for m in current_messages if m["role"] == "user")
    if user_messages_count == 1:
        first_text = user_content if isinstance(user_content, str) else next(
            (p["text"] for p in user_content if isinstance(p, dict) and p.get("type") == "text"), ""
        )
        background_tasks.add_task(_run_auto_title, req.thread_id, first_text)

    # Build memory-enriched system prompt
    memories = db.get_all_memories()
    system_content = req.settings.get("systemPrompt", "Be concise, accurate, and implementation-ready.")
    if memories:
        memory_block = "\n".join(f"- {f}" for f in memories)
        system_content = (
            f"{system_content}\n\n"
            f"## What you remember about the user:\n{memory_block}"
        )

    # RAG: Retrieve relevant snippets from this thread's indexed documents.
    # Skip if the user has explicitly attached files in this message — those
    # are handled directly as multimodal content below.
    query_text = user_content if isinstance(user_content, str) else ""
    if query_text.strip() and not req.file_ids:
        try:
            rag_docs = code_indexer.retrieve(query_text, top_k=5, thread_id=req.thread_id)
            if rag_docs:
                rag_context = code_indexer.format_retrieved_context(rag_docs, max_chars=6000)
                system_content = (
                    f"{system_content}\n\n"
                    f"## Relevant context from documents in this conversation:\n{rag_context}"
                )
                print(f"[RAG] Injected {len(rag_docs)} chunks from thread '{req.thread_id}'.")
        except Exception as e:
            print(f"[RAG] Retrieval error: {e}")

    # DIRECT ATTACHMENTS: If user explicitly attached docs in this message, inject them directly (truncated if huge)
    if req.file_ids:
        attached_docs = []
        for fid in req.file_ids:
            with db._get_connection() as conn:
                row = conn.execute("SELECT * FROM files WHERE id = ?", (fid,)).fetchone()
            if row and not row["content_type"].startswith("image/"):
                # sqlite3.Row doesn't have .get() — access by key directly
                text = row["extracted_text"]
                if text:
                    # Truncate to ~60k chars to prevent token limit crashes while still providing ample context
                    if len(text) > 60000:
                        text = text[:60000] + "\n\n...[Content truncated due to length limits]"
                    attached_docs.append(f"### File: {row['filename']}\n{text}")
        
        if attached_docs:
            docs_str = "\n\n".join(attached_docs)
            system_content = (
                f"{system_content}\n\n"
                f"## Explicitly Attached Documents for this Request:\n{docs_str}"
            )

    clean_messages: List[Dict[str, Any]] = [{"role": "system", "content": system_content}]
    for m in req.messages:
        clean_messages.append({"role": m["role"], "content": m["content"]})

    # Build multimodal content parts for the last user message.
    # - Images → image_url parts → routed to vision model (MULTIMODAL)
    # - PDFs   → page images rendered by PyMuPDF → routed to document VLM (DOCUMENT)
    # Both flags are tracked separately so the router picks the right model.
    has_image_attachment = False
    has_document_attachment = False

    if req.file_ids:
        multimodal_parts: List[Dict[str, Any]] = []

        for fid in req.file_ids:
            with db._get_connection() as conn:
                row = conn.execute("SELECT * FROM files WHERE id = ?", (fid,)).fetchone()
            if not row:
                continue

            content_type = row["content_type"]
            suffix = Path(row["file_path"]).suffix.lower()

            # --- Regular images ---
            if content_type.startswith("image/"):
                has_image_attachment = True
                try:
                    img_bytes = Path(row["file_path"]).read_bytes()
                    b64 = base64.b64encode(img_bytes).decode()
                    multimodal_parts.append({
                        "type": "image_url",
                        "image_url": {"url": f"data:{content_type};base64,{b64}"}
                    })
                except Exception as e:
                    print(f"[Image load error for {fid}]: {e}")

            # --- PDFs rendered as page images ---
            elif suffix == ".pdf":
                has_document_attachment = True
                try:
                    page_b64_list = pdf_to_page_images(row["file_path"], max_pages=4, dpi=150)
                    for page_b64 in page_b64_list:
                        multimodal_parts.append({
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{page_b64}"}
                        })
                    print(f"[PDF→VLM] Rendered {len(page_b64_list)} page(s) of '{row['filename']}' as images.")
                except Exception as e:
                    print(f"[PDF→VLM] Page render error for '{row['filename']}': {e}")
                    # Fall back to text already injected in system prompt — no action needed here

        if multimodal_parts:
            # Attach all parts to the last user message
            for i in range(len(clean_messages) - 1, -1, -1):
                if clean_messages[i]["role"] == "user":
                    text = clean_messages[i]["content"]
                    if isinstance(text, str):
                        clean_messages[i]["content"] = [{"type": "text", "text": text}] + multimodal_parts
                    break

    temperature = req.settings.get("temperature", 0.2)

    # Background memory extraction every 6 messages
    total_messages = len(current_messages)
    background_tasks.add_task(_run_memory_extraction, [{"role": m["role"], "content": m["content"]} for m in current_messages], total_messages)

    llm_manager = LLMManager()
    assistant_msg_id = str(uuid.uuid4())

    # ------------------------------------------------------------------
    # Local tool executor
    # ------------------------------------------------------------------
    async def run_local_tool(name: str, args_str: str) -> str:
        """Execute a local workspace tool and return its output."""
        try:
            args = json.loads(args_str)
        except json.JSONDecodeError:
            return f"Error: Invalid JSON arguments: {args_str}"

        if name == "read_file":
            raw = args.get("path", "")
            target = Path(raw) if Path(raw).is_absolute() else (PROJECT_ROOT / raw).resolve()
            try:
                return target.read_text(encoding="utf-8", errors="replace")
            except Exception as e:
                return f"Error reading file: {e}"

        elif name == "write_file":
            raw = args.get("path", "")
            content = args.get("content", "")
            target = Path(raw) if Path(raw).is_absolute() else (PROJECT_ROOT / raw).resolve()
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
                return f"Successfully wrote {len(content)} chars to {target}"
            except Exception as e:
                return f"Error writing file: {e}"

        elif name == "list_directory":
            raw = args.get("path", ".")
            target = Path(raw) if Path(raw).is_absolute() else (PROJECT_ROOT / raw).resolve()
            try:
                entries = sorted(target.iterdir())
                lines = []
                for entry in entries:
                    prefix = "📁" if entry.is_dir() else "📄"
                    lines.append(f"{prefix} {entry.name}")
                return "\n".join(lines) if lines else "(empty directory)"
            except Exception as e:
                return f"Error listing directory: {e}"

        elif name == "execute_command":
            command = args.get("command", "")
            try:
                proc = await asyncio.create_subprocess_shell(
                    command,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=str(PROJECT_ROOT),
                )
                try:
                    stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=15.0)
                    output = stdout.decode(errors="replace") + stderr.decode(errors="replace")
                    return output.strip() if output.strip() else "(command completed with no output)"
                except asyncio.TimeoutError:
                    proc.kill()
                    return "Error: Command timed out after 15 seconds."
            except Exception as e:
                return f"Error executing command: {e}"

        return f"Error: Unknown tool '{name}'"

    # ------------------------------------------------------------------
    # Agentic stream generator with recursive tool execution loop
    # ------------------------------------------------------------------
    async def stream_generator():
        full_response = ""
        MAX_TOOL_ROUNDS = 10
        loop_messages = list(clean_messages)

        try:
            for round_idx in range(MAX_TOOL_ROUNDS):
                round_text = ""
                tool_calls_acc: Dict[int, Dict[str, str]] = {}

                async for chunk in llm_manager.api_stream_chat(
                    messages=loop_messages,
                    task_type=None,
                    temperature=temperature,
                    has_image=has_image_attachment if round_idx == 0 else False,
                    has_document=has_document_attachment if round_idx == 0 else False,
                ):
                    if not chunk.startswith("data: "):
                        continue
                    data_str = chunk[6:].strip()
                    if data_str == "[DONE]" or not data_str:
                        continue
                    try:
                        data = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue

                    msg_type = data.get("type")

                    if msg_type == "token":
                        round_text += data.get("content", "")
                        yield chunk

                    elif msg_type == "tool_call":
                        for tc in data.get("tool_calls", []):
                            idx = tc.get("index", 0)
                            if idx not in tool_calls_acc:
                                tool_calls_acc[idx] = {"id": "", "name": "", "arguments": ""}
                            if tc.get("id"):
                                tool_calls_acc[idx]["id"] = tc["id"]
                            func = tc.get("function", {})
                            if func.get("name"):
                                tool_calls_acc[idx]["name"] = func["name"]
                            if func.get("arguments"):
                                tool_calls_acc[idx]["arguments"] += func["arguments"]

                    elif msg_type == "usage":
                        yield chunk

                full_response += round_text

                # No tool calls → generation complete
                if not tool_calls_acc:
                    break

                # Build assistant message with tool_calls for next round
                assistant_tool_msg: Dict[str, Any] = {
                    "role": "assistant",
                    "content": round_text or None,
                    "tool_calls": [
                        {
                            "id": tc_data["id"],
                            "type": "function",
                            "function": {
                                "name": tc_data["name"],
                                "arguments": tc_data["arguments"],
                            },
                        }
                        for _, tc_data in sorted(tool_calls_acc.items())
                    ],
                }
                loop_messages.append(assistant_tool_msg)

                # Execute each tool call
                for _, tc_data in sorted(tool_calls_acc.items()):
                    tool_name = tc_data["name"]
                    tool_args = tc_data["arguments"]
                    tool_call_id = tc_data["id"]

                    status_msg = f"\n\n⚙️ Executing `{tool_name}`...\n"
                    yield f"data: {json.dumps({'type': 'token', 'content': status_msg})}\n\n"
                    full_response += status_msg

                    result = await run_local_tool(tool_name, tool_args)

                    loop_messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call_id,
                        "content": result,
                    })

                    done_msg = f"✅ `{tool_name}` completed.\n"
                    yield f"data: {json.dumps({'type': 'token', 'content': done_msg})}\n\n"
                    full_response += done_msg

                # Loop continues → model generates again with tool results

        except Exception as e:
            import traceback
            err_msg = f"\n\n**⚠️ Error:** `{str(e)}`"
            print(f"[Stream error]: {e}\n{traceback.format_exc()}")
            yield f"data: {json.dumps({'type': 'token', 'content': err_msg})}\n\n"
            full_response += err_msg
        finally:
            yield "data: [DONE]\n\n"
            if full_response:
                end_time = datetime.datetime.now(datetime.timezone.utc).isoformat()
                db.add_message(
                    message_id=assistant_msg_id,
                    thread_id=req.thread_id,
                    role="assistant",
                    content=full_response,
                    timestamp=end_time,
                )
                db.update_thread_timestamp(req.thread_id, end_time)

    return StreamingResponse(
        stream_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )

# ---------------------------------------------------------------------------
# Static file serving (Unified Deployment)
# ---------------------------------------------------------------------------
dist_dir = Path(__file__).parent.parent / "dist"

if dist_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(dist_dir / "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API route not found")
        file_path = dist_dir / full_path
        if file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(dist_dir / "index.html"))
else:
    @app.get("/{full_path:path}")
    async def missing_dist():
        return {"error": "Frontend dist directory not found. Run 'npm run build' in the frontend folder."}
