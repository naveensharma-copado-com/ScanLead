# My LLM

**Author:** Naveen Sharma ([LinkedIn](https://www.linkedin.com/in/naveen-sharma-6b5443164/))

Your own GPT-style language model, written from scratch in PyTorch, that anyone can use as an **MCP server** (from any MCP client: desktop AI apps, Cursor, VS Code, and others) or through a plain REST API.

- `myllm/model.py`: the Transformer (attention, MLP, blocks, sampling), about 150 lines.
- `myllm/tokenizer.py`: byte-level tokenizer, works for any language (English, Hindi, code).
- `train.py`: trains the model on any `.txt` file or folder of text.
- `generate.py`: generate text from the command line.
- `mcp_server.py`: serves the model over MCP (stdio for local use, Streamable HTTP for remote users) plus `/v1/generate` and `/health`.
- `checkpoints/demo.pt`: a 0.8M-parameter demo model trained for ~7 minutes on CPU on Shakespeare, so the server works right after cloning.

## 1. Install

```bash
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Try the demo model

```bash
python generate.py --checkpoint checkpoints/demo.pt --prompt "ROMEO:"
```

## 3. Train your own model

Put your text in `data/` (books, docs, chats, code: anything you want the model to learn), then:

```bash
# Quick run on a laptop CPU (~7 min)
python train.py --data data/tinyshakespeare.txt --preset tiny --max-steps 1500

# Bigger model on a GPU (much better output)
python train.py --data data/ --preset small --max-steps 20000 --batch-size 64
```

| preset | params | where to train |
|---|---|---|
| `tiny` | ~0.8M | laptop CPU, minutes |
| `small` | ~10.7M | one GPU (free Colab/Kaggle works), under an hour |
| `medium` | ~85M | real GPU + hundreds of MB of text |

The best checkpoint is saved to `checkpoints/model.pt`, and the server picks it up automatically. Add `--resume` to keep training.

## 4. Use it as an MCP server

The server exposes:

- tool `generate(prompt, max_new_tokens, temperature, top_k, seed)`
- tool `model_info()`
- resource `myllm://model-card`

### Local (same computer)

Add this to your MCP client's config file (most clients, including Cursor and VS Code, use this format):

```json
{
  "mcpServers": {
    "my-llm": {
      "command": "/full/path/to/my-llm/.venv/bin/python",
      "args": ["/full/path/to/my-llm/mcp_server.py"]
    }
  }
}
```

### Remote (anyone on the internet)

```bash
MYLLM_API_KEY=choose-a-secret python mcp_server.py --http --port 8000
```

or with Docker:

```bash
docker build -t my-llm .
docker run -p 8000:8000 -e MYLLM_API_KEY=choose-a-secret my-llm
```

Deploy that container to any host (Render, Railway, Fly.io, Google Cloud Run, a VPS). Users then connect to `https://<your-host>/mcp` with the header `Authorization: Bearer <key>`:

```json
{
  "mcpServers": {
    "my-llm": {
      "url": "https://<your-host>/mcp",
      "headers": { "Authorization": "Bearer choose-a-secret" }
    }
  }
}
```

Leave `MYLLM_API_KEY` unset only if you want the model fully public. To give several people or orgs their own revocable keys, list them in `MYLLM_API_KEYS` (comma-separated). `MYLLM_MAX_TOKENS` (default 1000) caps tokens per request.

### Host it on Render in one click

`render.yaml` is a Render Blueprint: Render > New > Blueprint > pick this repo. It generates `MYLLM_API_KEY` for you.

### Salesforce

See [`salesforce/README.md`](salesforce/README.md): a chat component, Apex, and a Flow/Agentforce action that any org can install.

### REST API (no MCP)

```bash
curl -X POST https://<your-host>/v1/generate \
  -H "Authorization: Bearer choose-a-secret" \
  -d '{"prompt": "KING:", "max_new_tokens": 200, "temperature": 0.8}'
# {"completion": "..."}
```

## What to expect, and how to make it smarter

A model trained from scratch only knows the text you give it. The tiny demo learns spelling and Shakespeare-like structure; a `small` model on a GPU writes convincing paragraphs in your data's style. Chat-assistant quality (following instructions, answering questions) needs billions of tokens and many GPUs, so for that the usual route is to fine-tune an open-weight model (for example Qwen, Llama or Mistral) on your data and put it behind this same MCP server by swapping out `LocalLLM` in `myllm/inference.py`.

## Author

Naveen Sharma: https://www.linkedin.com/in/naveen-sharma-6b5443164/
