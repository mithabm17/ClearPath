"""Investigation Center: deep dive into one account with notes and a downloadable report."""
from datetime import datetime

import pandas as pd
import streamlit as st

import database as db
import graph_analysis
import report_generator as rg
import ui
from aml_engine import account_risk_table


def render():
    ui.header("Investigation Center", "Select an account, review its activity and record findings.")
    df = db.query_df("SELECT * FROM transactions")
    if df.empty:
        st.info("No transactions to investigate yet.")
        return
    art = account_risk_table(df)
    score = dict(zip(art["account"], art["risk_score"]))
    acct = st.selectbox("Account", list(art["account"]), format_func=lambda a: f"{a}   (risk {score[a]})")
    sub = df[(df["sender"] == acct) | (df["receiver"] == acct)].sort_values("timestamp", ascending=False)
    out, inc = sub[sub["sender"] == acct], sub[sub["receiver"] == acct]
    cols = st.columns(6)
    ui.card(cols[0], "Account risk score", f"{score[acct]}/100", "highest txn score", ui.RISK_COLORS[aml_level(score[acct])])
    ui.card(cols[1], "Incoming", ui.money(inc["amount"].sum()), f"{len(inc)} transactions", ui.GREEN)
    ui.card(cols[2], "Outgoing", ui.money(out["amount"].sum()), f"{len(out)} transactions", ui.BLUE)
    ui.card(cols[3], "Transactions", len(sub))
    ui.card(cols[4], "Average amount", ui.money(sub["amount"].mean()), "", ui.BLUE)
    ui.card(cols[5], "High-risk txns", int((sub["risk_level"] == "High").sum()), "", "#EF4444")
    st.write("")

    t1, t2, t3, t4, t5 = st.tabs(["📜 History", "🔗 Connected accounts", "🚨 Related alerts", "🕸️ Network", "📝 Notes and report"])
    with t1:
        st.dataframe(sub[["txn_id", "sender", "receiver", "amount", "timestamp", "txn_type", "risk_score", "risk_level", "reasons"]],
                     hide_index=True, use_container_width=True)
    with t2:
        o = out.groupby("receiver").agg(sent_amount=("amount", "sum"), sent_txns=("txn_id", "count")).rename_axis("account")
        i = inc.groupby("sender").agg(received_amount=("amount", "sum"), received_txns=("txn_id", "count")).rename_axis("account")
        st.dataframe(o.join(i, how="outer").fillna(0).reset_index(), hide_index=True, use_container_width=True)
    with t3:
        al = db.query_df("SELECT * FROM alerts WHERE account=? OR txn_id IN "
                         "(SELECT txn_id FROM transactions WHERE sender=? OR receiver=?) ORDER BY risk_score DESC", (acct, acct, acct))
        if al.empty:
            st.success("No alerts are linked to this account.")
        else:
            st.dataframe(al[["alert_id", "txn_id", "alert_type", "risk_score", "risk_level", "reason", "status", "action"]],
                         hide_index=True, use_container_width=True)
    with t4:
        st.plotly_chart(graph_analysis.network_figure(sub, highlight=acct, height=520), use_container_width=True)
    with t5:
        inv = db.query_df("SELECT status FROM investigations WHERE account=?", (acct,))
        options = ["Open", "Under Review", "Closed"]
        cur = inv.iloc[0]["status"] if not inv.empty else "Open"
        new_status = st.selectbox("Investigation status", options, index=options.index(cur))
        if st.button("Save status"):
            with db.conn() as c:
                c.execute("INSERT OR IGNORE INTO investigations (account, created_at) VALUES (?, ?)", (acct, _now()))
                c.execute("UPDATE investigations SET status=? WHERE account=?", (new_status, acct))
            st.success("Investigation status saved.")
        note = st.text_area("Add an investigation note", placeholder="e.g. Pattern matches structuring; requesting customer explanation.")
        if st.button("Save note", type="primary"):
            if note.strip():
                with db.conn() as c:
                    c.execute("INSERT OR IGNORE INTO investigations (account, created_at) VALUES (?, ?)", (acct, _now()))
                    c.execute("INSERT INTO investigation_notes (account, note, created_at) VALUES (?, ?, ?)", (acct, note.strip(), _now()))
                st.rerun()
            else:
                st.warning("Write a note first.")
        for n in db.query_df("SELECT * FROM investigation_notes WHERE account=? ORDER BY note_id DESC", (acct,)).itertuples():
            st.markdown(f"> {n.note}\n>\n> *{n.created_at}*")
        rep = rg.build_report(acct)
        st.download_button("⬇️ Account report (text)", rg.report_to_text(rep).encode("utf-8"), f"clearpath_{acct}.txt")
        try:
            st.download_button("⬇️ Account report (PDF)", rg.report_to_pdf(rep), f"clearpath_{acct}.pdf", "application/pdf")
        except ImportError:
            st.caption("Install reportlab to enable PDF export.")


def aml_level(score):
    return "Low" if score < 30 else ("Medium" if score < 60 else "High")


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
