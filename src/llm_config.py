# src/llm_config.py
from crewai import LLM
import os

# LLaMA 3 via Ollama / LiteLLM
llama3_llm = LLM(
    model="ollama/qwen2.5:3b",
    api_base="http://localhost:11434",  # URL locale d’Ollama
    temperature=0.1,
    max_tokens=512,
)
