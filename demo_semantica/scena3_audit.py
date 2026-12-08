"""
SCENA 3 - Auditul: "De ce s-a oprit T-14?"

Ce arata publicului:
  1. Pornind de la decizie, urmam legaturile inapoi: citiri, regula, aprobator, surse.
  2. Pentru fiecare citire vedem provenienta: fisierul, randul, sistemul. Inclusiv conflictul.
  3. Precedentul: decizia similara de acum 8 luni si ce s-a intamplat atunci.
  4. Calatorie in timp: cum arata graful pe 1 septembrie fata de 1 decembrie.
  5. Exportul pentru auditor: JSON + PROV-O (standard W3C).

Rulare:  python scena3_audit.py
"""
import json

from comun import GRAF_FINAL, IESIRI, incarca_graf, manager_provenienta, pas, pauza, surse_pentru, titlu

titlu('SCENA 3 - Auditul: "De ce s-a oprit T-14?"')
g = incarca_graf(GRAF_FINAL)
pm = manager_provenienta()
d = g.to_dict()
muchii = d["edges"]
intrari = lambda nid, tip: [e["source"] for e in muchii if e["target"] == nid and e["type"] == tip]
iesiri_ = lambda nid, tip: [e["target"] for e in muchii if e["source"] == nid and e["type"] == tip]

# ------------------------------------------------------------------ 1. Gasim decizia
pas("1. Cautam in graf deciziile care vizeaza T-14")
decizii = [n for n in intrari("T-14", "VIZEAZA") if g.find_node(n)["type"] in ("Decision", "decision")]
dec_id = max(decizii, key=lambda x: g.find_node(x)["metadata"].get("timestamp", ""))
m = g.find_node(dec_id)["metadata"]
print(f"   Decizie: {dec_id}")
print(f"   Rezultat:  {m['outcome']}")
print(f"   Motivare:  {m['reasoning']}")
print(f"   Moment:    {m['timestamp']}")
audit = {"intrebare": "De ce s-a oprit T-14?", "decizie": dec_id, "rezultat": m["outcome"],
         "motivare": m["reasoning"], "moment": str(m["timestamp"]), "dovezi": []}
pauza()

# ------------------------------------------------------------------ 2. Lantul de dovezi
pas("2. Urmam legaturile inapoi, de la decizie la surse")
print("   CITIRI CARE AU STAT LA BAZA:")
for cid in sorted(iesiri_(dec_id, "BAZAT_PE")):
    c = g.find_node(cid)["metadata"]
    surse = surse_pentru(pm, cid)
    print(f"   - {c['valoare']} C la {c['moment']}  (sarcina {c.get('sarcina_pct')}%, afara {c.get('temp_exterior_C')} C)")
    for s in surse:
        print(f"       sursa: {s}")
    dovada = {"tip": "citire", "id": cid, "valoare_C": c["valoare"], "moment": c["moment"], "surse": surse}
    for conf in iesiri_(cid, "ARE_CONFLICT"):
        cm = g.find_node(conf)["metadata"]
        print(f"       ATENTIE conflict: {cm['valori']} -> {cm['rezolvare']} (decis de {cm['rezolvat_de']})")
        dovada["conflict"] = {"valori": cm["valori"], "rezolvare": cm["rezolvare"], "rezolvat_de": cm["rezolvat_de"]}
    audit["dovezi"].append(dovada)

print("\n   REGULA APLICATA:")
for rid in iesiri_(dec_id, "JUSTIFICAT_DE"):
    r = g.find_node(rid)
    print(f"   - {r['content']}  (prag {r['metadata']['prag']} C, {r['metadata']['zile']} zile)")
    print(f"       sursa: {', '.join(surse_pentru(pm, rid))}")
    audit["dovezi"].append({"tip": "regula", "id": rid, "surse": surse_pentru(pm, rid)})

print("\n   CINE A APROBAT:")
for pid in iesiri_(dec_id, "APROBAT_DE"):
    p = g.find_node(pid)
    print(f"   - {p['content']}, {p['metadata'].get('functie')}")
    audit["dovezi"].append({"tip": "aprobare", "persoana": p["content"], "functie": p["metadata"].get("functie")})
print(f"       inregistrarea deciziei: {', '.join(surse_pentru(pm, dec_id))}")

print("\n   CONTEXT DESPRE ECHIPAMENT:")
for doc in iesiri_("T-14", "DESCRIS_IN"):
    dm = g.find_node(doc)
    print(f"   - {dm['content']}: {dm['metadata'].get('nota')}")
    audit["dovezi"].append({"tip": "document", "id": doc, "nota": dm["metadata"].get("nota")})
pauza()

# ------------------------------------------------------------------ 3. Precedentul
pas("3. Precedente: s-a mai intamplat ceva asemanator?")
for p in g.get_causal_chain(dec_id, direction="upstream"):
    print(f"   - {p.decision_id} ({p.timestamp:%d.%m.%Y}), decis de {p.decision_maker}")
    print(f"     Scenariu: {p.scenario}")
    print(f"     Ce s-a intamplat: {p.outcome}")
    audit["precedente"] = audit.get("precedente", []) + [{"id": p.decision_id, "rezultat": p.outcome}]
pauza()

# ------------------------------------------------------------------ 4. Calatoria in timp
pas("4. Calatorie in timp: ce stia graful la o anumita data?")
for moment in ["2026-09-01T12:00:00", "2026-11-28T12:00:00", "2026-12-01T13:00:00"]:
    st = g.state_at(moment)
    noduri = st["nodes"]
    citiri_t14 = sorted((n["properties"]["moment"], n["properties"]["valoare"]) for n in noduri
                        if n["type"] == "Citire" and n["id"].startswith("citire_S-3"))
    dec = [n["id"] for n in noduri if n["type"] in ("Decision", "decision")]
    ultima = f"{citiri_t14[-1][1]} C ({citiri_t14[-1][0][:10]})" if citiri_t14 else "-"
    print(f"   La {moment[:10]}: {len(noduri):2} noduri, ultima citire S-3 = {ultima}, decizii existente: {dec or 'niciuna'}")
print("   Faptele nu se sterg: fiecare are un 'valid_from', iar graful se poate reconstrui la orice data.")
pauza()

# ------------------------------------------------------------------ 5. Export pentru auditor
pas("5. Exportam dosarul de audit")
(IESIRI / "audit_T14.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
(IESIRI / "audit_T14_provenienta.ttl").write_text(pm.export_prov(format="turtle", base_uri="https://exemplu.ro/prov#"),
                                                encoding="utf-8")
(IESIRI / "audit_T14_decizie.md").write_text(g.export_node_markdown(dec_id), encoding="utf-8")
verificare = pm.verify_chain()
print("   iesiri/audit_T14.json             - lantul de dovezi, citibil de om si de program")
print("   iesiri/audit_T14_provenienta.ttl  - provenienta in standardul W3C PROV-O")
print("   iesiri/audit_T14_decizie.md       - fisa deciziei")
print(f"   Integritatea registrului de provenienta (sume de control): "
      f"{'OK' if verificare.get('valid') else 'PROBLEME'} ({verificare.get('total_entries')} intrari)")
