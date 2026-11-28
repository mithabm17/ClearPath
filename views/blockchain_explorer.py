"""Blockchain Explorer page: browse blocks, mine, verify, look up transactions, tamper demo."""
import json
import time

import pandas as pd
import streamlit as st

import blockchain
import database as db
import ui


def render():
    ui.header("Blockchain Explorer", "A local, educational blockchain simulation stored in SQLite. It is not a real decentralized network.")
    blockchain.ensure_genesis()
    cfg = db.get_config()
    ui.integrity_banner(blockchain.verify_chain())
    st.write("")

    c1, c2, c3, c4 = st.columns([1, 1, 1, 1.2])
    diff = c1.slider("Mining difficulty (leading zeroes)", 1, 5, int(cfg["difficulty"]))
    size = c2.number_input("Transactions per block", 1, 50, int(cfg["block_size"]))
    if diff != cfg["difficulty"] or size != cfg["block_size"]:
        cfg.update({"difficulty": int(diff), "block_size": int(size)})
        db.save_config(cfg)
    pend = blockchain.pending_count()
    c3.metric("Transactions waiting for a block", pend)
    c4.write("")
    if c4.button("⛏️ Mine pending transactions", disabled=pend == 0):
        st.success(f"Mined {blockchain.mine_pending()} new block(s).")
        st.rerun()
    if c4.button("🔍 Verify Blockchain Integrity", type="primary"):
        res = blockchain.verify_chain()
        (st.success if res["ok"] else st.error)(
            ("✅ Integrity verified. " if res["ok"] else "❌ Integrity compromised. ") + res["message"])

    blocks = db.query_df("SELECT * FROM blocks ORDER BY block_index DESC")
    checks = blockchain.check_blocks().set_index("block_index")
    view = pd.DataFrame({
        "Block": blocks["block_index"], "Timestamp": blocks["timestamp"],
        "Transactions": [len(json.loads(x)) for x in blocks["data"]],
        "Previous hash": blocks["previous_hash"].str[:16] + "…", "Hash": blocks["hash"].str[:16] + "…",
        "Nonce": blocks["nonce"],
        "Mining status": [("⛏️ Mined (d=%d)" % d) if checks.loc[i, "pow_ok"] and checks.loc[i, "hash_ok"] and checks.loc[i, "link_ok"]
                          else "⚠️ Failed check" for i, d in zip(blocks["block_index"], blocks["difficulty"])]})
    st.markdown("**Blocks** (click a row to inspect it)")
    ev = st.dataframe(view, hide_index=True, use_container_width=True, height=300,
                      on_select="rerun", selection_mode="single-row", key="block_table")
    rows = ev.selection.rows if hasattr(ev, "selection") else []
    sel = int(view.iloc[rows[0]]["Block"]) if rows else int(view.iloc[0]["Block"])
    b = blocks[blocks["block_index"] == sel].iloc[0]
    st.markdown(f"#### Block #{sel} details")
    d1, d2 = st.columns(2)
    d1.code(f"Timestamp:     {b['timestamp']}\nNonce:         {b['nonce']}\nDifficulty:    {b['difficulty']}\n"
            f"Previous hash: {b['previous_hash']}\nStored hash:   {b['hash']}", language="text")
    recomputed = blockchain.calc_hash(b["block_index"], b["timestamp"], b["data"], b["previous_hash"], b["nonce"])
    d2.code(f"Recomputed hash: {recomputed}\nMatches stored:  {recomputed == b['hash']}", language="text")
    st.dataframe(pd.DataFrame(json.loads(b["data"])), hide_index=True, use_container_width=True)

    t1, t2, t3 = st.tabs(["🔎 Transaction lookup", "⛏️ Mining demo", "🧪 Tampering demonstration"])
    with t1:
        tid = st.text_input("Transaction ID (e.g. TXN-1A2B3C4D)")
        if tid:
            hit = blockchain.find_transaction(tid)
            if hit:
                st.success(f"Found in block #{hit['block_index']} (hash {hit['hash'][:16]}…)")
                st.json(hit["transaction"])
            else:
                st.warning("This transaction ID is not in the ledger.")
    with t2:
        st.caption("Proof of work: keep changing the nonce until the SHA-256 hash starts with the required zeroes. More zeroes = exponentially more work.")
        dd = st.slider("Demo difficulty", 1, 5, 3, key="demo_diff")
        if st.button("Run mining demo"):
            t0 = time.time()
            nonce, h = blockchain.mine(999, "demo", "[demo block]", "0" * 64, dd)
            st.code(f"Difficulty {dd}\nNonce found: {nonce:,}\nHash: {h}\nTime: {time.time() - t0:.2f} s", language="text")
    with t3:
        st.caption("Modify a block's data WITHOUT re-mining it. Verification catches it and names the failing block. Restore puts the original data back.")
        idx = st.selectbox("Block to tamper with", list(blocks["block_index"].sort_values()), index=min(1, len(blocks) - 1))
        a, r = st.columns(2)
        if a.button("😈 Tamper with this block"):
            blockchain.tamper_block(idx)
            st.rerun()
        if r.button("♻️ Restore original data"):
            blockchain.restore_block(idx)
            st.rerun()
