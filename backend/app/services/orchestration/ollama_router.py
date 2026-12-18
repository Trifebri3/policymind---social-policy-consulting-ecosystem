"""Local LLM model router targeting Ollama with deterministic fallback."""

import httpx


class OllamaModelRouter:
    """Routes optional local LLM requests to Ollama while keeping deterministic fallback."""

    def __init__(self, base_url: str = "http://localhost:11434", default_model: str = "llama3.1") -> None:
        self.base_url = base_url.rstrip("/")
        self.default_model = default_model

    def is_available(self, timeout_seconds: float = 0.5) -> bool:
        try:
            resp = httpx.get(f"{self.base_url}/api/tags", timeout=timeout_seconds)
            return resp.status_code == 200
        except Exception:
            return False

    def generate_structured_summary(self, prompt: str, model: str | None = None) -> dict[str, str]:
        """Attempt local Ollama generation; fall back cleanly if unavailable."""
        chosen = model or self.default_model
        if not self.is_available():
            return {
                "provider": "deterministic_fallback",
                "model": "none",
                "status": "ollama_unavailable",
                "text": "",
            }
        try:
            resp = httpx.post(
                f"{self.base_url}/api/generate",
                json={"model": chosen, "prompt": prompt, "stream": False},
                timeout=10.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "provider": "ollama",
                    "model": chosen,
                    "status": "ok",
                    "text": data.get("response", ""),
                }
        except Exception:
            pass
        return {
            "provider": "deterministic_fallback",
            "model": chosen,
            "status": "ollama_error_fallback",
            "text": "",
        }
