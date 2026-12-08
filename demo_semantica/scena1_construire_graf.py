"""
SCENA 1 - Din date imprastiate, un graf cu sens.

Ce arata publicului:
  1. Datele vin din 4 surse diferite, fiecare cu alt fel de a scrie numele (T-14, T14, Transformator T-14).
  2. Semantica propune ce nume sunt acelasi lucru (deduplicare); omul confirma.
  3. Doua sisteme dau valori diferite pentru aceeasi citire: Semantica semnaleaza conflictul, nu suprascrie.
  4. Fiecare fapt primeste provenienta: din ce fisier si de pe ce rand vine.
  5. Graful se salveaza in iesiri/graf_pas1.json, care se poate deschide in Knowledge Explorer.

Rulare:  python scena1_construire_graf.py
"""
import csv
from collections import defaultdict

from comun import (DATE, GRAF_PAS1, OM, PROVENIENTA_DB, citeste_json, manager_provenienta, salveaza_graf,
                   pas, pauza, titlu)

from semantica.conflicts import ConflictDetector
from semantica.context import ContextGraph, Decision
from semantica.deduplication import DuplicateDetector
from semantica.semantic_extract import NERExtractor
from datetime import datetime

titlu("SCENA 1 - Construim graful din date imprastiate")

# Pornim curat: stergem registrul de provenienta dintr-o rulare anterioara.
if PROVENIENTA_DB.exists():
    PROVENIENTA_DB.unlink()
pm = manager_provenienta()
g = ContextGraph()

# ------------------------------------------------------------------ 1. Registrul de echipamente
pas("1. Citim registrul de echipamente (export SAP)")
registru = list(csv.DictReader(open(DATE / "registru_echipamente.csv", encoding="utf-8")))
parcuri = set()
for nr, r in enumerate(registru, start=2):  # randul 1 e antetul
    g.add_node(r["id"], r["tip"], content=r["denumire"], parc=r["parc"], producator=r["producator"],
               lot=r["lot"], ultima_revizie=r["ultima_revizie"],
               valid_from=f"{r['an_instalare']}-01-01T00:00:00",
               sursa=f"registru_echipamente.csv, rand {nr}")
    pm.track_entity(r["id"], source="date/registru_echipamente.csv", metadata={"rand": nr, "sistem": "SAP"})
    if r["parc"] not in parcuri:
        parcuri.add(r["parc"])
        g.add_node(r["parc"], "ParcSolar", content=r["parc"])
    if r["tip"] == "Transformator":
        g.add_edge(r["parc"], r["id"], "CONTINE")
    if r["montat_pe"]:
        g.add_edge(r["montat_pe"], r["id"], "ARE_SENZOR")
    print(f"   {r['id']:5} {r['denumire']}")
ids_oficiale = [r["id"] for r in registru]

# ------------------------------------------------------------------ 2. Citim celelalte surse
pas("2. Citim citirile din SCADA si din historian (doua sisteme diferite)")
scada = list(csv.DictReader(open(DATE / "scada_export.csv", encoding="utf-8")))
historian = list(csv.DictReader(open(DATE / "historian_export.csv", encoding="utf-8")))
print(f"   SCADA:     {len(scada)} citiri, echipamente scrise ca {sorted({r['echipament'] for r in scada})}")
print(f"   Historian: {len(historian)} citiri, echipamente scrise ca {sorted({r['echipament'] for r in historian})}")

pas("3. Extragem entitati din raportul de mentenanta (text liber)")
raport = (DATE / "raport_mentenanta_martie.txt").read_text(encoding="utf-8")
generic = NERExtractor(method="pattern").extract(raport)
print("   a) Extractor GENERIC (nu stie nimic despre energie):")
for e in generic:
    print(f"      {e.label:10} {' '.join(e.text.split())!r}")
tipare_domeniu = {
    "ECHIPAMENT": r"\b(?:Transformator(?:ul)? T-?\d{1,3}|T-?\d{1,3}|P-\d+)\b",
    "PROCEDURA": r"\bPR-[A-Z]+-\d+\b",
    "DATA": r"\b\d{1,2} (?:ianuarie|februarie|martie|aprilie|mai|iunie|iulie|august|septembrie|octombrie|noiembrie|decembrie) \d{4}\b",
}
domeniu = NERExtractor(method="regex", patterns=tipare_domeniu).extract(raport)
print("   b) Extractor cu TIPARE DE DOMENIU (date de om):")
for e in domeniu:
    print(f"      {e.label:10} {e.text}")
