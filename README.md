# MiniMax Self-Healing ETL Pipelines

This experiment tests whether MiniMax M4 and the MiniMax Code Python SDK can help data engineers build pipelines that recover automatically. The workflow detects two sales ETL failures, asks the agent to patch the code, and verifies both repairs with tests.

## Setup

Use Python 3.12 or 3.13 and Node.js 24.2+ on Linux, macOS, or WSL. Install MiniMax Code and sign in. [MiniMax Code installation guide](https://github.com/MiniMax-AI/minimax-code#1-install-mcode)

```bash
npm install -g @minimax-ai/code@latest --registry=https://registry.npmjs.org/ --ignore-scripts=false --include=optional --allow-scripts=@minimax-ai/code,better-sqlite3
mcode login --region global
```

Complete sign-in in your browser. Use an account with MiniMax M4 access and available credits. Subscribe if needed. [MiniMax Token Plan](https://platform.minimax.io/subscribe/token-plan)

From the project root, start JupyterLab in an isolated environment and run all cells. On Windows, run these commands from your WSL terminal. The first code cell installs the experiment dependencies. Each run creates a fresh workspace under `sales-etl-work/`.

```bash
python -m pip install jupyterlab
python -m jupyterlab minimax-m4-self-healing-etl.ipynb
```

## Project files

- [Experiment notebook](minimax-m4-self-healing-etl.ipynb) runs both repairs in one agent session and records the results.
- [Starter pipeline](sales-etl-starter/) contains the broken ETL, sample CSVs, tests, and initial failure log.
- [Repaired pipeline](sales-etl-repaired/) contains the fixed ETL, repair report, and output CSVs.

## Results

- **Batch 1 — Day 1 sales.** The agent handled renamed columns and quarantined invalid dates and quantities. **5 tests passed.**
- **Batch 2 — Day 2 price formats.** The same agent session added decimal-comma parsing, then the notebook reran both test files. **6 tests passed.**

The combined run produced **8 accepted sales**, **6 quarantined rows**, and **$1,349.50** in revenue. The two repair turns took **61 seconds**, with an estimated pay-as-you-go equivalent of **$0.0439**.
