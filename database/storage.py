"""SQLite kalıcı depolama. Düğüm kayıtları tek transaction içinde yazılır;
başarısız bir adım mevcut simülasyon verilerini bozmaz."""
from __future__ import annotations

import html
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from core.knowledge_graph import build_causal_graph
from core.schemas import HORIZON_LABELS_TR, IMPACT_LABELS_TR, SourceChunk
from core.state import SimulationNode, now_iso

SCHEMA = Path(__file__).with_name("schema.sql")


class Storage:
    def __init__(self, path: str | Path):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._mem = sqlite3.connect(":memory:", check_same_thread=False) if self.path == ":memory:" else None
        with self.tx() as con:
            con.executescript(SCHEMA.read_text(encoding="utf-8"))

    @contextmanager
    def tx(self):
        con = self._mem or sqlite3.connect(self.path, timeout=10)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            if self._mem is None:
                con.close()

    # ------------------------------------------------------------ seed
    def seed(self, events: list[dict], chunks: list[SourceChunk]) -> None:
        with self.tx() as con:
            for e in events:
                con.execute("INSERT OR REPLACE INTO historical_events VALUES (?,?,?,?,?,?)",
                            (e["id"], e["name_tr"], e["name_en"], e["year"], e["category"],
                             json.dumps(e, ensure_ascii=False)))
            for c in chunks:
                con.execute("INSERT OR REPLACE INTO historical_sources VALUES (?,?,?,?,?,?,?,?)",
                            (c.source_id, c.event_id, c.title, c.start_year, c.end_year, c.text, c.url, c.source_type))

    def counts(self) -> dict:
        with self.tx() as con:
            q = lambda t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]  # noqa: E731
            return {"events": q("historical_events"), "sources": q("historical_sources"),
                    "simulations": q("simulations"), "nodes": q("simulation_nodes")}

    # ------------------------------------------------------------ simulations
    def create_simulation(self, sim_id: str, event_id: str, title: str, mode: str, model: str,
                          root: SimulationNode) -> None:
        with self.tx() as con:
            ts = now_iso()
            con.execute("INSERT INTO simulations VALUES (?,?,?,?,?,?,?,?)",
                        (sim_id, event_id, title, mode, model, "active", ts, ts))
            self._insert_node(con, root)

    def save_step(self, node: SimulationNode, decision_source: str) -> None:
        with self.tx() as con:
            self._insert_node(con, node)
            con.execute("INSERT INTO user_decisions (simulation_id,node_id,parent_node_id,decision_text,decision_year,source,created_at) "
                        "VALUES (?,?,?,?,?,?,?)",
                        (node.simulation_id, node.node_id, node.parent_id, node.intervention or "",
                         node.intervention_year, decision_source, now_iso()))
            con.execute("UPDATE simulations SET updated_at=? WHERE simulation_id=?", (now_iso(), node.simulation_id))

    def _insert_node(self, con, node: SimulationNode) -> None:
        con.execute("INSERT INTO simulation_nodes VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (node.node_id, node.simulation_id, node.parent_id, node.depth, node.historical_event_id,
                     node.intervention, node.intervention_year, node.validation_status, node.mode,
                     node.model_dump_json(), node.created_at))
        for e in node.timeline:
            con.execute("INSERT INTO timeline_events (node_id,event_key,year,title,kind,horizon,certainty,source_ids) "
                        "VALUES (?,?,?,?,?,?,?,?)",
                        (node.node_id, e.id, e.year, e.title, e.kind, e.horizon, e.certainty, json.dumps(e.source_ids)))
        G = build_causal_graph(node)
        for u, v, d in G.edges(data=True):
            con.execute("INSERT INTO causal_relations (node_id,cause_key,effect_key,relation,origin,explanation) "
                        "VALUES (?,?,?,?,?,?)", (node.node_id, u, v, d["relation"], d["origin"], d.get("explanation", "")))

    def list_simulations(self) -> list[dict]:
        with self.tx() as con:
            rows = con.execute("""
                SELECT s.*, e.name_tr AS event_name,
                       (SELECT COUNT(*) FROM simulation_nodes n WHERE n.simulation_id=s.simulation_id AND n.parent_id IS NOT NULL) AS n_interventions,
                       (SELECT MAX(depth) FROM simulation_nodes n WHERE n.simulation_id=s.simulation_id) AS max_depth
                FROM simulations s JOIN historical_events e ON e.event_id=s.event_id
                ORDER BY s.updated_at DESC""").fetchall()
        return [dict(r) for r in rows]

    def get_simulation(self, sim_id: str) -> dict | None:
        with self.tx() as con:
            r = con.execute("SELECT * FROM simulations WHERE simulation_id=?", (sim_id,)).fetchone()
        return dict(r) if r else None

    def load_nodes(self, sim_id: str) -> list[SimulationNode]:
        with self.tx() as con:
            rows = con.execute("SELECT node_json FROM simulation_nodes WHERE simulation_id=? ORDER BY depth, created_at",
                               (sim_id,)).fetchall()
        return [SimulationNode.model_validate_json(r[0]) for r in rows]

    # ------------------------------------------------------------ logs
    def log_executions(self, run_id: str, sim_id: str | None, node_id: str | None, records: list[dict], mode: str) -> None:
        with self.tx() as con:
            for r in records:
                con.execute("INSERT INTO agent_executions (run_id,simulation_id,node_id,agent,round,status,duration_s,cached,"
                            "attempts,input_tokens,output_tokens,error,mode,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (run_id, sim_id, node_id, r["agent"], r.get("round"), r["status"], r.get("duration_s"),
                             int(bool(r.get("cached"))), r.get("attempts"), r.get("input_tokens"), r.get("output_tokens"),
                             r.get("error"), mode, now_iso()))

    def log_validation(self, run_id: str, node_id: str | None, rnd: int, validator: str, passed: bool,
                       n_err: int, n_warn: int, issues: list[dict]) -> None:
        with self.tx() as con:
            con.execute("INSERT INTO validation_results (run_id,node_id,round,validator,passed,n_errors,n_warnings,issues_json,created_at) "
                        "VALUES (?,?,?,?,?,?,?,?,?)",
                        (run_id, node_id, rnd, validator, int(passed), n_err, n_warn,
                         json.dumps(issues, ensure_ascii=False), now_iso()))

    def log_api_usage(self, rec: dict) -> None:
        with self.tx() as con:
            con.execute("INSERT INTO api_usage (agent,model,status,input_tokens,output_tokens,attempt,day,created_at) "
                        "VALUES (?,?,?,?,?,?,?,?)",
                        (rec.get("agent"), rec.get("model"), rec.get("status"), rec.get("input_tokens"),
                         rec.get("output_tokens"), rec.get("attempt"),
                         datetime.now(timezone.utc).date().isoformat(), now_iso()))

    def api_calls_today(self) -> int:
        with self.tx() as con:
            return con.execute("SELECT COUNT(*) FROM api_usage WHERE day=?",
                               (datetime.now(timezone.utc).date().isoformat(),)).fetchone()[0]

    def api_usage_summary(self) -> dict:
        with self.tx() as con:
            r = con.execute("SELECT COUNT(*), COALESCE(SUM(input_tokens),0), COALESCE(SUM(output_tokens),0) FROM api_usage").fetchone()
            today = self.api_calls_today()
        return {"total_requests": r[0], "input_tokens": r[1], "output_tokens": r[2], "today_requests": today}

    def executions(self, run_id: str | None = None, real_only: bool = False) -> list[dict]:
        q = "SELECT * FROM agent_executions"
        cond, args = [], []
        if run_id:
            cond.append("run_id=?"); args.append(run_id)
        if real_only:
            cond.append("mode='live'")
        if cond:
            q += " WHERE " + " AND ".join(cond)
        with self.tx() as con:
            return [dict(r) for r in con.execute(q + " ORDER BY row_id", args).fetchall()]

    def save_evaluation(self, experiment: str, scenario_id: str, mode: str, model: str, metrics: dict) -> None:
        with self.tx() as con:
            con.execute("INSERT OR REPLACE INTO evaluation_results (experiment,scenario_id,mode,model,metrics_json,created_at) "
                        "VALUES (?,?,?,?,?,?)", (experiment, scenario_id, mode, model,
                                                 json.dumps(metrics, ensure_ascii=False), now_iso()))

    def evaluation_done(self, experiment: str, scenario_id: str, mode: str, model: str) -> bool:
        with self.tx() as con:
            return con.execute("SELECT 1 FROM evaluation_results WHERE experiment=? AND scenario_id=? AND mode=? AND model=?",
                               (experiment, scenario_id, mode, model)).fetchone() is not None


