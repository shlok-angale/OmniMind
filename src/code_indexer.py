from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document

SUPPORTED_EXTENSIONS = {".py", ".js", ".ts", ".html", ".css", ".md", ".txt"}

# Absolute path anchored to this file's location so it resolves correctly
# regardless of the working directory the server is launched from.
_DEFAULT_CHROMA_DIR = str(Path(__file__).parent.parent / "data" / "chroma_db")


class CodeIndexer:
    def __init__(
        self,
        persist_dir: str = _DEFAULT_CHROMA_DIR,
        collection_name: str = "omnimind_codebase",
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        chunk_size: int = 1200,
        chunk_overlap: int = 150,
    ) -> None:
        self.persist_dir = persist_dir
        self.collection_name = collection_name
        self.embedding_model_name = embedding_model
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", " ", ""],
        )
        self.embeddings = HuggingFaceEmbeddings(model_name=embedding_model)
        self.vector_store = Chroma(
            collection_name=self.collection_name,
            embedding_function=self.embeddings,
            persist_directory=self.persist_dir,
        )

    def _get_thread_store(self, thread_id: str) -> Chroma:
        """Return a per-thread Chroma collection so uploads don't bleed across threads."""
        return Chroma(
            collection_name=f"thread_{thread_id}",
            embedding_function=self.embeddings,
            persist_directory=self.persist_dir,
        )

    def scan_directory(self, root_directory: str) -> List[Path]:
        """Scan directory recursively, skipping standard noise and system folders."""
        root = Path(root_directory).expanduser().resolve()
        if not root.exists():
            raise FileNotFoundError(f"Directory not found: {root}")

        exclude_dirs = {
            "node_modules", ".venv", "venv", "env", ".git", ".chainlit", 
            ".files", "data", "dist", "__pycache__", ".vscode", "canvases", 
            "terminals", "agent-transcripts"
        }

        files: List[Path] = []
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            try:
                relative = path.relative_to(root)
                # Skip if any parent directory is in exclude_dirs
                if any(part in exclude_dirs for part in relative.parts[:-1]):
                    continue
            except ValueError:
                continue

            if path.suffix.lower() in SUPPORTED_EXTENSIONS:
                files.append(path)
        return files

    def _load_file_documents(self, file_paths: Sequence[Path]) -> List[Document]:
        docs: List[Document] = []
        for file_path in file_paths:
            try:
                content = file_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                content = file_path.read_text(encoding="latin-1", errors="ignore")
            except OSError:
                continue

            if not content.strip():
                continue

            docs.append(
                Document(
                    page_content=content,
                    metadata={
                        "source": str(file_path),
                        "filename": file_path.name,
                        "extension": file_path.suffix.lower(),
                    },
                )
            )
        return docs

    def index_directory(self, root_directory: str) -> Dict[str, int]:
        """Indexes all supported source files within root_directory into the global codebase store."""
        file_paths = self.scan_directory(root_directory)
        docs = self._load_file_documents(file_paths)
        chunks = self.splitter.split_documents(docs)

        if not chunks:
            return {"files_indexed": 0, "chunks_created": 0}

        # Replace collection content with the latest file snapshot.
        self.vector_store.delete_collection()
        self.vector_store = Chroma(
            collection_name=self.collection_name,
            embedding_function=self.embeddings,
            persist_directory=self.persist_dir,
        )
        self.vector_store.add_documents(chunks)
        self.vector_store.persist()

        return {"files_indexed": len(docs), "chunks_created": len(chunks)}

    def index_text(self, text: str, source_name: str, thread_id: str = "") -> None:
        """Index a raw string of text into a per-thread Chroma collection.
        Using thread_id scopes the index so uploads in one thread never
        contaminate retrieval in another.
        """
        if not text.strip():
            return

        doc = Document(
            page_content=text,
            metadata={
                "source": source_name,
                "filename": source_name,
                "extension": ".txt",
            },
        )
        chunks = self.splitter.split_documents([doc])
        if not chunks:
            return

        store = self._get_thread_store(thread_id) if thread_id else self.vector_store
        store.add_documents(chunks)
        store.persist()

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        thread_id: str = "",
    ) -> List[Document]:
        """Retrieve relevant documents from both the global codebase and per-thread collections.
        Merges results and deduplicates by source and content prefix.
        """
        results: List[Document] = []
        seen_keys = set()

        # 1. Query the thread-specific store if thread_id is provided
        if thread_id:
            try:
                thread_store = self._get_thread_store(thread_id)
                thread_results = thread_store.similarity_search(query, k=top_k)
                for doc in thread_results:
                    source = doc.metadata.get("source", "unknown")
                    content_prefix = doc.page_content[:100]
                    key = (source, content_prefix)
                    if key not in seen_keys:
                        seen_keys.add(key)
                        results.append(doc)
            except Exception as e:
                print(f"[CodeIndexer] Thread retrieve error: {e}")

        # 2. Query the global codebase store
        try:
            global_results = self.vector_store.similarity_search(query, k=top_k)
            for doc in global_results:
                source = doc.metadata.get("source", "unknown")
                content_prefix = doc.page_content[:100]
                key = (source, content_prefix)
                if key not in seen_keys:
                    seen_keys.add(key)
                    results.append(doc)
        except Exception as e:
            print(f"[CodeIndexer] Global retrieve error: {e}")

        return results[:top_k]

    @staticmethod
    def format_retrieved_context(documents: Iterable[Document], max_chars: int = 5000) -> str:
        snippets: List[str] = []
        current_size = 0
        for doc in documents:
            source = doc.metadata.get("source", "unknown_source")
            snippet = f"Source: {source}\n{doc.page_content.strip()}\n"
            if current_size + len(snippet) > max_chars:
                break
            snippets.append(snippet)
            current_size += len(snippet)
        return "\n---\n".join(snippets)
