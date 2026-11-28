"""Transaction Network Graph page: filterable, directed, risk-coloured account graph."""
import pandas as pd
import streamlit as st

import database as db
import graph_analysis
import ui


def render():
    ui.header("Transaction Network Graph", "Accounts are nodes, transfers are arrows. Colour shows risk; white outline marks the selected account.")
    df = db.query_df("SELECT * FROM transactions")
    if df.empty:
        st.info("No transactions to draw yet. Load sample data or add a transaction.")
        return
    ts = pd.to_datetime(df["timestamp"])
    c1, c2, c3, c4 = st.columns(4)
    min_amt = c1.number_input("Minimum amount (₹)", min_value=0.0, value=0.0, step=500.0)
    levels = c2.multiselect("Risk level", ["Low", "Medium", "High"], default=["Low", "Medium", "High"])
    rng = c3.date_input("Date range", value=(ts.min().date(), ts.max().date()))
    acct = c4.selectbox("Account", ["All accounts"] + sorted(set(df["sender"]) | set(df["receiver"])))
    f = df[(df["amount"] >= min_amt) & (df["risk_level"].isin(levels))]
    ft = pd.to_datetime(f["timestamp"]).dt.date
    if isinstance(rng, (tuple, list)) and len(rng) == 2:
        f = f[(ft >= rng[0]) & (ft <= rng[1])]
    if acct != "All accounts":
        f = f[(f["sender"] == acct) | (f["receiver"] == acct)]
    G = graph_analysis.build_graph(f) if not f.empty else None
    m = st.columns(3)
    ui.card(m[0], "Accounts shown", G.number_of_nodes() if G else 0)
    ui.card(m[1], "Connections", G.number_of_edges() if G else 0, "unique sender → receiver pairs", ui.BLUE)
    ui.card(m[2], "Transactions", len(f), "after filters", ui.GREEN)
    st.plotly_chart(graph_analysis.network_figure(f, highlight=None if acct == "All accounts" else acct), use_container_width=True)
    st.caption("Hover over nodes and edge midpoints for details. Node size grows with the number of connections.")
