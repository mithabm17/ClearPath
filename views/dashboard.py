"""Dashboard page: headline metrics and six interactive charts."""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

import blockchain
import database as db
import ui
from aml_engine import account_risk_table


def render():
    ui.header("Dashboard", "Live overview of simulated transactions, AML risk and ledger health")
    df = db.query_df("SELECT * FROM transactions")
    chain = blockchain.verify_chain()
    blocks = int(db.query_df("SELECT COUNT(*) n FROM blocks").iloc[0, 0])
    cols = st.columns(6)
    ui.card(cols[0], "Total transactions", f"{len(df):,}", "synthetic data")
    ui.card(cols[1], "Total value", ui.money(df["amount"].sum()), "all accounts", ui.BLUE)
    ui.card(cols[2], "Suspicious", f"{int(df['suspicious'].sum()):,}", "at least one rule hit", "#F59E0B")
    ui.card(cols[3], "High risk", f"{int((df['risk_level'] == 'High').sum()):,}", "score 60-100", "#EF4444")
    ui.card(cols[4], "Ledger blocks", f"{blocks:,}", "incl. genesis", ui.GREEN)
    ui.card(cols[5], "Integrity", "✅ Verified" if chain["ok"] else "❌ Compromised",
            "ledger check", ui.GREEN if chain["ok"] else "#EF4444")
    st.write("")
    if df.empty:
        st.info("No transactions yet. Go to **Transaction Monitoring → Sample Data** to load the synthetic dataset, or add one manually.")
        return

    d = df.copy()
    d["date"] = pd.to_datetime(d["timestamp"]).dt.date
    c1, c2 = st.columns(2)
    daily = d.groupby("date").agg(Transactions=("txn_id", "count")).reset_index()
    c1.plotly_chart(ui.style_fig(px.bar(daily, x="date", y="Transactions", title="Transaction volume over time",
                                        color_discrete_sequence=[ui.TEAL])), use_container_width=True)
    rc = d["risk_level"].value_counts()
    rdf = pd.DataFrame({"Risk level": ["Low", "Medium", "High"], "Count": [int(rc.get(k, 0)) for k in ("Low", "Medium", "High")]})
    c2.plotly_chart(ui.style_fig(px.pie(rdf, names="Risk level", values="Count", hole=0.55, title="Risk level distribution",
                                        color="Risk level", color_discrete_map=ui.RISK_COLORS)), use_container_width=True)
    c3, c4 = st.columns(2)
    c3.plotly_chart(ui.style_fig(px.histogram(d, x="amount", nbins=30, log_y=True, title="Transaction amount distribution",
                                              color_discrete_sequence=[ui.BLUE])), use_container_width=True)
    d["Status"] = np.where(d["suspicious"] == 1, "Suspicious", "Normal")
    sv = d.groupby("Status").size().reset_index(name="Count")
    c4.plotly_chart(ui.style_fig(px.bar(sv, x="Status", y="Count", color="Status", title="Suspicious vs normal",
                                        color_discrete_map={"Suspicious": "#F59E0B", "Normal": ui.GREEN})), use_container_width=True)
    c5, c6 = st.columns(2)
    top = account_risk_table(d).head(10)
    fig = px.bar(top, x="risk_score", y="account", orientation="h", color="risk_level", title="Top risky accounts",
                 color_discrete_map=ui.RISK_COLORS, range_x=[0, 100])
    fig.update_yaxes(autorange="reversed")
    c5.plotly_chart(ui.style_fig(fig), use_container_width=True)
    tv = d.groupby("txn_type").size().reset_index(name="Count")
    c6.plotly_chart(ui.style_fig(px.pie(tv, names="txn_type", values="Count", hole=0.45, title="Transaction type distribution",
                                        color_discrete_sequence=[ui.TEAL, ui.BLUE, ui.GREEN, "#6366F1", "#0EA5E9"])), use_container_width=True)
