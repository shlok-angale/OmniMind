from __future__ import annotations

import os
from dataclasses import dataclass
from enum import Enum
from typing import Dict, Generator, Iterable, List, Optional, AsyncGenerator, Any
import json

from dotenv import load_dotenv
from litellm import completion, acompletion


class TaskType(str, Enum):
    QUICK = "quick"
    COMPLEX = "complex"
    MULTIMODAL = "multimodal"
    DOCUMENT = "document"  # PDF/doc pages rendered as images → document VLM

OMNIMIND_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the full contents of a file in the local workspace filesystem.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "The relative or absolute path of the file to read."
                    }
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write or overwrite a file in the local workspace filesystem with new content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "The relative or absolute path of the file to write."
                    },
                    "content": {
                        "type": "string",
                        "description": "The full code or text contents to write to the file."
                    }
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": "List all files and subdirectories inside a specific path in the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "The relative or absolute directory path to list (defaults to '.' for project root)."
                    }
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "execute_command",
            "description": "Execute a shell/terminal command inside the local workspace and return stdout/stderr (e.g. running unit tests, executing a python script, run pip/npm checks).",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The exact shell command to execute."
                    }
                },
                "required": ["command"]
            }
        }
    }
]


@dataclass(frozen=True)
class RouterConfig:
    quick_model: str
    quick_fallback_model: str
    complex_model: str
    complex_fallback_model: str
    multimodal_model: str
    multimodal_fallback_model: str
    document_model: str          # VLM specialised for document/PDF page images
    document_fallback_model: str


class ModelRouter:
    def __init__(self, config: RouterConfig) -> None:
        self.config = config

    def resolve_model(self, task_type: TaskType) -> List[str]:
        if task_type == TaskType.QUICK:
            return [self.config.quick_model, self.config.quick_fallback_model]
        if task_type == TaskType.COMPLEX:
            return [self.config.complex_model, self.config.complex_fallback_model]
        if task_type == TaskType.MULTIMODAL:
            return [self.config.multimodal_model, self.config.multimodal_fallback_model]
        if task_type == TaskType.DOCUMENT:
            return [self.config.document_model, self.config.document_fallback_model]
        return [self.config.quick_model, self.config.quick_fallback_model]

    @staticmethod
    def extract_text_from_content(content) -> tuple[str, bool]:
        """Extract plain text and whether images are present from message content.
        Content can be a plain string or a multimodal list.
        Returns (text, has_image)."""
        if isinstance(content, str):
            return content, False
        if isinstance(content, list):
            text_parts = []
            has_image = False
            for part in content:
                if isinstance(part, dict):
                    if part.get("type") == "text":
                        text_parts.append(part.get("text", ""))
                    elif part.get("type") == "image_url":
                        has_image = True
            return " ".join(text_parts), has_image
        return str(content), False

    def infer_task_type(
        self,
        user_message,
        has_image: bool = False,
        has_document: bool = False,
    ) -> TaskType:
        text, detected_image = self.extract_text_from_content(user_message)
        has_image = has_image or detected_image

        if has_document:
            return TaskType.DOCUMENT
        if has_image:
            return TaskType.MULTIMODAL

        text = text.lower()
        complex_markers = [
            "optimize", "algorithm", "refactor", "debug",
            "architecture", "implement", "design", "code", "bug",
        ]
        if any(marker in text for marker in complex_markers):
            return TaskType.COMPLEX
        return TaskType.QUICK


