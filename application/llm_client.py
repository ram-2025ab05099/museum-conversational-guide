"""Minimal chat client for an OpenAI-compatible endpoint."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import DefaultHttpxClient, OpenAI


load_dotenv(Path(__file__).with_name(".env"))


def chat_completion(prompt: str, system_prompt: str = "You are a helpful museum guide.") -> str:
    """Return the assistant's text response to a prompt."""
    disable_reasoning = os.getenv("LLM_DISABLE_REASONING", "false").strip().lower() in {"true", "1", "yes", "on"}
    client = OpenAI(
        base_url=os.environ["LLM_BASE_URL"],
        api_key=os.getenv("LLM_API_KEY") or "not-required",
        http_client=DefaultHttpxClient(
            verify=os.getenv("LLM_SSL_VERIFY", "true").strip().lower() not in {"false", "0", "no", "off"}
        ),
    )
    options = {}
    if disable_reasoning:
        options["extra_body"] = {"chat_template_kwargs": {"enable_thinking": False}}
    response = client.chat.completions.create(
        model=os.environ["LLM_MODEL"],
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        temperature=float(os.getenv("LLM_TEMPERATURE", "0.2")),
        max_tokens=int(os.getenv("LLM_MAX_TOKENS", "1024")),
        **options,
    )
    choice = response.choices[0]
    content = choice.message.content or ""
    if "</think>" in content:
        content = content.rsplit("</think>", 1)[1]
    answer = content.strip()
    if choice.finish_reason == "length":
        raise RuntimeError("LLM response was truncated; increase LLM_MAX_TOKENS or disable reasoning.")
    return answer


if __name__ == "__main__":
    prompt = " ".join(sys.argv[1:]) or "Describe one thing a visitor could look for in a museum."
    print(chat_completion(prompt))
