"""Reports page: on-screen AML report with CSV, text and PDF downloads."""
import streamlit as st

import database as db
import report_generator as rg
import ui


def render():
    ui.header("Reports", "System-wide AML report built from the live database.")
    rep = rg.build_report()
    st.subheader(rep["title"])
    st.caption(f"Generated {rep['generated']}. Synthetic data. Alerts are risk indicators, not proof of money laundering.")
    s = rep["summary"]
    cols = st.columns(4)
    for col, k in zip(cols, ["Total transactions", "Suspicious transactions", "High-risk transactions", "Total alerts"]):
        ui.card(col, k, s[k])
    ui.integrity_banner({"ok": s["Blockchain integrity"] == "VERIFIED", "message": s["Blockchain integrity"]})
    st.write("")
    c1, c2 = st.columns(2)
    c1.markdown("**High-risk accounts**")
    c1.dataframe(rep["high_risk_accounts"], hide_index=True, use_container_width=True)
    c2.markdown("**Alert breakdown by status**")
    c2.dataframe(rep["alert_status"], hide_index=True, use_container_width=True)
    c2.markdown("**Detection rule breakdown**")
    c2.dataframe(rep["rule_breakdown"], hide_index=True, use_container_width=True)
    st.markdown("**Top suspicious transactions**")
    st.dataframe(rep["suspicious"], hide_index=True, use_container_width=True)
    st.markdown("**Investigation findings**")
    if rep["findings"].empty:
        st.caption("No investigation notes saved yet. Add some in the Investigation Center.")
    else:
        st.dataframe(rep["findings"], hide_index=True, use_container_width=True)

    d1, d2, d3, d4 = st.columns(4)
    d1.download_button("⬇️ Transactions (CSV)", db.query_df("SELECT * FROM transactions").to_csv(index=False).encode("utf-8"),
                       "clearpath_transactions.csv", "text/csv")
    d2.download_button("⬇️ Alerts (CSV)", db.query_df("SELECT * FROM alerts").to_csv(index=False).encode("utf-8"),
                       "clearpath_alerts.csv", "text/csv")
    d3.download_button("⬇️ Report (text)", rg.report_to_text(rep).encode("utf-8"), "clearpath_report.txt")
    try:
        d4.download_button("⬇️ Report (PDF)", rg.report_to_pdf(rep), "clearpath_report.pdf", "application/pdf")
    except ImportError:
        d4.caption("Install reportlab to enable PDF export.")