# ------------------------------------------------------------ export
def export_json(storage: Storage, sim_id: str) -> str:
    sim = storage.get_simulation(sim_id)
    nodes = storage.load_nodes(sim_id)
    payload = {
        "simulation": sim,
        "disclaimer": "Alternatif tarih içerikleri VARSAYIMSALDIR. 'historical' türündeki olaylar kaynaklı gerçek kayıtlardır.",
        "nodes": [n.model_dump() for n in nodes],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def export_html(storage: Storage, sim_id: str) -> str:
    esc = html.escape
    sim = storage.get_simulation(sim_id) or {}
    nodes = storage.load_nodes(sim_id)
    parts = [f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><title>TimeShift – {esc(str(sim.get('title','')))}</title>
<style>body{{font-family:system-ui,sans-serif;background:#0B1020;color:#F1E9D2;max-width:900px;margin:auto;padding:24px;line-height:1.5}}
h1,h2{{font-family:Georgia,serif;color:#D4AF37}}.hist{{border-left:3px solid #D4AF37;padding-left:10px}}
.hyp{{border-left:3px solid #8B5CF6;padding-left:10px}}.iv{{border-left:3px solid #2DD4BF;padding-left:10px}}
.tag{{font-size:12px;padding:2px 6px;border-radius:6px;background:#151C30}}.warn{{color:#fbbf24}}</style></head><body>
<h1>TimeShift Raporu</h1><p><b>{esc(str(sim.get('title','')))}</b> · Mod: {esc(str(sim.get('mode','')))} · Model: {esc(str(sim.get('model','')))}</p>
<p class="warn">Bu rapordaki alternatif tarih içerikleri varsayımsaldır; gerçek tarihsel olasılık tahmini değildir.
{'<b>DEMO/TEST modunda üretilmiş şablon içerik – gerçek yapay zekâ çıkarımı değildir.</b>' if sim.get('mode') != 'live' else ''}</p>"""]
    for n in nodes:
        title = "Kök: gerçek tarih" if n.is_root else f"Müdahale {n.depth}: {n.intervention} ({n.intervention_year})"
        parts.append(f"<h2>{esc(title)}</h2><p class='tag'>Doğrulama: {esc(n.validation_status)}</p>")
        if n.alternative_state:
            parts.append(f"<p>{esc(n.alternative_state)}</p>")
        parts.append("<ul>")
        for e in n.timeline:
            cls = {"historical": "hist", "hypothetical": "hyp", "intervention": "iv"}[e.kind]
            lab = {"historical": "GERÇEK", "hypothetical": "VARSAYIMSAL", "intervention": "MÜDAHALE"}[e.kind]
            src = f" [{', '.join(map(esc, e.source_ids))}]" if e.source_ids else ""
            parts.append(f"<li class='{cls}'><b>{e.year}</b> <span class='tag'>{lab}</span> {esc(e.title)}{src}"
                         f"<br><small>{esc(e.description)}</small></li>")
        parts.append("</ul>")
        for imp in n.consequences:
            parts.append(f"<p><b>{esc(IMPACT_LABELS_TR.get(imp.get('category',''), ''))}:</b> {esc(imp.get('change',''))}</p>")
    parts.append("</body></html>")
    return "\n".join(parts)


__all__ = ["Storage", "export_json", "export_html", "HORIZON_LABELS_TR"]
