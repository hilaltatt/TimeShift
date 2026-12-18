"""TF-IDF tabanlı RAG bilgi erişimi.

Yalnızca GERÇEK tarihsel bilgi parçalarını (data/sources ve data/processed içindeki
kaynaklı kayıtlar) indeksler. Sentetik counterfactual verisi bu indekse girmez.

Türkçe sorgu – İngilizce bilgi tabanı farkı için ücretsiz bir yöntem kullanılır:
1) Olay kimliği tespiti: events.json içindeki Türkçe anahtar kelimeler sorgudaki
   kelimelerle eşleştirilir; eşleşen olayın İngilizce anahtar kelimeleri sorguya eklenir.
2) Küçük bir TR→EN sözlüğü (TR_EN_GLOSSARY) ile genel kelimeler çevrilir.
Bu yöntem DOCUMENTATION: docs/ARCHITECTURE.md → "Çok dilli erişim".
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import PROCESSED_DIR, SOURCES_DIR
from core.schemas import SourceChunk

TR_EN_GLOSSARY = {
    "savaş": "war", "savas": "war", "devrim": "revolution", "fetih": "conquest", "kuşatma": "siege",
    "kral": "king", "imparator": "emperor", "padişah": "sultan", "sultan": "sultan", "ordu": "army",
    "donanma": "navy fleet", "gemi": "ship", "keşif": "exploration voyage", "sefer": "voyage expedition",
    "patent": "patent", "icat": "invention", "buluş": "invention", "uçuş": "flight", "uçak": "aircraft",
    "uydu": "satellite", "roket": "rocket", "uzay": "space", "ay": "moon", "iniş": "landing",
    "duvar": "wall", "birleşme": "reunification", "anlaşma": "treaty agreement", "antlaşma": "treaty",
    "ekonomi": "economy", "ticaret": "trade", "fabrika": "factory", "buhar": "steam", "kömür": "coal",
    "matbaa": "printing press", "kitap": "book", "baskı": "printing", "kilise": "church",
    "suikast": "assassination", "ittifak": "alliance", "ültimatom": "ultimatum", "seferberlik": "mobilisation",
    "meclis": "assembly", "anayasa": "constitution", "haklar": "rights", "bildirge": "declaration",
    "telefon": "telephone", "iletişim": "communication", "bilim": "science", "eğitim": "education",
    "hastalık": "disease", "nüfus": "population", "demiryolu": "railway", "işçi": "labour worker",
    "hisar": "fortress", "kale": "fortress castle", "boğaz": "bosphorus strait", "haliç": "golden horn",
    "top": "cannon bombard", "toplar": "cannon bombard", "usta": "founder master", "döküm": "cast founder",
    "dava": "lawsuit sued", "borç": "loan debt repayment", "darbe": "coup", "yasa": "act law",
    "yasası": "act law", "çocuk": "child", "kraliçe": "queen", "sözleşme": "agreement contract",
    "konuşma": "speech", "hedef": "goal", "başvuru": "application caveat", "başvurusu": "application caveat",
    "saniye": "seconds", "basın": "press", "kapı": "gate checkpoint", "kapıları": "gates checkpoints",
    "sınır": "border", "kuruldu": "established founded", "ilk": "first", "basıldı": "printed",
    "incil": "bible", "incili": "bible", "uydusu": "satellite", "hakları": "rights",
}

_TOKEN = re.compile(r"[\wçğıöşüâîû']+", re.UNICODE)


def normalize(text: str) -> str:
    text = text.replace("İ", "i").replace("I", "ı").lower()
    text = unicodedata.normalize("NFC", text)
    return text


def tokenize(text: str) -> list[str]:
    return _TOKEN.findall(normalize(text))


@dataclass
class EventMeta:
    id: str
    name_tr: str
    name_en: str
    year: int
    keywords_tr: list[str]
    keywords_en: list[str]


def load_events(path: Path | None = None) -> list[dict]:
    path = path or (SOURCES_DIR / "events.json")
    return json.loads(path.read_text(encoding="utf-8"))


def load_chunks(extra_dir: Path | None = None) -> list[SourceChunk]:
    """Seed KB + (varsa) data/processed/kb_chunks_*.jsonl dosyalarındaki veri seti parçaları."""
    seed = json.loads((SOURCES_DIR / "historical_kb.json").read_text(encoding="utf-8"))
    default_type = seed.get("_meta", {}).get("source_type", "curated_summary")
    chunks = [SourceChunk(**{**c, "source_type": c.get("source_type", default_type)}) for c in seed["chunks"]]
    extra_dir = extra_dir or PROCESSED_DIR
    for f in sorted(Path(extra_dir).glob("kb_chunks_*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                chunks.append(SourceChunk(**json.loads(line)))
    ids = [c.source_id for c in chunks]
    if len(ids) != len(set(ids)):
        dup = {i for i in ids if ids.count(i) > 1}
        raise ValueError(f"Tekrar eden source_id: {sorted(dup)[:5]}")
    return chunks


class Retriever:
    def __init__(self, chunks: list[SourceChunk] | None = None, events: list[dict] | None = None,
                 min_score: float = 0.05):
        self.chunks = chunks if chunks is not None else load_chunks()
        self.events = events if events is not None else load_events()
        self.min_score = min_score
        self.by_id = {c.source_id: c for c in self.chunks}
        self._event_kw = {
            e["id"]: (set(normalize(k) for k in e["keywords_tr"] + e["keywords_en"]), e) for e in self.events
        }
        docs = [self._doc_text(c) for c in self.chunks]
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1,
                                          token_pattern=r"(?u)\b\w\w+\b")
        self.matrix = self.vectorizer.fit_transform(docs) if docs else None

    @staticmethod
    def _doc_text(c: SourceChunk) -> str:
        return f"{c.title} {c.title} {c.text}"

    # -------------------------------------------------------------- query expansion
    def detect_events(self, query: str) -> list[str]:
        q = normalize(query)
        toks = tokenize(query)

        def match(k: str) -> bool:
            if not k:
                return False
            if " " in k:
                return k in q
            if len(k) < 4:  # "ay" gibi kısa kelimeler yalnızca tam eşleşir
                return k in toks
            return any(t.startswith(k) for t in toks)  # Türkçe ekler: "istanbul'un"

        hits = []
        for eid, (kws, _e) in self._event_kw.items():
            score = sum(1 for k in kws if match(k))
            if score:
                hits.append((score, eid))
        return [eid for _s, eid in sorted(hits, reverse=True)]

    def expand_query(self, query: str, event_id: str | None = None) -> str:
        parts = [query]
        for tok in tokenize(query):
            if tok in TR_EN_GLOSSARY:
                parts.append(TR_EN_GLOSSARY[tok])
        ids = [event_id] if event_id else self.detect_events(query)[:1]
        for eid in ids:
            if eid in self._event_kw:
                e = self._event_kw[eid][1]
                parts.append(e["name_en"])
                parts.extend(e["keywords_en"])
        return " ".join(parts)

    # -------------------------------------------------------------- search
    def search(self, query: str, k: int = 5, event_id: str | None = None,
               year_range: tuple[int, int] | None = None) -> list[SourceChunk]:
        """Top-K arama. Metadata filtresi: event_id ve tarih aralığı (kesişim).

        Dönen skor cosine benzerliğidir; tarihsel doğruluk yüzdesi DEĞİLDİR.
        Uygun kayıt yoksa boş liste döner (sahte kaynak üretilmez).
        """
        if not self.chunks or self.matrix is None or not query.strip():
            return []
        mask = np.ones(len(self.chunks), dtype=bool)
        if event_id:
            mask &= np.array([c.event_id == event_id for c in self.chunks])
        if year_range:
            lo, hi = year_range
            mask &= np.array([not (c.end_year < lo or c.start_year > hi) for c in self.chunks])
        if not mask.any():
            return []
        qv = self.vectorizer.transform([self.expand_query(query, event_id)])
        sims = cosine_similarity(qv, self.matrix).ravel()
        sims[~mask] = -1.0
        order = np.argsort(-sims)
        out: list[SourceChunk] = []
        for i in order[:k]:
            if sims[i] < self.min_score:
                break
            out.append(self.chunks[i].model_copy(update={"score": round(float(sims[i]), 4)}))
        return out

    def event_chunks(self, event_id: str) -> list[SourceChunk]:
        return sorted((c for c in self.chunks if c.event_id == event_id), key=lambda c: (c.start_year, c.source_id))

    def is_valid_source(self, source_id: str) -> bool:
        return source_id in self.by_id
