"""Answer a synthetic HAEnv set with an OpenAI-compatible chat endpoint."""
import argparse
import getpass
import json
from urllib.request import Request, urlopen

from haenv.bench import questions


def complete(url, headers, model, messages, tools, final):
    body = {"model": model, "messages": messages}
    if tools:
        body.update(tools=tools, tool_choice="none" if final else "auto")
    request = Request(url, data=json.dumps(body).encode(), headers=headers)
    with urlopen(request, timeout=120) as response:
        return json.load(response)["choices"][0]["message"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--endpoint", default="http://127.0.0.1:28000/v1/chat/completions")
    parser.add_argument("--authenticate", action="store_true", help="Prompt for an endpoint token")
    parser.add_argument("--answers", default="answers.jsonl")
    parser.add_argument("--limit", type=int, help="only the first N questions of each part")
    parser.add_argument("--set", default="board-1.8")
    args = parser.parse_args()
    headers = {"Content-Type": "application/json"}
    if args.authenticate:
        headers["Authorization"] = "Bearer " + getpass.getpass("Endpoint token: ")

    with questions(set=args.set, answers=args.answers, limit=args.limit) as todo:
        for q in todo:
            messages = [{"role": "system", "content": q.system}] if q.system else []
            messages.append({"role": "user", "content": q.text})
            for turn in range(33):
                final = turn == 32
                if final:
                    messages.append({"role": "user", "content": "Give your final answer now."})
                reply = complete(args.endpoint, headers, args.model, messages, q.tools, final)
                calls = reply.get("tool_calls") or []
                if not calls:
                    q.answer(reply.get("content") or "")
                    print(q.id, flush=True)
                    break
                if final:
                    raise RuntimeError(f"{q.id} did not give a final answer")
                messages.append({**reply, "role": "assistant"})
                for call in calls:
                    function = call["function"]
                    result = q.call(function["name"], function.get("arguments"))
                    messages.append({"role": "tool", "tool_call_id": call["id"],
                                     "content": json.dumps(result, ensure_ascii=False)})


if __name__ == "__main__":
    main()
