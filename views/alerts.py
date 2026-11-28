"""AML Alerts page: manage alert status and configure detection thresholds."""
import pandas as pd
import streamlit as st

import aml_engine
import database as db
import ui

STATUSES = ["New", "Under Review", "Investigated", "Resolved"]
# (config key, label, step) - every value is editable and takes effect after "Save and re-run detection"
SETTINGS = [
    ("large_amount", "Large transaction threshold (₹)", 1000), ("rapid_count", "Rapid: transfers in window", 1),
    ("rapid_window_min", "Rapid: window (minutes)", 5), ("repeat_count", "Repeated: transfers between same pair", 1),
    ("struct_low", "Structuring: lower amount (₹)", 500), ("struct_high", "Structuring: upper amount (₹)", 500),
    ("struct_count", "Structuring: transfers needed", 1), ("struct_window_hours", "Structuring: window (hours)", 6),
    ("multi_senders", "Multiple senders: distinct senders", 1), ("multi_window_hours", "Multiple senders: window (hours)", 1),
    ("freq_count", "Frequency: transactions in window", 1), ("freq_window_hours", "Frequency: window (hours)", 1),
    ("unusual_multiplier", "Unusual: times the average", 1), ("unusual_min_history", "Unusual: minimum past transactions", 1),
    ("cycle_max_len", "Circular: max accounts in loop", 1), ("cycle_window_days", "Circular: window (days)", 1),
    ("cycle_tolerance_pct", "Circular: amount tolerance (%)", 5), ("cycle_min_amount", "Circular: minimum amount (₹)", 500)]
POINTS = [("pts_large", "Large transaction"), ("pts_rapid", "Rapid transactions"), ("pts_repeat", "Repeated transfers"),
          ("pts_structuring", "Structuring-like"), ("pts_multi_sender", "Multiple senders"),
          ("pts_frequency", "Unusual frequency"), ("pts_circular", "Circular pattern"), ("pts_unusual", "Unusual activity")]


def render():
    ui.header("AML Alerts", "Alerts are risk indicators that need human review. They do not prove wrongdoing.")
    t1, t2 = st.tabs(["🚨 Alert queue", "⚙️ Detection settings"])
    with t1:
        _queue()
    with t2:
        _settings()


def _queue():
    al = db.query_df("SELECT * FROM alerts")
    if al.empty:
        st.info("No alerts. Load sample data, add transactions, or lower the thresholds in Detection settings.")
        return
    cols = st.columns(4)
    for col, s in zip(cols, STATUSES):
        ui.card(col, s, int((al["status"] == s).sum()), "alerts")
    st.write("")
    c1, c2, c3, c4, c5 = st.columns(5)
    status = c1.multiselect("Status", STATUSES)
    level = c2.multiselect("Risk level", ["Low", "Medium", "High"])
    kind = c3.multiselect("Alert type", sorted(al["alert_type"].unique()))
    q = c4.text_input("Search transaction / account")
    order = c5.selectbox("Sort by", ["Risk score (high to low)", "Newest first", "Status", "Alert type"])
    f = al.copy()
    if status:
        f = f[f["status"].isin(status)]
    if level:
        f = f[f["risk_level"].isin(level)]
    if kind:
        f = f[f["alert_type"].isin(kind)]
    if q:
        f = f[f["txn_id"].str.contains(q.strip(), case=False) | f["account"].fillna("").str.contains(q.strip(), case=False)]
    sort = {"Risk score (high to low)": ("risk_score", False), "Newest first": ("alert_id", False),
            "Status": ("status", True), "Alert type": ("alert_type", True)}[order]
    f = f.sort_values(sort[0], ascending=sort[1])
    view = f[["alert_id", "txn_id", "account", "alert_type", "risk_score", "risk_level", "reason", "timestamp", "status", "action"]].reset_index(drop=True)
    st.caption("Change the **status** cell, then press Save.")
    edited = st.data_editor(view, hide_index=True, use_container_width=True, height=430, key="alert_editor",
                            disabled=[c for c in view.columns if c != "status"],
                            column_config={"status": st.column_config.SelectboxColumn("status", options=STATUSES, required=True),
                                           "risk_score": st.column_config.ProgressColumn("risk_score", min_value=0, max_value=100, format="%d")})
    if st.button("💾 Save status changes", type="primary"):
        old = dict(zip(view["alert_id"], view["status"]))
        changes = [(s, int(a)) for a, s in zip(edited["alert_id"], edited["status"]) if old.get(a) != s]
        with db.conn() as c:
            c.executemany("UPDATE alerts SET status=? WHERE alert_id=?", changes)
        st.success(f"Updated {len(changes)} alert(s).")
        if changes:
            st.rerun()
    st.download_button("⬇️ Export alerts (CSV)", f.to_csv(index=False).encode("utf-8"), "clearpath_alerts.csv", "text/csv")


def _settings():
    cfg = db.get_config()
    st.caption("Risk score = sum of the points of every rule a transaction triggers, capped at 100. Low 0-29, Medium 30-59, High 60-100.")
    with st.form("settings"):
        new = {}
        cols = st.columns(3)
        for i, (k, label, step) in enumerate(SETTINGS):
            new[k] = cols[i % 3].number_input(label, min_value=0, value=int(cfg[k]), step=step)
        st.markdown("**Risk points per rule**")
        pc = st.columns(4)
        for i, (k, label) in enumerate(POINTS):
            new[k] = pc[i % 4].number_input(label, min_value=0, max_value=100, value=int(cfg[k]))
        save = st.form_submit_button("Save and re-run detection", type="primary")
    if save:
        cfg.update(new)
        db.save_config(cfg)
        n = aml_engine.run_detection()
        st.success(f"Settings saved. Detection re-run: {n} alert(s) now active.")
    if st.button("Restore default thresholds"):
        base = dict(db.DEFAULT_CONFIG)
        base["difficulty"], base["block_size"] = cfg["difficulty"], cfg["block_size"]
        db.save_config(base)
        aml_engine.run_detection()
        st.rerun()