class LLMManager:
    def __init__(self) -> None:
        load_dotenv()
        self._configure_provider_env()
        self.router_config = self._load_router_config()
        self.router = ModelRouter(self.router_config)
        self.last_used_model: Optional[str] = None
        self.last_task_type: Optional[TaskType] = None

    def _load_router_config(self) -> RouterConfig:
        return RouterConfig(
            quick_model=os.getenv("OMNIMIND_QUICK_MODEL", "groq/llama-3.1-8b-instant"),
            quick_fallback_model=os.getenv(
                "OMNIMIND_QUICK_FALLBACK_MODEL", "groq/llama-3.3-70b-versatile"
            ),
            complex_model=os.getenv("OMNIMIND_COMPLEX_MODEL", "groq/llama-3.3-70b-versatile"),
            complex_fallback_model=os.getenv(
                "OMNIMIND_COMPLEX_FALLBACK_MODEL", "groq/mixtral-8x7b-32768"
            ),
            multimodal_model=os.getenv(
                "OMNIMIND_MULTIMODAL_MODEL", "nvidia_nim/meta/llama-3.2-90b-vision-instruct"
            ),
            multimodal_fallback_model=os.getenv(
                "OMNIMIND_MULTIMODAL_FALLBACK_MODEL", "nvidia_nim/meta/llama-3.2-11b-vision-instruct"
            ),
            document_model=os.getenv(
                "OMNIMIND_DOCUMENT_MODEL", "nvidia_nim/nvidia/nemotron-nano-12b-v2-vl"
            ),
            document_fallback_model=os.getenv(
                "OMNIMIND_DOCUMENT_FALLBACK_MODEL", "nvidia_nim/meta/llama-3.2-90b-vision-instruct"
            ),
        )

    def _configure_provider_env(self) -> None:
        groq_api_key = os.getenv("GROQ_API_KEY")
        gemini_api_key = os.getenv("GEMINI_API_KEY")
        nvidia_api_key = os.getenv("NVIDIA_API_KEY")

        if groq_api_key:
            os.environ["GROQ_API_KEY"] = groq_api_key
        if gemini_api_key:
            # LiteLLM uses GOOGLE_API_KEY to route gemini/ models through
            # Google AI Studio (not Vertex AI). Set both to be safe.
            os.environ["GEMINI_API_KEY"] = gemini_api_key
            os.environ["GOOGLE_API_KEY"] = gemini_api_key
        if nvidia_api_key:
            os.environ["NVIDIA_API_KEY"] = nvidia_api_key
            # Use nvidia_nim prefix or set base URL for openai/ prefix
            os.environ["OPENAI_API_BASE"] = "https://integrate.api.nvidia.com/v1"

        if not any([groq_api_key, gemini_api_key, nvidia_api_key]):
            raise ValueError(
                "No API keys configured. Set GROQ_API_KEY, GEMINI_API_KEY, or NVIDIA_API_KEY in .env."
            )

    def _validate_models_allowed(self, models: Iterable[str]) -> None:
        for model in models:
            if model.startswith("groq/") and not os.getenv("GROQ_API_KEY"):
                raise ValueError(f"Provider key for {model} (GROQ_API_KEY) not found.")
            if model.startswith("gemini/") and not os.getenv("GEMINI_API_KEY"):
                raise ValueError(f"Provider key for {model} (GEMINI_API_KEY) not found.")
            if model.startswith("nvidia_nim/") and not os.getenv("NVIDIA_API_KEY"):
                raise ValueError(f"Provider key for {model} (NVIDIA_API_KEY) not found.")

    def chat(
        self,
        messages: List[Dict[str, str]],
        task_type: Optional[TaskType] = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> str:
        raw_content = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        user_text, _ = self.router.extract_text_from_content(raw_content)
        selected_task = task_type or self.router.infer_task_type(raw_content)
        candidate_models = self.router.resolve_model(selected_task)
        self._validate_models_allowed(candidate_models)
        self.last_task_type = selected_task

        last_error: Optional[Exception] = None
        for model in candidate_models:
            try:
                response = completion(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                self.last_used_model = model
                return response["choices"][0]["message"]["content"]
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                continue

        raise RuntimeError(f"All model attempts failed: {last_error}")

    def stream_chat(
        self,
        messages: List[Dict[str, str]],
        task_type: Optional[TaskType] = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> Generator[str, None, None]:
        raw_content = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        user_text, _ = self.router.extract_text_from_content(raw_content)
        selected_task = task_type or self.router.infer_task_type(raw_content)
        candidate_models = self.router.resolve_model(selected_task)
        self._validate_models_allowed(candidate_models)
        self.last_task_type = selected_task

        last_error: Optional[Exception] = None
        for model in candidate_models:
            try:
                response_stream = completion(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=True,
                )
                self.last_used_model = model
                for chunk in response_stream:
                    delta = chunk["choices"][0].get("delta", {})
                    token = delta.get("content")
                    if token:
                        yield token
                return
            except Exception as exc:  # noqa: BLE001
                # If it's a RateLimitError, try the next fallback model
                if 'RateLimitError' in str(exc):
                    print(f"[LLMManager] Rate limit on {model}, falling back to next model")
                last_error = exc
                continue

        raise RuntimeError(f"All model attempts failed: {last_error}")

    async def api_stream_chat(
        self,
        messages: List[Dict[str, str]],
        task_type: Optional[TaskType] = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        has_image: bool = False,
        has_document: bool = False,
    ) -> AsyncGenerator[str, None]:
        raw_content = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        selected_task = task_type or self.router.infer_task_type(
            raw_content, has_image=has_image, has_document=has_document
        )
        candidate_models = self.router.resolve_model(selected_task)
        self._validate_models_allowed(candidate_models)
        self.last_task_type = selected_task

        last_error: Optional[Exception] = None
        gemini_api_key = os.getenv("GOOGLE_API_KEY")

        for model in candidate_models:
            try:
                extra_kwargs: Dict[str, Any] = {}
                is_gemini = model.startswith("gemini/")
                is_nvidia = model.startswith("nvidia_nim/")

                if is_gemini and gemini_api_key:
                    # Explicitly pass api_key so LiteLLM routes to Google AI Studio,
                    # never Vertex AI.
                    extra_kwargs["api_key"] = gemini_api_key

                if is_nvidia:
                    nvidia_api_key = os.getenv("NVIDIA_API_KEY")
                    if nvidia_api_key:
                        extra_kwargs["api_key"] = nvidia_api_key
                    extra_kwargs["api_base"] = "https://integrate.api.nvidia.com/v1"

                # Pass tools parameter only for Quick/Complex text model routing tiers
                if selected_task in (TaskType.QUICK, TaskType.COMPLEX):
                    extra_kwargs["tools"] = OMNIMIND_TOOLS

                # stream_options (include_usage) is only supported by OpenAI-compatible
                # providers. Gemini rejects it and causes the entire call to fail.
                stream_opts = {} if is_gemini else {"stream_options": {"include_usage": True}}

                response_stream = await acompletion(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=True,
                    **stream_opts,
                    **extra_kwargs,
                )
                self.last_used_model = model

                async for chunk in response_stream:
                    if "usage" in chunk and chunk["usage"]:
                        usage = chunk["usage"]
                        if hasattr(usage, "model_dump"):
                            usage = usage.model_dump()
                        elif hasattr(usage, "__dict__"):
                            usage = usage.__dict__
                        yield f"data: {json.dumps({'type': 'usage', 'usage': usage})}\n\n"

                    choices = chunk.get("choices") if hasattr(chunk, "get") else chunk["choices"]
                    if choices and len(choices) > 0:
                        delta = choices[0].get("delta", {})
                        token = delta.get("content")
                        if token:
                            yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"
                        
                        tool_calls = delta.get("tool_calls")
                        if tool_calls:
                            tc_list = []
                            for tc in tool_calls:
                                if hasattr(tc, "model_dump"):
                                    tc_list.append(tc.model_dump(exclude_none=True))
                                elif hasattr(tc, "__dict__"):
                                    tc_list.append(tc.__dict__)
                                else:
                                    tc_list.append(tc)
                            yield f"data: {json.dumps({'type': 'tool_call', 'tool_calls': tc_list})}\n\n"

                yield "data: [DONE]\n\n"
                return
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                continue

        raise RuntimeError(f"All model attempts failed: {last_error}")

    def extract_memories_from_conversation(self, messages: List[Dict[str, str]]) -> List[str]:
        """Use a quick model to extract memorable facts from a conversation snippet."""
        conversation_text = "\n".join(
            f"{m['role'].upper()}: {m['content']}" for m in messages[-10:]
        )
        extraction_prompt = [
            {
                "role": "system",
                "content": (
                    "You are a memory extraction system. Extract concise, durable facts about the USER "
                    "from the conversation below (e.g., their name, programming language preferences, project names, "
                    "coding style, OS, stated goals). ONLY extract facts explicitly mentioned by the user. "
                    "Return a JSON array of strings, each being a single fact. "
                    "If there are no memorable facts, return an empty array: []. "
                    "Return ONLY valid JSON, no other text."
                ),
            },
            {"role": "user", "content": f"Conversation:\n{conversation_text}"},
        ]
        try:
            result = self.chat(extraction_prompt, task_type=TaskType.QUICK, temperature=0.1, max_tokens=512)
            facts = json.loads(result.strip())
            if isinstance(facts, list):
                return [str(f) for f in facts if f]
        except Exception:
            pass
        return []

    def generate_thread_title(self, first_user_message: str) -> str:
        """Generate a short, descriptive title for a chat thread."""
        prompt = [
            {
                "role": "system",
                "content": (
                    "Generate a very short (3-6 words) chat title that captures the topic of the user's message. "
                    "Return ONLY the title text, no punctuation, no quotes, no explanation."
                ),
            },
            {"role": "user", "content": first_user_message[:300]},
        ]
        try:
            title = self.chat(prompt, task_type=TaskType.QUICK, temperature=0.3, max_tokens=20)
            return title.strip().strip('"').strip("'")
        except Exception:
            return "New conversation"

    def get_runtime_status(self) -> Dict[str, object]:
        return {
            "last_used_model": self.last_used_model,
            "last_task_type": self.last_task_type.value if self.last_task_type else None,
            "quick_model": self.router_config.quick_model,
            "quick_fallback_model": self.router_config.quick_fallback_model,
            "complex_model": self.router_config.complex_model,
            "complex_fallback_model": self.router_config.complex_fallback_model,
            "multimodal_model": self.router_config.multimodal_model,
            "groq_key_configured": bool(os.getenv("GROQ_API_KEY")),
            "gemini_key_configured": bool(os.getenv("GEMINI_API_KEY")),
        }
