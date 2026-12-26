"""Refresh public Unbound chat model data. Uses Python 3.11+ and no API key."""
import json
import re
import sys
import urllib.request
from decimal import Decimal
from pathlib import Path

URL = "https://useunbound.ai/opencode/models.json"
API = "https://api.useunbound.ai/v1"
ROOT = Path(__file__).resolve().parent
MODEL_FIELDS = {"id", "name", "context_length", "max_output_tokens", "input_modalities",
                "tools", "streaming", "reasoning", "pricing"}
EFFORT_LEVELS = ("low", "medium", "high", "xhigh", "max")


def validate_effort(effort):
    if not isinstance(effort, dict) or set(effort) - {"levels", "default"}:
        raise ValueError("Invalid effort metadata")
    levels = effort.get("levels")
    # The feed lists a unique, ordered subset of supported reasoning levels.
    if (not isinstance(levels, list) or len(levels) < 2
            or levels != [level for level in EFFORT_LEVELS if level in levels]
            or ("default" in effort and effort["default"] not in levels)):
        raise ValueError("Invalid effort levels or default")


def validate(feed):
    if (feed["schema"], feed["currency"], feed["unit"]) != (1, "USD", "per_1m_tokens"):
        raise ValueError("Unexpected price units")
    seen = set()
    for m in feed["data"]:
        if set(m) - {"family", "effort"} != MODEL_FIELDS:
            raise ValueError("Unexpected fields")
        if "family" in m and (not isinstance(m["family"], str)
                              or not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", m["family"])):
            raise ValueError("Invalid model family")
        if "effort" in m:
            validate_effort(m["effort"])
        identifier = m["id"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,159}", identifier) or identifier in seen:
            raise ValueError("Invalid or duplicate model ID")
        seen.add(identifier)
        if not re.fullmatch(r"[\w .,:()/+\-]{1,180}", m["name"]):
            raise ValueError("Invalid model label")
        if not all(type(m[k]) is int for k in ("context_length", "max_output_tokens")) or not (
            0 < m["max_output_tokens"] <= m["context_length"]
        ):
            raise ValueError("Invalid limits")
        if (m["input_modalities"] not in (["text"], ["text", "image"], ["image", "text"])
                or any(type(m[k]) is not bool for k in ("tools", "streaming"))
                or m["reasoning"] not in (None, True, False)):
            raise ValueError("Invalid capabilities")
        prices = m["pricing"]
        if set(prices) != {"input", "output", "cached_input"}:
            raise ValueError("Unexpected price fields")
        for key, price in prices.items():
            if key == "cached_input" and price is None:
                continue
            if not isinstance(price, str) or not re.fullmatch(r"\d{1,7}(\.\d{1,9})?", price):
                raise ValueError("Invalid price")
    if not seen:
        raise ValueError("Empty catalog")
    return seen


def rows(feed, previous):
    ids = validate(feed)
    if len(ids) < len(previous) * 0.8:
        raise ValueError("Review unusually large catalog change")
    retired = set(feed.get("retired", []))
    if ids & retired:
        raise ValueError("An active model is marked retired")
    pending = [m for m in previous if m["id"] not in ids | retired]
    return sorted(feed["data"] + pending, key=lambda m: m["id"])


def pricing(m):
    def per_token(key):
        return float(Decimal(m["pricing"][key]) / 1_000_000)
    rates = {
        "input_cost_per_token": per_token("input"),
        "output_cost_per_token": per_token("output"),
    }
    if m["pricing"]["cached_input"] is not None:
        rates["cache_read_input_token_cost"] = per_token("cached_input")
    return rates


def dump(value):
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=True, allow_nan=False) + "\n"


def generate(models):
    labels, deployments = [], []
    table = ["# Unbound AI chat models", "",
             "Retail prices in USD per million tokens. Use the ID in your client. "
             "Reserve space in the context window for the answer.", "",
             "| Model | ID | Context | Max output | Tools | Vision | Input | Cached input | Output |",
             "|---|---|---:|---:|:---:|:---:|---:|---:|---:|"]
    for m in models:
        key = m["id"]
        labels.append({"id": key, "label": m["name"]})
        rates = pricing(m)
        vision = "image" in m["input_modalities"]
        deployments.append({
            "model_name": "unbound/" + key,
            "litellm_params": {
                "model": "openai/" + key,
                "api_base": API,
                "api_key": "os.environ/UNBOUND_API_KEY",
                **rates,
            },
            "model_info": {
                **rates,
                "max_input_tokens": m["context_length"],
                "max_output_tokens": m["max_output_tokens"],
                "mode": "chat",
                "supports_function_calling": m["tools"],
                "supports_vision": vision,
            },
        })
        p = m["pricing"]
        table.append(f"| {m['name']} | `{key}` | {m['context_length']:,} | {m['max_output_tokens']:,} | "
                     f"{'Yes' if m['tools'] else 'No'} | {'Yes' if vision else 'No'} | "
                     f"{p['input']} | {p['cached_input'] or '-'} | {p['output']} |")
    return {"models.json": dump(models), "suggestions.js": "export default " + dump(labels).rstrip() + ";\n",
            "litellm.yaml": dump({"model_list": deployments}), "MODELS.md": "\n".join(table) + "\n"}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        models = json.loads((ROOT / "models.json").read_text(encoding="utf8"))
        validate({"schema": 1, "currency": "USD", "unit": "per_1m_tokens", "data": models})
        for path, content in generate(models).items():
            if (ROOT / path).read_text(encoding="utf8") != content:
                raise ValueError("Stale file " + path)
    else:
        request = urllib.request.Request(URL, headers={"User-Agent": "UnboundAI-catalog/1.0"})
        with urllib.request.urlopen(request, timeout=20) as response:
            if response.url != URL:
                raise ValueError("Unexpected catalog redirect")
            feed = json.loads(response.read(2_000_000))
        path = ROOT / "models.json"
        models = rows(feed, json.loads(path.read_text(encoding="utf8")) if path.exists() else [])
        for filename, content in generate(models).items():
            path = ROOT / filename
            temp = path.with_suffix(path.suffix + ".tmp")
            temp.write_text(content, encoding="utf8", newline="\n")
            temp.replace(path)
    print(f"{len(models)} chat models")


if __name__ == "__main__":
    main()
