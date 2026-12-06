"""Free, loopback-only Ollama inference for the factory."""
import json
from urllib.request import Request, urlopen

MODEL = "qwen2.5-coder:3b"
URL = "http://127.0.0.1:11434/api/chat"


def chat(system, payload, budget, structured=True):
    body = {
        "model": MODEL,
        "stream": False,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": json.dumps(payload)}],
        "options": {"temperature": 0, "num_ctx": 16384,
                    "num_predict": budget, "num_thread": 4},
    }
    if structured:
        body["format"] = "json"
    request = Request(URL, data=json.dumps(body).encode(),
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=900) as response:
        result = json.load(response)
    if result.get("done") is not True or result.get("done_reason") != "stop":
        raise ValueError("Incomplete Ollama response")
    content = result["message"]["content"]
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Empty Ollama response")
    return content, {"input_tokens": result.get("prompt_eval_count", 0),
                     "output_tokens": result.get("eval_count", 0)}
