# LightLens

Plain-language explainer for Lightchain data, built for the Build with Lightchain program (Chain track).

Paste a transaction, an error log, smart contract code, or a wallet address with its activity. LightLens sends it to the Lightchain API (OpenAI-compatible) and returns a beginner-friendly explanation with headings: what happened, key facts, what to do next. Every answer shows its proof of computation: model, job_id, tx_hash, and worker, straight from the API response.

Contract mode is an explanation, not an official audit, and the prompt says so. Wallet mode requires a 0x address and only summarizes activity you paste; it never invents a balance or holding.

Results are kept in a local browser history (open or delete past explanations, nothing uploaded) and can be shared or copied with their proof attached.

## Run

Python 3.10+, no dependencies.

```bash
export LIGHTCHAIN_API_KEY=your_key_here
python3 server.py
# open http://127.0.0.1:8787
```

Optional: `LIGHTCHAIN_MODEL` (default `glm-4.7-flash`), `LIGHTCHAIN_API_BASE` (default mainnet `https://chat-api.mainnet.lightchain.ai/v1`, testnet `https://chat-api.testnet.lightchain.ai/v1`), `PORT`.

The key lives only in the server environment. It is never sent to the browser and never committed.

## Test

```bash
python3 -m unittest discover -s tests -v
```

## Verified live

- `GET /v1/models` on mainnet returned 11 models including `glm-4.7-flash`, `qwen3-coder-next`, `llama3-70b`.
- A real `POST /v1/chat/completions` returned job_id `228419` and tx_hash `0x6deea7c0caa63df7ee8120a4cdb3871da92801eadd0b5fe52304c50c873f743c`.

## Maintainer

Herlianto (GitHub cunong05, Discord ersyh). MIT license. Ready to transfer to the Lightchain DAO GitHub organization if accepted.
