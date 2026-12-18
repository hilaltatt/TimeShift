"""Sayfa 3 – Zaman Yolculuğu Merkezi (ana simülasyon ekranı)."""
from __future__ import annotations

import streamlit as st

from config import MAX_INTERVENTIONS_PER_BRANCH
from core.search_algorithms import bfs_order, path_to_root
from core.simulation_engine import StepRejected
from ui.components.common import (
    AGENTS, CATEGORIES, ESC, agent_card, badge, disclaimer, empty_state, goto, html_block, section, timeline_list,
)
from ui.components.session import MODE_LABELS, current_tree, get_engine
from ui.visualizations.charts import timeline_figure, tree_figure


def _node_label(tree, nid: str) -> str:
    n = tree.get(nid)
    if n.is_root:
        return "◆ Kök · Gerçek tarih"
    return f"{'—' * n.depth} {n.depth}. müdahale · {n.intervention_year} · {(n.intervention or '')[:50]}"


def _agent_status_from_log(log: list[dict]) -> dict:
    st_map = {}
    for rec in log or []:
        cur = st_map.get(rec["agent"], {"runs": 0})
        cur.update({"status": "done" if rec["status"] == "ok" else "error", "runs": cur["runs"] + 1,
                    "duration": rec.get("duration_s"), "cached": rec.get("cached")})
        st_map[rec["agent"]] = cur
    return st_map


