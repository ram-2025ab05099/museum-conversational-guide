"""Serve local Qwen3-4B through a minimal OpenAI-compatible chat endpoint."""

import argparse
import time
import uuid
from pathlib import Path


MODEL_ID = "Qwen/Qwen3-4B"


def final_answer(tokenizer, generated):
    """Decode only tokens after a completed Qwen thinking block, if present."""
    token_ids = generated.tolist()
    think_start = tokenizer.convert_tokens_to_ids("<think>")
    think_end = tokenizer.convert_tokens_to_ids("</think>")
    if think_end in token_ids:
        token_ids = token_ids[token_ids.index(think_end) + 1:]
    elif think_start in token_ids:
        return ""
    return tokenizer.decode(token_ids, skip_special_tokens=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, default=Path(__file__).resolve().parent / "models" / "qwen3-4b")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    args = parser.parse_args()

    import torch
    import uvicorn
    from fastapi import FastAPI, HTTPException
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = ("cuda" if torch.cuda.is_available() else "cpu") if args.device == "auto" else args.device
    if device == "cuda" and not torch.cuda.is_available():
        parser.error("CUDA was requested but is unavailable")
    dtype = torch.float16 if device == "cuda" else torch.float32
    tokenizer = AutoTokenizer.from_pretrained(args.model_dir, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(args.model_dir, dtype=dtype, local_files_only=True).to(device)
    model.eval()
    app = FastAPI()

    @app.post("/v1/chat/completions")
    def chat_completions(request: dict):
        if request.get("model") != MODEL_ID:
            raise HTTPException(400, f"Model must be {MODEL_ID}")
        messages = request.get("messages")
        if not isinstance(messages, list) or not messages:
            raise HTTPException(400, "messages must be a non-empty list")
        encoded = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                                enable_thinking=False, return_dict=True, return_tensors="pt")
        inputs = {key: value.to(device) for key, value in encoded.items()}
        input_length = inputs["input_ids"].shape[-1]
        max_tokens = int(request.get("max_tokens", 1024))
        temperature = float(request.get("temperature", 0.7))
        if max_tokens < 1 or temperature < 0:
            raise HTTPException(400, "max_tokens must be positive and temperature non-negative")
        options = {"max_new_tokens": max_tokens, "do_sample": temperature > 0,
                   "pad_token_id": tokenizer.eos_token_id}
        if temperature > 0:
            options["temperature"] = temperature
        with torch.inference_mode():
            output = model.generate(**inputs, **options)
        generated = output[0][input_length:]
        content = final_answer(tokenizer, generated)
        eos_ids = model.generation_config.eos_token_id
        eos_ids = [eos_ids] if isinstance(eos_ids, int) else list(eos_ids or [])
        finish_reason = "stop" if generated[-1].item() in eos_ids else "length" if len(generated) >= max_tokens else "stop"
        if finish_reason == "length":
            raise HTTPException(500, "No complete final answer within max_tokens")
        if not content:
            raise HTTPException(500, "No final answer was generated")
        return {"id": f"chatcmpl-{uuid.uuid4().hex}", "object": "chat.completion", "created": int(time.time()),
                "model": MODEL_ID, "choices": [{"index": 0, "message": {"role": "assistant", "content": content},
                                                 "finish_reason": finish_reason}]}

    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
