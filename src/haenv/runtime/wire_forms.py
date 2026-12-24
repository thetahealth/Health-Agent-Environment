"""Endpoints that take a request in another form than chat completions.

Every request to an OpenAI-compatible endpoint is built, checked and accounted as a chat completion
(`transport.verify_wire`). A backend can say that its endpoint wants something else:

* `api: responses`  -- OpenAI's Responses API (`/v1/responses`); some models take function tools only there;
* `model_names`     -- the endpoint's own name of a model, e.g. `{deepseek-v4.1-flash: deepseek-flash}`.

The checked bytes are converted here right before they are sent, and the reply is converted back before anything
reads it, so the rest of the pipeline sees one form.
"""
from __future__ import annotations

import json

APIS = ("chat", "responses")


def configure(solver, backend: dict) -> None:
    """Copy the form declared by a backend entry to the solver that uses it."""
    api = backend.get("api") or "chat"
    if api not in APIS:
        raise ValueError(f"backend {solver.backend}: api must be one of {', '.join(APIS)}")
    if api == "responses" and solver.stream:
        raise ValueError(f"backend {solver.backend}: the Responses API is read without streaming; set stream: false")
    extra = getattr(solver, "extra_body", None) or {}
    if api == "responses" and (owned := sorted(extra.keys() & {"store", "include"})):
        raise ValueError(f"backend {solver.backend}: extra_body cannot set {', '.join(owned)} for the Responses API")
    solver.api = api
    solver.wire_model = (backend.get("model_names") or {}).get(solver.model)


def is_plain(solver) -> bool:
    return getattr(solver, "api", "chat") == "chat" and not getattr(solver, "wire_model", None)


def request_body(solver, body: bytes, prompt: str) -> bytes:
    """The bytes to send for a chat body that `verify_wire` accepted."""
    if is_plain(solver):
        return body
    data = json.loads(body)
    if getattr(solver, "wire_model", None):
        data["model"] = solver.wire_model
    if getattr(solver, "api", "chat") == "responses":
        data = _responses_request(data, prompt, getattr(solver, "max_tokens_field", "max_tokens"))
        data.update(getattr(solver, "extra_body", None) or {})
    return json.dumps(data).encode()


def chat_response(solver, response):
    """The endpoint's reply as a chat completion."""
    if getattr(solver, "api", "chat") != "responses" or not isinstance(response, dict):
        return response
    return _from_responses(response)


def _responses_request(chat: dict, prompt: str, max_tokens_field: str) -> dict:
    from haenv.runtime.transport import is_envelope
    if chat.get("response_format") is not None:
        raise ValueError("response_format is not converted for the Responses API")
    out = {"model": chat["model"], "max_output_tokens": chat[max_tokens_field], "store": False,
           # The model's reasoning goes back with its tool calls; without storage it travels encrypted.
           "include": ["reasoning.encrypted_content"]}
    if chat.get("reasoning_effort") is not None:
        out["reasoning"] = {"effort": chat["reasoning_effort"]}
    if "temperature" in chat:
        out["temperature"] = chat["temperature"]
    if not is_envelope(prompt):
        return {**out, "input": [{"role": m["role"], "content": m["content"]} for m in chat["messages"]]}
    envelope, items = json.loads(prompt), []
    if envelope.get("system"):
        items.append({"role": "system", "content": envelope["system"]})
    for message in envelope["messages"]:
        if message["role"] == "tool":
            items.append({"type": "function_call_output", "call_id": message["tool_call_id"],
                          "output": json.dumps(message["content"], ensure_ascii=False, separators=(",", ":"))})
        elif message["role"] == "assistant" and message.get("tool_calls"):
            output = (message.get("native") or {}).get("responses_output")
            if not output:
                raise ValueError("the model's own output items are missing from the conversation")
            items.extend(output)
        else:
            items.append({"role": message["role"], "content": message.get("content") or ""})
    out["input"] = items
    if envelope.get("tools"):
        out["tools"] = [{"type": "function", "name": t["name"], "description": t["description"],
                         "parameters": t.get("parameters") or {"type": "object", "properties": {}}, "strict": False}
                        for t in envelope["tools"]]
        out["tool_choice"] = envelope["tool_choice"]
    return out


def _from_responses(response: dict) -> dict:
    kept = {k: response[k] for k in ("id", "model") if response.get(k)}
    if response.get("status") == "failed" or response.get("error"):
        return {**kept, "error": response.get("error") or {"message": "the response failed"}}
    output = response.get("output") or []
    message = {"content": "".join(part.get("text") or "" for item in output if item.get("type") == "message"
                                  for part in item.get("content") or () if part.get("type") == "output_text")}
    calls = [{"id": item["call_id"], "type": "function",
              "function": {"name": item["name"], "arguments": item["arguments"]}}
             for item in output if item.get("type") == "function_call"]
    if calls:
        message["tool_calls"] = calls
    usage, counted = response.get("usage") or {}, None
    if "input_tokens" in usage and "output_tokens" in usage:
        counted = {"prompt_tokens": usage["input_tokens"], "completion_tokens": usage["output_tokens"],
                   "total_tokens": usage.get("total_tokens", usage["input_tokens"] + usage["output_tokens"]),
                   "prompt_tokens_details": usage.get("input_tokens_details"),
                   "completion_tokens_details": usage.get("output_tokens_details")}
    stopped_by = (response.get("incomplete_details") or {}).get("reason")
    finish = ("content_filter" if stopped_by == "content_filter" else "tool_calls" if calls else
              "stop" if response.get("status") == "completed" else "length")
    return {**kept, "usage": counted, "choices": [{"message": message, "finish_reason": finish}],
            "responses_output": output}
