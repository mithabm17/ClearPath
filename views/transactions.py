"""Transaction Monitoring page: view/filter, add, sample data tools, details and delete."""
from datetime import datetime

import pandas as pd
import streamlit as st

import aml_engine
import blockchain
import database as db
import sample_data
import ui

SHOW_COLS = ["txn_id", "sender", "receiver", "amount", "timestamp", "txn_type", "risk_score", "risk_level", "suspicious", "reasons"]


def render():
    ui.header("Transaction Monitoring", "Search, filter, add and inspect transactions. Every new transaction is mined into the ledger and screened by the AML rules.")
    t1, t2, t3, t4 = st.tabs(["📋 All transactions", "➕ Add transaction", "🧪 Sample data", "🔎 Details"])
    with t1:
        _list_tab()
    with t2:
        _add_tab()
    with t3:
        _sample_tab()
    with t4:
        _detail_tab()


def _list_tab():
    df = db.query_df("SELECT * FROM transactions ORDER BY timestamp DESC")
    if df.empty:
        st.info("No transactions yet. Add one or load sample data from the other tabs.")
        return
    c1, c2, c3, c4 = st.columns(4)
    q = c1.text_input("Search transaction ID")
    senders = c2.multiselect("Sender", sorted(df["sender"].unique()))
    receivers = c3.multiselect("Receiver", sorted(df["receiver"].unique()))
    types = c4.multiselect("Type", sorted(df["txn_type"].dropna().unique()))
    c5, c6, c7, c8 = st.columns(4)
    levels = c5.multiselect("Risk level", ["Low", "Medium", "High"])
    amin = c6.number_input("Min amount", min_value=0.0, value=0.0, step=100.0)
    amax = c7.number_input("Max amount", min_value=0.0, value=float(df["amount"].max()), step=100.0)
    ts = pd.to_datetime(df["timestamp"])
    rng = c8.date_input("Date range", value=(ts.min().date(), ts.max().date()))
    f = df.copy()
    f["_d"] = ts.dt.date
    if q:
        f = f[f["txn_id"].str.contains(q.strip(), case=False)]
    if senders:
        f = f[f["sender"].isin(senders)]
    if receivers:
        f = f[f["receiver"].isin(receivers)]
    if types:
        f = f[f["txn_type"].isin(types)]
    if levels:
        f = f[f["risk_level"].isin(levels)]
    f = f[(f["amount"] >= amin) & (f["amount"] <= amax)]
    if isinstance(rng, (tuple, list)) and len(rng) == 2:
        f = f[(f["_d"] >= rng[0]) & (f["_d"] <= rng[1])]
    st.caption(f"Showing {len(f):,} of {len(df):,} transactions")
    f = f.drop(columns="_d")
    st.dataframe(f[SHOW_COLS], hide_index=True, use_container_width=True, height=430, column_config={
        "risk_score": st.column_config.ProgressColumn("risk_score", min_value=0, max_value=100, format="%d"),
        "amount": st.column_config.NumberColumn("amount (₹)", format="%.2f"),
        "suspicious": st.column_config.CheckboxColumn("suspicious")})
    st.download_button("⬇️ Export filtered transactions (CSV)", f.to_csv(index=False).encode("utf-8"),
                       "clearpath_transactions.csv", "text/csv")


def _add_tab():
    now = datetime.now()
    with st.form("add_txn"):
        c1, c2 = st.columns(2)
        sender = c1.text_input("Sender account", "ACC-1001")
        receiver = c2.text_input("Receiver account", "ACC-1002")
        amount = c1.number_input("Amount (₹)", min_value=1.0, value=1000.0, step=100.0)
        ttype = c2.selectbox("Transaction type", sample_data.TYPES)
        day = c1.date_input("Date", value=now.date())
        tm = c2.time_input("Time", value=now.time().replace(microsecond=0))
        desc = st.text_input("Description", "Manual entry")
        go = st.form_submit_button("Add transaction and run AML detection", type="primary")
    if not go:
        return
    sender, receiver = sender.strip().upper(), receiver.strip().upper()
    if not sender or not receiver:
        st.error("Both sender and receiver accounts are required.")
    elif sender == receiver:
        st.error("Sender and receiver must be different accounts.")
    else:
        tid = sample_data.new_id()
        db.insert_transactions([{"txn_id": tid, "sender": sender, "receiver": receiver, "amount": float(amount),
                                 "timestamp": datetime.combine(day, tm).strftime("%Y-%m-%d %H:%M:%S"),
                                 "txn_type": ttype, "description": desc, "is_synthetic": 0}])
        aml_engine.process_new_transactions()
        row = db.query_df("SELECT * FROM transactions WHERE txn_id=?", (tid,)).iloc[0]
        st.success(f"Added **{tid}** to block #{int(row['block_index'])}. Risk score **{row['risk_score']}** ({row['risk_level']}).")
        st.write(row["reasons"] or "No AML rule was triggered by this transaction.")


def _sample_tab():
    st.info("All demo data is **synthetic**. Nothing connects to real banks, wallets or services.")
    c1, c2 = st.columns(2)
    with c1:
        n = st.number_input("Random normal transactions to add", 1, 200, 20)
        if st.button("Generate random transactions"):
            sample_data.add_random(n)
            st.success(f"Added {n} transactions (mined and screened).")
        if st.button("Inject suspicious scenarios"):
            sample_data.add_patterns()
            st.success("Added one example of every suspicious pattern.")
    with c2:
        sure = st.checkbox("I understand this deletes all current data")
        if st.button("Reset to the original sample dataset", disabled=not sure):
            with st.spinner("Rebuilding database and ledger..."):
                sample_data.load_sample()
            st.success("Database reset to the sample dataset.")
        if st.button("Clear everything (empty database)", disabled=not sure):
            sample_data.clear_all()
            blockchain.ensure_genesis()
            st.success("Database cleared. Pages show empty states until you add data.")


def _detail_tab():
    df = db.query_df("SELECT txn_id, timestamp FROM transactions ORDER BY timestamp DESC")
    if df.empty:
        st.info("No transactions to show.")
        return
    tid = st.selectbox("Transaction ID", df["txn_id"])
    row = db.query_df("SELECT * FROM transactions WHERE txn_id=?", (tid,)).iloc[0]
    c = st.columns(4)
    ui.card(c[0], "Amount", ui.money(row["amount"]), row["txn_type"])
    ui.card(c[1], "Risk score", f"{row['risk_score']}/100", row["risk_level"], ui.RISK_COLORS[row["risk_level"]])
    ui.card(c[2], "Sender → Receiver", f"{row['sender']}", f"→ {row['receiver']}", ui.BLUE)
    ui.card(c[3], "Ledger block", "pending" if pd.isna(row["block_index"]) else f"#{int(row['block_index'])}", row["timestamp"], ui.GREEN)
    st.write("")
    st.markdown(f"**Description:** {row['description']}")
    st.markdown("**Detection reasons:**")
    for hit in db.query_df("SELECT * FROM alerts WHERE txn_id=?", (tid,)).itertuples():
        st.markdown(f"- **{hit.alert_type}**: {hit.reason}  \n  *Recommended action:* {hit.action}")
    if not row["reasons"]:
        st.caption("No AML rules were triggered.")
    if st.checkbox("Delete this transaction", key=f"del_{tid}"):
        st.warning("The transaction and its alerts are removed. The ledger block stays unchanged (append-only).")
        if st.button("Confirm delete", type="primary"):
            db.delete_transaction(tid)
            aml_engine.run_detection()
            st.success("Deleted.")
            st.rerun()
