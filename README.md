# 🛡️ ClearPath

**Follow the money. Detect the risk.**

A blockchain-based Anti-Money Laundering (AML) detection and transaction monitoring system, built as a college mini-project with Python and Streamlit.

> **Academic prototype.** ClearPath uses **synthetic data only** and never connects to real bank accounts, crypto wallets or financial services. Alerts are risk indicators that need human review. They do not prove money laundering. The ledger is a local educational simulation, not a real decentralized blockchain.


---

## Features

- **Dashboard:** six headline metrics and six interactive charts that update as data changes.
- **Transaction monitoring:** search, filter, add, generate, delete and export (CSV) transactions. Every new transaction is mined into the ledger and screened by the AML rules automatically.
- **AML detection engine:** eight configurable rules with a transparent 0–100 risk score and a plain-language reason for every alert.
- **Alert management:** filter, search and sort alerts, and move them through *New → Under Review → Investigated → Resolved*.
- **Blockchain-style ledger:** SHA-256 hashed blocks, proof-of-work mining with adjustable difficulty, block explorer, transaction lookup, integrity verification and a tampering demonstration.
- **Network graph:** NetworkX and Plotly graph with directed edges, risk-coloured accounts and filters for amount, risk level, date and account.
- **Investigation center:** per-account history, connected accounts, related alerts, network view, notes and a downloadable report.
- **Reports:** summary, high-risk accounts, alert and rule breakdowns, ledger status and findings, exported as CSV, text or PDF.
- **Persistence:** everything is stored in SQLite, so data survives restarts.

## AML rules and risk scoring

| Rule | What it looks for | Default points |
|---|---|---|
| Large transaction | Amount at or above a threshold | +20 |
| Rapid transactions | Many transfers from one account within minutes | +15 |
| Repeated transfers | Several transfers between the same two accounts | +10 |
| Structuring-like pattern | Several amounts just under a reporting limit within a time window | +25 |
| Multiple senders | Many different accounts paying one receiver in a time window | +20 |
| Unusual frequency | Unusually many transactions in a day | +15 |
| Circular pattern | Money returning to its start (A → B → C → A), in order and with similar amounts | +25 |
| Unusual activity | Amount far above the account's own history | +15 |

The score is the sum of the points of every triggered rule, capped at 100.

| Score | Level |
|---|---|
| 0–29 | Low |
| 30–59 | Medium |
| 60–100 | High |

All thresholds and point values can be changed in the app under **AML Alerts → Detection settings**.

## How the ledger works

Each block stores its index, timestamp, transactions, the previous block's hash, a nonce and its own SHA-256 hash. Mining searches for a nonce that makes the hash start with a set number of zeroes. Changing any block changes its hash, so **Verify Blockchain Integrity** reports the block where the check fails.

## Tech stack

Python · Streamlit · Pandas · SQLite · Plotly · NetworkX · hashlib (SHA-256) · JSON · ReportLab

## Project structure

```
ClearPath/
├── app.py                 main app and sidebar navigation
├── database.py            SQLite tables and helpers
├── aml_engine.py          8 AML rules, risk scoring, alerts
├── blockchain.py          SHA-256 ledger, mining, verification, tampering demo
├── graph_analysis.py      NetworkX graph and Plotly figure
├── report_generator.py    report data, PDF and text export
├── sample_data.py         synthetic data with built-in suspicious patterns
├── ui.py                  CSS, metric cards, chart styling
├── requirements.txt
├── .streamlit/config.toml dark navy and teal theme
├── views/                 dashboard, transactions, alerts, blockchain_explorer,
│                          network_graph, investigation, reports, about
└── data/clearpath.db      created automatically on first run
```

The page folder is named `views` (not `pages`) because Streamlit builds its own menu from a folder named `pages`.

## Getting started

You need Python 3.11 or 3.12.

**Windows (PowerShell)**

```powershell
git clone https://github.com/YOUR-USERNAME/ClearPath.git
cd ClearPath
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

**macOS / Linux**

```bash
git clone https://github.com/YOUR-USERNAME/ClearPath.git
cd ClearPath
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

The app opens at <http://localhost:8501>. On the first run it loads about 170 synthetic transactions and mines the ledger, which takes a few seconds.

### Reset the data

Stop the app, delete `data/clearpath.db` and start it again. Or use **Transaction Monitoring → Sample data → Reset**.

## Troubleshooting

| Problem | Fix |
|---|---|
| `py` is not recognized | Use `python` instead, or install Python and tick "Add Python to PATH". |
| PowerShell blocks activation | Not needed. Use the `.\.venv\Scripts\python.exe` commands above. |
| `No module named streamlit` | Run it through the venv: `.\.venv\Scripts\python.exe -m streamlit run app.py` |
| Port 8501 is busy | Add `--server.port 8502` to the run command. |
| No PDF button | `.\.venv\Scripts\python.exe -m pip install reportlab` |
| Install fails on a very new Python | Use Python 3.11 or 3.12 and recreate `.venv`. |

## Limitations

- Local single-node simulation with no peers or consensus.
- Simple rule-based detection, no machine learning.
- Synthetic data only, and no user login.
- Deleting a transaction does not remove its block (the ledger is append-only by design).

## Future enhancements

Machine-learning anomaly detection, real-time transaction streaming, user roles and login, a multi-node chain with consensus, sanctions-list checks and email alerts for high-risk cases.

## Author

Mitha BM· [GitHub](https://github.com/mithabm17) · [LinkedIn](https://www.linkedin.com/in/mitha-bm)

Built as a college mini-project.