nume_din_raport = [e.text for e in domeniu if e.label == "ECHIPAMENT" and not e.text.startswith("P-")]
# Extractorul generic greseste: ia "Parc Solar Arad / Pe" drept persoana. Pastram doar nume pe un singur rand.
persoane_raport = [e.text for e in generic if e.label == "PERSON" and "\n" not in e.text]
pauza()

# ------------------------------------------------------------------ 3. Deduplicare
pas("4. Deduplicare: ce nume inseamna acelasi echipament?")
toate_numele = sorted(set(ids_oficiale[:3]) | {r["echipament"] for r in scada}
                      | {r["echipament"] for r in historian} | set(nume_din_raport))
candidati = DuplicateDetector(similarity_threshold=0.6).detect_duplicates(
    [{"id": n, "name": n, "type": "Transformator"} for n in toate_numele])
aliasuri = citeste_json(OM / "aliasuri_confirmate.json")
canonic = lambda n: aliasuri.get(n, n)
print(f"   Semantica a propus {len(candidati)} perechi de posibile duplicate. Omul a decis:")
confirmate = [c for c in candidati if canonic(c.entity1["name"]) == canonic(c.entity2["name"])]
respinse = sorted([c for c in candidati if c not in confirmate], key=lambda c: -c.similarity_score)
for c in sorted(confirmate, key=lambda c: -c.similarity_score):
    print(f"   {c.similarity_score:.2f}  {c.entity1['name']!r:22} = {c.entity2['name']!r:22} CONFIRMAT")
for c in respinse[:3]:
    print(f"   {c.similarity_score:.2f}  {c.entity1['name']!r:22} = {c.entity2['name']!r:22} RESPINS (echipamente diferite)")
print(f"   ... si inca {len(respinse) - 3} perechi respinse.")
print("   Atentie: propunerea cu scorul cel mai mare poate fi gresita. De aceea decide omul.")
necunoscute = [n for n in toate_numele if canonic(n) not in ids_oficiale]
if necunoscute:
    raise SystemExit(f"\n   STOP: nume fara corespondent in registru: {necunoscute}. "
                     "Adauga-le in decizii_om/aliasuri_confirmate.json si ruleaza din nou.")
print("   Toate numele au fost legate de un ID oficial din registru.")
pauza()

# ------------------------------------------------------------------ 4. Conflicte
pas("5. Detectam conflictele dintre SCADA si historian")
citiri = defaultdict(list)  # (moment, senzor) -> lista de valori, fiecare cu sursa ei
for nr, r in enumerate(scada, start=2):
    citiri[(r["moment"], r["senzor"])].append(dict(r, sistem="SCADA", fisier="date/scada_export.csv", rand=nr))
for nr, r in enumerate(historian, start=2):
    citiri[(r["moment"], r["senzor"])].append(dict(r, sistem="historian", fisier="date/historian_export.csv", rand=nr))

entitati = []
for (moment, senzor), lst in citiri.items():
    for r in lst:
        entitati.append({"id": f"citire_{senzor}_{moment[:16]}", "type": "Citire",
                         "temp_ulei_C": float(r["temp_ulei_C"]), "source": r["fisier"]})
conflicte = ConflictDetector().detect_value_conflicts(entitati, "temp_ulei_C")
politica = citeste_json(OM / "surse_prioritare.json")["temp_ulei_C"]
for c in conflicte:
    print(f"   CONFLICT la {c.entity_id}: valori {c.conflicting_values}")
    print(f"      surse: {[s['document'] for s in c.sources]}")
    print(f"      Semantica recomanda: {c.recommended_action}")
    print(f"      Regula omului: prioritar {politica['sursa_prioritara']} ({politica['stabilit_de']})")
ids_conflict = {c.entity_id: c for c in conflicte}
pauza()