def render() -> None:
    eng, err = get_engine()
    if eng is None:
        st.error(f"Motor başlatılamadı: {err}")
        st.info("Live Mode için .env dosyasını kontrol edin veya ⚙️ menüsünden Demo moduna geçin.")
        return
    event_id = st.session_state.get("event_id")
    tree = current_tree(eng)
    if tree is not None:
        event_id = tree.get(tree.root_id).historical_event_id
        st.session_state.event_id = event_id
    if not event_id:
        st.markdown("## Zaman Yolculuğu Merkezi")
        empty_state("Henüz bir tarihsel olay seçilmedi. Tarih Arşivi'nden bir kırılma noktası seçin "
                    "veya Arşivim sayfasından önceki bir simülasyona devam edin.")
        c1, c2, _ = st.columns([1, 1, 3])
        with c1:
            if st.button("Tarih Arşivi'ne git", type="primary", width="stretch"):
                goto("arsiv")
        with c2:
            if st.button("Arşivim", width="stretch"):
                goto("arsivim")
        return

    ev = eng.events[event_id]
    real_full = eng.real_timeline(event_id)
    node = None
    if tree is not None:
        nid = st.session_state.get("node_id") or tree.root_id
        if nid not in tree.nodes:
            nid = tree.root_id
        st.session_state.node_id = nid
        node = tree.get(nid)
    sim = eng.storage.get_simulation(tree.simulation_id) if tree else None
    sim_mode = sim["mode"] if sim else eng.mode

    head = st.columns([4, 2], vertical_alignment="bottom")
    with head[0]:
        st.markdown(f"## {ESC(ev['name_tr'])}")
        html_block(badge(ev["date"], "real") + badge(CATEGORIES[ev["category"]], "muted")
                   + badge(MODE_LABELS[sim_mode], "iv")
                   + (badge(f"Derinlik {node.depth}/{MAX_INTERVENTIONS_PER_BRANCH}", "hyp") if node else ""))
    with head[1]:
        if tree is not None and st.button("Bu olay için yeni simülasyon", width="stretch"):
            st.session_state.sim_id = None
            st.session_state.node_id = None
            st.session_state.last_result = None
            st.rerun()
    disclaimer(sim_mode)

    last = st.session_state.get("last_result")
    left, center, right = st.columns([1.05, 1.7, 1.0], gap="medium")

    # ------------------------------------------------------------ SOL: gerçek tarih
    with left:
        section("Tarihsel olay")
        hist = (node.agent_outputs or {}).get("historian") if node and not node.is_root else None
        html_block(f'<div class="ts-card gold"><h4>Arka plan</h4><p>{ESC(hist["background"] if hist else ev["short_desc_tr"])}</p>'
                   f'<div class="meta">{"Tarih uzmanı ajanı çıktısı" if hist else "Olay meta verisi"}</div></div>')
        section("Tarihsel aktörler")
        actors = (hist or {}).get("key_actors") or ev["actors"]
        html_block(" ".join(badge(a, "real") for a in actors))
        if hist and hist.get("uncertainties"):
            with st.expander("Belirsizlikler"):
                for u in hist["uncertainties"]:
                    st.markdown(f"- {ESC(u)}")
        section("Gerçek olaylar")
        html_block(timeline_list(real_full, show_sources=True, max_desc=160))
        section("Kaynaklar")
        with st.expander(f"{len(real_full)} kaynak parçası"):
            for c in eng.retriever.event_chunks(event_id):
                st.markdown(f"**`{c.source_id}`** · {ESC(c.title)} ({c.start_year})  \n[{c.url}]({c.url}) · _{c.source_type}_")
            st.caption("Bu parçalar açık erişimli ansiklopedi maddelerinden proje için yazılmış özetlerdir.")

    # ------------------------------------------------------------ ORTA: zaman çizelgeleri ve ağaç
    with center:
        section("Gerçek ve alternatif zaman çizelgesi")
        alt = node.timeline if node and not node.is_root else []
        iv_years = [e.year for e in alt if e.kind == "intervention"]
        st.plotly_chart(timeline_figure(real_full, alt, iv_years), width="stretch",
                        config={"displaylogo": False})
        if node and not node.is_root:
            html_block(f'<div class="ts-card teal"><h4>Kırılma noktası · {node.intervention_year}</h4>'
                       f'<p>{ESC(node.intervention or "")}</p><div class="meta">Varsayımsal dünya: '
                       f'{ESC(node.alternative_state)}</div></div>')
            with st.expander("Alternatif zaman çizelgesi (ayrıntılı)", expanded=False):
                html_block(timeline_list([e for e in node.timeline if e.kind != "historical"], max_desc=400))
        section("Dallanan karar ağacı")
        if tree is None:
            empty_state("İlk müdahaleniz karar ağacının kökünü (gerçek tarih) ve ilk dalı oluşturacak.")
        else:
            ev_sel = st.plotly_chart(tree_figure(tree, node.node_id), width="stretch", on_select="rerun",
                                     selection_mode="points", key="tree_chart", config={"displaylogo": False})
            try:
                pts = ev_sel["selection"]["points"]
            except (TypeError, KeyError):
                pts = []
            if pts and pts[0].get("customdata") and pts[0]["customdata"] in tree.nodes and pts[0]["customdata"] != node.node_id:
                st.session_state.node_id = pts[0]["customdata"]
                st.session_state.last_result = None
                st.rerun()
            order = bfs_order(tree)  # BFS: seviye sırasına göre düğüm listesi
            idx = order.index(node.node_id)
            pick = st.selectbox("Zaman düğümü seç (BFS sırası)", order, index=idx,
                                format_func=lambda n: _node_label(tree, n))
            if pick != node.node_id:
                st.session_state.node_id = pick
                st.session_state.last_result = None
                st.rerun()
            chain = path_to_root(tree, node.node_id)
            st.caption("Dal geçmişi: " + " → ".join("Gerçek tarih" if tree.get(n).is_root else str(tree.get(n).intervention_year) for n in chain))

    # ------------------------------------------------------------ SAĞ: ajanlar
    with right:
        section("Yapay zekâ ajanları")
        statuses = _agent_status_from_log(last.exec_log) if last else {}
        placeholders = {}
        for key, name, role in AGENTS:
            s = statuses.get(key)
            detail = ""
            if s:
                detail = f"{s['runs']} çalıştırma"
                if s.get("duration") is not None:
                    detail += f" · {s['duration']:.2f} sn"
                if s.get("cached"):
                    detail += " · önbellek"
            placeholders[key] = st.empty()
            placeholders[key].markdown(agent_card(key, name, role, s["status"] if s else "idle", detail),
                                       unsafe_allow_html=True)
        section("Tutarlılık denetimi")
        report = None
        if last and last.rule_report is not None:
            report = last.rule_report.model_dump()
            critic = last.critic
            rounds = last.rounds
        elif node and node.validation_report:
            report = node.validation_report["rule"]
            critic = node.validation_report["critic"]
            rounds = node.validation_report.get("rounds", [])
        if report:
            errs = [i for i in report["issues"] if i["severity"] == "error"]
            warns = [i for i in report["issues"] if i["severity"] == "warning"]
            html_block(badge("Kurallar: geçti" if not errs else f"Kurallar: {len(errs)} hata", "ok" if not errs else "err")
                       + badge(f"{len(warns)} uyarı", "warn" if warns else "muted")
                       + badge("Denetçi: geçti" if critic["passed"] else "Denetçi: sorun var", "ok" if critic["passed"] else "warn")
                       + badge(f"{max(0, len(rounds) - 1)} düzeltme turu", "muted"))
            with st.expander("Bulgular"):
                for i in errs + warns:
                    st.markdown(f"- **{i['rule']}** ({i['severity']}): {ESC(i['message'])}")
                for i in critic.get("issues", []):
                    st.markdown(f"- **Denetçi · {i['issue_type']}** ({i['severity']}): {ESC(i['description'])} → _{ESC(i['suggestion'])}_")
                if not (errs or warns or critic.get("issues")):
                    st.markdown("Bulgu yok.")
                st.caption("Denetimden geçmek senaryonun tarihsel olarak doğru olduğu anlamına gelmez.")
        else:
            st.caption("Henüz denetim çalıştırılmadı.")
        section("API kullanımı")
        q = getattr(eng.llm, "quota", None)
        usage = eng.storage.api_usage_summary()
        html_block(f'<div class="ts-card"><div class="meta">Mod</div><b>{ESC(MODE_LABELS[eng.mode])}</b>'
                   f'<div class="meta" style="margin-top:6px">Model</div><code>{ESC(eng.llm.model_name)}</code>'
                   f'<div class="meta" style="margin-top:6px">Bugün yerel istek sayacı</div><b>{usage["today_requests"]}</b>'
                   + (f' / {q.rpd_limit} (ayarlanabilir sınır)' if q else "")
                   + (f'<div class="meta" style="margin-top:6px">Son adımda istek</div><b>{last.api_calls_in_step}</b> / 10' if last else "")
                   + '<div class="meta" style="margin-top:6px">Gerçek kalan kota API tarafından bildirilmez; bu sayılar yerel sayaçtır.</div></div>')

    # ------------------------------------------------------------ ALT: müdahale paneli
    st.write("")
    section("Müdahale paneli")
    if last and not last.success:
        st.error(last.error or "Adım başarısız.")
        for r in last.rounds:
            st.caption(f"Tur {r['round']}: {r['rule_errors']} kural hatası, {r['critic_errors']} denetçi hatası")
    elif last and last.error:
        st.warning(last.error)
    if sim and sim_mode != eng.mode:
        st.warning(f"Bu simülasyon **{MODE_LABELS[sim_mode]}** modunda oluşturuldu. Devam etmek için ⚙️ menüsünden aynı moda geçin.")
        return
    if node and node.depth >= MAX_INTERVENTIONS_PER_BRANCH:
        st.info("Bu dal 5 müdahale sınırına ulaştı. Karar ağacından önceki bir düğümü seçerek yeni bir dal oluşturabilirsiniz.")
        return

    if tree is None:
        lo, hi = ev["year"] - 10, ev["year"] + 10
        suggestions = ev["preset_interventions"]
    else:
        lo, hi = eng.allowed_year_range(tree, node.node_id)
        suggestions = [s.model_dump() if hasattr(s, "model_dump") else s for s in node.suggested_interventions]

    cols = st.columns(3)
    for i, (c, sg) in enumerate(zip(cols, suggestions[:3])):
        with c:
            html_block(f'<div class="ts-card purple"><div class="meta">{sg["year"]}</div><h4>{ESC(sg["title"])}</h4>'
                       f'<p>{ESC(sg["description"])}</p></div>')
            if st.button("Bu kararı seç", key=f"pick_{i}_{node.node_id if node else 'new'}", width="stretch"):
                nonce = st.session_state.get("iv_nonce", 0)
                st.session_state[f"iv_text_{nonce}"] = f"{sg['title']}: {sg['description']}"
                st.session_state[f"iv_year_{nonce}"] = int(min(max(sg["year"], lo), hi))
                st.session_state.iv_source = "preset" if tree is None else "suggested"
                st.rerun()

    nonce = st.session_state.get("iv_nonce", 0)
    yk, tk = f"iv_year_{nonce}", f"iv_text_{nonce}"
    st.session_state.setdefault(yk, int(min(max(ev["year"], lo), hi)))
    if not lo <= st.session_state[yk] <= hi:
        st.session_state[yk] = lo
    with st.form("intervention_form", border=False):
        c1, c2 = st.columns([4, 1])
        with c1:
            text = st.text_area("Kendi kararın", key=tk, max_chars=600, height=90,
                                placeholder="ör. II. Mehmed kuşatmayı bir yıl erteler…")
        with c2:
            year = st.number_input("Müdahale yılı", min_value=lo, max_value=hi, step=1, key=yk)
            st.caption(f"İzin verilen: {lo}–{hi}")
        submitted = st.form_submit_button("⏳  Zaman Çizelgesini Değiştir", type="primary", width="stretch")

    if submitted:
        source = st.session_state.pop("iv_source", "free")
        try:
            if tree is None:
                sim_id, root = eng.start_simulation(event_id)
                st.session_state.sim_id = sim_id
                parent_id = root.node_id
            else:
                sim_id, parent_id = tree.simulation_id, node.node_id
            name_of = {k: (n, r) for k, n, r in AGENTS}

            def progress(agent: str, status: str, info: dict) -> None:
                if agent in placeholders:
                    n, r = name_of[agent]
                    detail = f"tur {info.get('round', 0)}"
                    if info.get("duration_s") is not None:
                        detail += f" · {info['duration_s']:.2f} sn"
                    placeholders[agent].markdown(agent_card(agent, n, r, status, detail), unsafe_allow_html=True)

            with st.spinner("Ajanlar çalışıyor…"):
                res = eng.run_step(sim_id, parent_id, text, int(year), decision_source=source, progress=progress)
            st.session_state.last_result = res
            if res.success:
                st.session_state.node_id = res.node.node_id
                st.session_state.iv_nonce = nonce + 1  # formu sıfırla
            st.rerun()
        except StepRejected as exc:
            st.error(str(exc))
