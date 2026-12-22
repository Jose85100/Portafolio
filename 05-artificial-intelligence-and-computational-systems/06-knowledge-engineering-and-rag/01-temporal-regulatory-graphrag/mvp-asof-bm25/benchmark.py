"""Benchmark temporal de BM25, extensión del gate bitemporal S2.

Reproducir (sólo biblioteca estándar): python benchmark.py --test
Resultados: python benchmark.py

Hipótesis: filtrar candidatos ANTES de ajustar los estadísticos del
recuperador evita que versiones futuras compitan por el presupuesto top-k.
D(v,t) = {d : vf <= v < vt and kf <= t < kt}. BM25 suma sobre términos
únicos de consulta: log(1+(N-df+.5)/(df+.5)) * f*(k1+1) /
(f+k1*(1-b+b*dl/avgdl)), k1=1.2, b=.75, N/df/avgdl de D(v,t).
Global usa el corpus completo; post filtra top-k global; asof ajusta
estadísticos y selecciona desde D(v,t). Empate entre claves o versiones
solapadas implican abstención, no imputación de evidencia.

Fixtures sintéticas: 30 claves, 100 documentos, 130 consultas con oracle
diseñado: correcciones retroactivas, futuras, vencimientos y overlaps.
Los enteros son relojes ficticios, no fechas oficiales ni normas reales.
Resultados ejecutados (correctas / erróneas / abstenciones / fugas futuras):
global@1: 30/100/0/30; post@1: 30/0/100/0;
post@3: 80/0/50/0; post@10: 90/0/40/0; asof@1: 90/0/40/0.
40 abstenciones son esperadas. Seis pruebas unitarias, incluida invariancia
al insertar documento futuro, límites semiabiertos y conflictos.

La prueba está deliberadamente diseñada para evidenciar competencia de
versiones; no estima calidad general de RAG, semántica, inferencia jurídica
ni autorización de producción. No es GraphRAG completo y no modifica
el gate preexistente. Falta evaluar corpus normativo autorizado con
metadatos de vigencia y adquisición auditados, consultas humanas y baseline
neuronal. El ordenado global es un control negativo, no un método recomendado.

Referencias metodológicas:
Robertson, Zaragoza (2009), BM25 and Beyond, doi:10.1561/1500000019.
Jensen, Snodgrass (1996), Semantics of Time-Varying Information,
https://www2.cs.arizona.edu/~rts/pubs/ISJune96.pdf.
"""
from collections import Counter
from dataclasses import dataclass
from math import log
import json
import re
import unittest

@dataclass(frozen=True)
class Doc:
    key: str
    version: str
    text: str
    vf: int
    vt: int
    kf: int
    kt: int

    def eligible(self, valid, known):
        return self.vf <= valid < self.vt and self.kf <= known < self.kt

def tokens(text):
    return re.findall(r"\w+", text.casefold())

def ranked(docs, query):
    """BM25 statistics are fitted only on the supplied collection."""
    if not docs:
        return []
    tf = [Counter(tokens(d.text)) for d in docs]
    n = len(tf)
    avg = max(1, sum(map(lambda x: sum(x.values()), tf)) / n)
    q = set(tokens(query))
    df = {w: sum(w in c for c in tf) for w in q}
    def score(c):
        return sum(log(1 + (n - df[w] + .5) / (df[w] + .5))
                   * (c[w] * 2.2) / (c[w] + 1.2 * (.25 + .75 * sum(c.values()) / avg))
                   for w in q if w in c)
    pairs = [(score(c), d) for c, d in zip(tf, docs)]
    return sorted((x for x in pairs if x[0] > 0),
                  key=lambda x: (-x[0], x[1].version))

