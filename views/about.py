"""About page: what ClearPath is, how it works and what it is not."""
import streamlit as st

import ui


def render():
    ui.header("About the Project", "ClearPath - Blockchain-Based Anti-Money Laundering Detection and Transaction Monitoring System")
    st.warning("Academic prototype. All data is synthetic. ClearPath never connects to real bank accounts, wallets or financial services.")
    st.markdown("""
**What it does.** ClearPath monitors simulated transactions, applies eight rule-based AML checks, gives each transaction a transparent
0-100 risk score, raises alerts for human review, and records every transaction in a tamper-evident, blockchain-style ledger.

**The eight rules.** Large transactions, rapid transactions, repeated transfers, structuring-like patterns, multiple senders to one receiver,
unusual frequency, circular flows and unusual activity compared with an account's history. All thresholds and point values are editable under *AML Alerts → Detection settings*.

**Risk score.** Sum of the points of every triggered rule, capped at 100. Low 0-29, Medium 30-59, High 60-100. Each score comes with plain-language reasons.

**The ledger.** Each block stores its index, timestamp, transactions, the previous block's hash, a nonce and its own SHA-256 hash.
Mining finds a nonce so the hash starts with a set number of zeroes (proof of work). Changing any block breaks its hash, and verification reports the failing block.

**Important limits.**
- This is a *local educational simulation*, not a real decentralized blockchain: one database, no peers, no consensus.
- Alerts are *risk indicators*. They do not prove money laundering and always need human review.
- Rules are simple on purpose so they can be explained. Real systems use far more data and machine learning.

**Technology.** Python, Streamlit, Pandas, SQLite, Plotly, NetworkX, hashlib (SHA-256), JSON, ReportLab.
""")
