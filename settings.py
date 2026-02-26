"""Model configuration for strands-agents.

Selects the LLM backend based on APP_ENV:
  - dev  → Ollama (local, via LiteLLM)
  - prod → AWS Bedrock (via LiteLLM)
"""

import os

from strands.models.litellm import LiteLLMModel

APP_ENV = os.getenv("APP_ENV", "dev")

# Dev — Ollama
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1")

# Prod — Bedrock
BEDROCK_MODEL_ID = os.getenv(
    "BEDROCK_MODEL_ID",
    "us.anthropic.claude-3-5-sonnet-20241022-v2:0",
)


def get_model() -> LiteLLMModel:
    """Return the LiteLLM-backed strands model for the current environment."""
    if APP_ENV == "prod":
        return LiteLLMModel(model_id=f"bedrock/{BEDROCK_MODEL_ID}")

    # dev — Ollama
    return LiteLLMModel(
        model_id=f"ollama_chat/{OLLAMA_MODEL}",
        client_args={"api_base": OLLAMA_BASE_URL},
    )
