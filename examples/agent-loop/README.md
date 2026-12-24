# Answer a published set with your own agent loop

Install HAEnv and start an OpenAI-compatible chat endpoint. The example uses the Python standard library for HTTP.

```bash
python examples/agent-loop/answer.py --model my-model --answers agent-answers.jsonl --limit 1   # a short trial
haenv bench score agent-answers.jsonl --limit 1

python examples/agent-loop/answer.py --model my-model --answers agent-answers.jsonl             # the rest of the 300
haenv bench score agent-answers.jsonl
```

The default endpoint is `http://127.0.0.1:28000/v1/chat/completions`. Use `--endpoint` to select a different address and `--authenticate` if the endpoint needs a bearer token. Use `--set` with the set's directory if it is stored outside the package.

The loop sends the question's messages and tool definitions, returns each tool result to the model, and saves the final reply with any diagnosis purchases. Run it again with the same file to resume. For parallel runs of your own loop, pass a different zero-based `shard=(i, n)` to `questions` for each process. All shards can append to the same file.

## Use an MCP client

Install `haenv[serve]`, then register `haenv bench mcp` as a stdio server in your client. Use an absolute answers path if the client starts the server in a different directory.

```json
{
  "mcpServers": {
    "haenv": {
      "command": "haenv",
      "args": ["bench", "mcp", "--answers", "/path/to/agent-answers.jsonl"]
    }
  }
}
```

Call `next_question` and use the tools listed in its reply. Pass the model's final reply to `submit_answer` as `answer`, then call `next_question` again. `remaining` counts all unanswered questions in your selection, including the current one. You can give the server `--parts diagnosis,triage` or `--shard 0/2` to restrict that selection.

All records are synthetic and intended for evaluation only.
