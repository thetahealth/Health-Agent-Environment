"""Configure an OpenAI-compatible endpoint and check its tool round trip."""
from __future__ import annotations

from ipaddress import ip_address
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit


def endpoint(url: str, api: str = "chat") -> str:
    split = urlsplit(url)
    if (split.scheme not in ("http", "https") or not split.hostname or split.username is not None
            or split.query or split.fragment):
        raise ValueError("give an HTTP(S) base URL or endpoint without credentials, query or fragment")
    split.port  # Validate the port before handing the URL to the runner.
    path = split.path.rstrip("/")
    suffix = "/responses" if api == "responses" else "/chat/completions"
    if not path.endswith(suffix):
        if path.endswith(("/responses", "/chat/completions")):
            raise ValueError(f"the endpoint path must match --api {api}")
        path += suffix
    return urlunsplit(split._replace(path=path))


def local_host(url: str) -> str | None:
    host = urlsplit(url).hostname
    if host == "localhost":
        return host
    try:
        return host if ip_address(host).is_loopback else None
    except ValueError:
        return None


def env_name(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", name):
        raise ValueError("give an API key environment variable name")
    return name


def key_for(url: str, name: str) -> str:
    key = os.environ.get(name)
    if key:
        return key
    if local_host(url):
        return "haenv-bench-local-placeholder"
    raise ValueError(f"set {name} in your environment to use this solver endpoint")


def redact(text: str, secrets: list[str]) -> str:
    for key in sorted(set(filter(None, secrets)), key=len, reverse=True):
        text = text.replace(key, "[redacted]")
        text = text.replace(json.dumps(key, ensure_ascii=True)[1:-1], "[redacted]")
    return text


def error_message(error: Exception) -> str:
    if isinstance(error, URLError) and not isinstance(error, HTTPError):
        return f"no connection ({getattr(error.reason, 'strerror', None) or error.reason})"
    detail = getattr(error, "haenv_error_body", "") or str(error)
    try:
        data = json.loads(detail)
        if isinstance(data, dict):
            message = data.get("error", data)
            detail = str(message.get("message") or message) if isinstance(message, dict) else str(message)
    except ValueError:
        pass
    return detail


def preflight(model: dict, backend: dict, key: str) -> bool:
    """Return whether to echo reasoning. This caps the probe at three 4096-token replies."""
    from haenv.interaction.query.solver import _openai_turn, as_query_solver
    from haenv.runtime.solvers import OpenAICompatSolver, _ensure_no_proxy
    from haenv.runtime.transport import check_extra_body, check_sampling, make_envelope
    from haenv.runtime.wire_forms import configure

    name, route = "model-under-test", model["backend"]
    solver = OpenAICompatSolver(name, model["model"], key, 30, retries=0,
                               max_tokens=min(4096, model["max_tokens"]), url=backend["url"],
                               backend=route, max_tokens_field=backend["max_tokens_field"],
                               stream=model["stream"], reasoning_effort=model["reasoning_effort"],
                               sampling=check_sampling(name, route, model["sampling"]),
                               extra_body=check_extra_body(name, model["extra_body"]))
    solver.proxy = "env"
    if host := local_host(backend["url"]):
        _ensure_no_proxy({host})
    configure(solver, backend)
    solver = as_query_solver(solver, {})
    system = "Call ping once. After receiving the tool result, answer with a JSON object."
    tools = [{"name": "ping", "description": "Returns a test value.",
              "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False}}]
    messages = [{"role": "user", "content": "Call ping and then report its result."}]

    def ask(choice: str, *, echo: bool = True):
        return _openai_turn(solver._post(make_envelope(system, messages, tools, choice)), echo_reasoning=echo)

    try:
        turn = ask("auto")
        if len(turn.tool_calls) != 1 or turn.tool_calls[0]["name"] != "ping":
            detail = " (the model mentioned the Responses API)" if "responses api" in turn.content.lower() else ""
            raise ValueError("the model did not call the ping tool" + detail)
        messages.extend([{"role": "assistant", "content": turn.content,
                          "tool_calls": turn.tool_calls, "native": turn.native},
                         {"role": "tool", "tool_call_id": turn.tool_calls[0]["id"],
                          "name": "ping", "content": {"ok": True}}])
        echo = True
        try:
            final = ask("none")
        except Exception as error:
            if not (turn.native or {}).get("reasoning_content") or "reasoning" not in error_message(error).lower():
                raise
            messages[-2]["native"] = {k: v for k, v in turn.native.items() if k != "reasoning_content"}
            final, echo = ask("none"), False
        if not final.content.strip() or final.tool_calls:
            raise ValueError("the model did not answer after receiving the tool result")
        return echo
    except Exception as error:
        message = redact(error_message(error), [key])
        message = " ".join(message.split())[:360]
        punctuation = "" if message.endswith((".", "!", "?")) else "."
        hint = (" Try --api responses." if backend["api"] == "chat" and "responses" in message.lower() else
                " Check --base-url and --model." if getattr(error, "code", None) == 404 else "")
        raise ValueError(f"the test request to {backend['url']} failed: {message}{punctuation}{hint}") from None