# ------------------------------------------------------------------ 5. Construim graful
pas("6. Construim graful si inregistram provenienta fiecarui fapt")
for (moment, senzor), lst in sorted(citiri.items()):
    cid = f"citire_{senzor}_{moment[:16]}"
    prioritar = next((r for r in lst if r["sistem"] == politica["sursa_prioritara"]), lst[0])
    proprietati = dict(valoare=float(prioritar["temp_ulei_C"]), unitate="C", moment=moment,
                       valid_from=moment, sursa=f"{prioritar['fisier']}, rand {prioritar['rand']}")
    if prioritar.get("sarcina_pct"):
        proprietati.update(sarcina_pct=float(prioritar["sarcina_pct"]),
                           temp_exterior_C=float(prioritar["temp_exterior_C"]))
    g.add_node(cid, "Citire", content=f"{senzor}: {prioritar['temp_ulei_C']} C la {moment}", **proprietati)
    g.add_edge(senzor, cid, "A_MASURAT")
    for r in lst:  # provenienta: TOATE sursele raman inregistrate, nu doar cea castigatoare
        pm.track_entity(cid, source=r["fisier"], metadata={"rand": r["rand"], "sistem": r["sistem"],
                                                           "valoare": r["temp_ulei_C"]})
    if cid in ids_conflict:
        c = ids_conflict[cid]
        conf_id = f"CONFLICT_{cid}"
        g.add_node(conf_id, "Conflict", content=f"Valori diferite: {c.conflicting_values}",
                   valori=str(c.conflicting_values), surse=str([s['document'] for s in c.sources]),
                   rezolvare=f"pastrat {politica['sursa_prioritara']}: {politica['motiv']}",
                   rezolvat_de=politica["stabilit_de"], valid_from=moment)
        g.add_edge(cid, conf_id, "ARE_CONFLICT")

# Raportul de mentenanta devine un nod Document, legat de echipamentele gasite in el
g.add_node("DOC-2026-031", "Document", content="Raport de mentenanta nr. 2026-031 (12 martie 2026)",
           nota="Pompa de racire P-2: zgomot usor crescut la pornire, de urmarit",
           valid_from="2026-03-12T00:00:00", sursa="date/raport_mentenanta_martie.txt")
pm.track_entity("DOC-2026-031", source="date/raport_mentenanta_martie.txt")
for nume in set(nume_din_raport):
    g.add_edge(canonic(nume), "DOC-2026-031", "DESCRIS_IN")
g.add_node("P-2", "Componenta", content="Pompa de racire P-2", sursa="date/raport_mentenanta_martie.txt")
g.add_edge("T-14", "P-2", "ARE_COMPONENTA")
for p in persoane_raport:
    pid = "pers_" + p.lower().replace(" ", "_")
    g.add_node(pid, "Persoana", content=p, functie="tehnician mentenanta")
    g.add_edge("DOC-2026-031", pid, "SEMNAT_DE")

# Regula R-12, formalizata de expert din procedura
r12 = citeste_json(OM / "regula_R12.json")
g.add_node("R-12", "Regula", content=f"R-12: {r12['denumire']}", prag=r12["prag_temp_ulei_C"],
           zile=r12["zile_consecutive"], valid_from=r12["in_vigoare_din"], sursa=r12["sursa"])
pm.track_entity("R-12", source=r12["sursa"], metadata={"formalizata_in": "decizii_om/regula_R12.json"})

# Decizia istorica (precedentul de acum 8 luni)
for d in citeste_json(DATE / "decizii_anterioare.json"):
    g.add_decision(Decision(decision_id=d["id"], category=d["categorie"], scenario=d["scenariu"],
                            reasoning=d["motivare"], outcome=d["rezultat"], confidence=d["incredere"],
                            timestamp=datetime.fromisoformat(d["moment"]), decision_maker=d["decis_de"],
                            valid_from=d["moment"]))
    g.add_edge(d["id"], d["echipament"], "VIZEAZA")
    pm.track_entity(d["id"], source="date/decizii_anterioare.json")

salveaza_graf(g, GRAF_PAS1)
s = g.stats()
print(f"   Graf salvat: {GRAF_PAS1.relative_to(GRAF_PAS1.parent.parent)}")
print(f"   Noduri: {s.get('node_count', s.get('nodes'))}, legaturi: {s.get('edge_count', s.get('edges'))}")
print(f"   Registru de provenienta: {pm.get_statistics().get('total_entries', '?')} intrari")

pas("7. Exemplu de provenienta: de unde vine citirea de la 1 decembrie?")
for src in pm.get_all_sources("citire_S-3_2026-12-01T09:40"):
    print(f"   - {src['source']}  {src['metadata']}")
print("\nGata. Poti deschide graful in Knowledge Explorer (vezi GHID.md, pasul 5).")