def retrieve(docs, query, valid, known, policy, k=1):
    if k < 1 or len({d.version for d in docs}) != len(docs):
        raise ValueError("positive k and globally unique version IDs required")
    if any(d.vf >= d.vt or d.kf >= d.kt for d in docs):
        raise ValueError("invalid half-open interval")
    eligible = [d for d in docs if d.eligible(valid, known)]
    if policy == "global":
        candidates = ranked(docs, query)[:k]
    elif policy == "post":
        candidates = [(s,d) for s,d in ranked(docs, query)[:k]
                      if d.eligible(valid, known)]
    elif policy == "asof":
        candidates = ranked(eligible, query)[:k]
    else:
        raise ValueError("unknown policy")
    if not candidates:
        return "not_found", None
    score, chosen = candidates[0]
    # equal top scores across keys are unresolved, not arbitrarily cited
    if policy != "global":
        corpus = eligible if policy == "asof" else docs
        ties = [d for s,d in ranked(corpus, query)
                if abs(s-score)<1e-12 and d.eligible(valid, known)]
        if len({d.key for d in ties}) > 1:
            return "ambiguous", None
        if sum(d.key == chosen.key for d in eligible) != 1:
            return "ambiguous", None
    return "ok", chosen

def fixtures():
    docs, queries = [], []
    for i in range(30):
        key = f"rule{i:02d}"
        phrase = f"control{i:02d} threshold{i:02d}"
        docs += [Doc(key,key+"-original", phrase+" historical",1,99,1,5),
                 Doc(key,key+"-correction", phrase+" "+phrase+" revised",1,99,5,99),
                 Doc(key,key+"-future",phrase+" "+phrase+" "+phrase,100,120,3,99)]
        queries += [(phrase,2,2,key+"-original"), (phrase,2,6,key+"-correction"),
                    (phrase,99,6,None), (phrase,110,3,key+"-future")]
        if i % 3 == 0:
            docs += [Doc(key,key+"-overlap",phrase,1,99,8,99)]
            queries += [(phrase,2,8,None)]
    return docs, queries

def evaluate():
    docs, queries = fixtures()
    result = {}
    for policy in ("global", "post", "asof"):
        for k in (1,3,10):
            correct = wrong = abstain = correct_abstain = future = 0
            cited = 0
            for phrase,v,t,expected in queries:
                status,d = retrieve(docs,phrase,v,t,policy,k)
                if d is None:
                    abstain += 1
                    correct_abstain += expected is None
                    continue
                cited += 1
                correct += d.version == expected
                wrong += d.version != expected
                future += int(d.kf > t)
            result[f"{policy}@{k}"] = dict(queries=len(queries), correct=correct,
                wrong=wrong, abstain=abstain, correct_abstain=correct_abstain,
                future=future, coverage=cited/len(queries),
                precision=correct/cited if cited else None)
    return result

class RetrievalTests(unittest.TestCase):
    def test_causal_index_invariance(self):
        docs, _ = fixtures()
        old = retrieve(docs,"control01 threshold01",2,2,"asof")
        docs.append(Doc("other","not-yet","control01 threshold01 "*100,1,99,6,99))
        self.assertEqual(old,retrieve(docs,"control01 threshold01",2,2,"asof"))
    def test_interval_and_overlap(self):
        docs,_ = fixtures()
        self.assertEqual(retrieve(docs,"control00 threshold00",2,5,"asof")[1].version,"rule00-correction")
        self.assertEqual(retrieve(docs,"control00 threshold00",2,8,"asof"),("ambiguous",None))
        self.assertEqual(retrieve(docs,"control00 threshold00",99,6,"asof"),("not_found",None))
    def test_ambiguity_distinct_keys(self):
        ds=[Doc("a","a","same",1,99,1,99),Doc("b","b","same",1,99,1,99)]
        self.assertEqual(retrieve(ds,"same",2,2,"asof"),("ambiguous",None))
    def test_duplicate_and_invalid_bounds(self):
        ds=[Doc("a","a","same",1,99,1,99)]*2
        with self.assertRaises(ValueError):
            retrieve(ds,"same",2,2,"asof")
        with self.assertRaises(ValueError):
            retrieve([Doc("a","a","same",99,1,1,99)],"same",2,2,"asof")
    def test_asof_fixture_oracle(self):
        for k in (1,3,10):
            r=evaluate()[f"asof@{k}"]
            self.assertEqual((r["correct"],r["wrong"],r["correct_abstain"],r["future"]),(90,0,40,0))
    def test_postfilter_budget(self):
        r=evaluate()
        self.assertLess(r["post@1"]["correct"], r["asof@1"]["correct"])

if __name__ == "__main__":
    import sys
    if "--test" in sys.argv:
        unittest.main(argv=[sys.argv[0]])
    else:
        print(json.dumps(evaluate(),indent=2))
