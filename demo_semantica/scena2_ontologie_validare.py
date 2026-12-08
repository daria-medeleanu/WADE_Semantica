"""
SCENA 2 - Ontologie, reguli SHACL si poarta de validare.

Ce arata publicului:
  1. Semantica PROPUNE automat o ontologie din graf (tipuri de noduri si de legaturi).
  2. Semantica genereaza automat reguli SHACL STRUCTURALE din ontologie.
  3. Regulile de BUSINESS ("nicio decizie fara aprobator") le scrie omul (ontologie/reguli_business.ttl).
  4. Regula R-12 se verifica determinist pe date: T-14 o indeplineste, T-22 nu.
  5. Propunerea de decizie trece prin validarea SHACL:
       - fara aprobator  -> RESPINSA, nu intra in graf;
       - cu aprobator    -> ACCEPTATA, intra in graf (iesiri/graf_final.json).

Rulare:  python scena2_ontologie_validare.py
Momentul de demo: ruleaza o data (respinsa), scrie "Mihai Pop" la "aprobat_de" in
decizii_om/decizie_T14.json, salveaza si ruleaza din nou (acceptata).
"""
import json
from collections import defaultdict
from datetime import datetime

from comun import (GRAF_FINAL, GRAF_PAS1, IESIRI, OM, ONTOLOGIE, citeste_json, incarca_graf,
                   manager_provenienta, pas, pauza, salveaza_graf, titlu)

from semantica.context import Decision
from semantica.ontology import OntologyGenerator, OWLGenerator, SHACLGenerator, run_shacl_validation

titlu("SCENA 2 - Ontologie, reguli si poarta de validare")
g = incarca_graf(GRAF_PAS1)
date_graf = g.to_dict()

# ------------------------------------------------------------------ 1. Ontologie propusa automat
pas("1. Semantica propune o ontologie pornind de la graf")
TIP = {"Decision": "Decizie", "decision": "Decizie"}
entitati = [{"id": n["id"], "type": TIP.get(n["type"], n["type"]), "name": n["id"],
             **{k: v for k, v in n.get("properties", {}).items()
                if k in ("valoare", "prag", "lot", "functie")}}
            for n in date_graf["nodes"] if n["type"] not in ("category", "decision_maker")]
relatii = [{"source": e["source"], "target": e["target"], "type": e["type"]}
           for e in date_graf["edges"]]
ontologie_propusa = OntologyGenerator(base_uri="https://exemplu.ro/solar#").generate_ontology(
    {"entities": entitati, "relationships": relatii}, name="OntologieSolarPropusa", min_occurrences=1)
print("   Clase (tipuri de noduri) propuse:")
print("     " + ", ".join(c["name"] for c in ontologie_propusa["classes"]))
print("   Legaturi propuse (domeniu -> tinta):")
for p in ontologie_propusa["properties"]:
    if p.get("type") == "object":
        print(f"     {p['name']:15} {p.get('domain')} -> {p.get('range')}")
with open(IESIRI / "ontologie_propusa.json", "w", encoding="utf-8") as f:
    json.dump(ontologie_propusa, f, ensure_ascii=False, indent=2, default=str)
OWLGenerator().export_owl(ontologie_propusa, str(IESIRI / "ontologie_propusa.ttl"), format="turtle")
print("   Salvat: iesiri/ontologie_propusa.ttl (OWL) si iesiri/ontologie_propusa.json")
print("   Omul o verifica si o corecteaza. Versiunea aprobata: ontologie/ontologie.ttl")
pauza()

# ------------------------------------------------------------------ 2. SHACL generat automat
pas("2. Semantica genereaza reguli SHACL structurale din ontologia propusa")
gen = SHACLGenerator(base_uri="https://exemplu.ro/shapes#")
shacl_generat = gen.serialize(gen.generate(ontologie_propusa))
if "xsd:xsd:" in shacl_generat:  # defect observat in versiunea 0.7.0: tip de date scris dublu
    print("   Observatie: generatorul a scris tipuri de date gresite (xsd:xsd:...). Le corectam.")
    shacl_generat = shacl_generat.replace("xsd:xsd:", "xsd:")
(IESIRI / "reguli_shacl_generate.ttl").write_text(shacl_generat, encoding="utf-8")
print(f"   {shacl_generat.count('a sh:NodeShape')} forme generate -> iesiri/reguli_shacl_generate.ttl")
print("   Ele verifica STRUCTURA (ce tip are o valoare, ce tip are capatul unei legaturi).")
print("   Nu stiu reguli de business precum 'orice decizie trebuie aprobata'. Pe acelea le scrie omul:")
print("   ontologie/reguli_business.ttl")
pauza()

# ------------------------------------------------------------------ 3. Verificam regula R-12
pas("3. Verificam regula R-12 pe datele din graf (determinist, fara AI)")
r12 = citeste_json(OM / "regula_R12.json")
max_pe_zi = defaultdict(dict)          # transformator -> zi -> (valoare maxima, nod citire)
for e in date_graf["edges"]:
    if e["type"] != "A_MASURAT":
        continue
    senzor, citire = e["source"], g.find_node(e["target"])
    trafo = next(x["source"] for x in date_graf["edges"] if x["type"] == "ARE_SENZOR" and x["target"] == senzor)
    m = citire["metadata"]
    externa = m.get("sarcina_pct", 0) > r12["cauze_externe"]["sarcina_peste_pct"] or \
        m.get("temp_exterior_C", 0) > r12["cauze_externe"]["temp_exterior_peste_C"]
    zi = m["moment"][:10]
    if m["valoare"] > max_pe_zi[trafo].get(zi, (-999, None, False))[0]:
        max_pe_zi[trafo][zi] = (m["valoare"], citire["id"], externa)

declansate = {}
for trafo, zile in sorted(max_pe_zi.items()):
    sir = []
    for zi in sorted(zile):
        val, cid, externa = zile[zi]
        sir = sir + [(zi, cid)] if (val > r12["prag_temp_ulei_C"] and not externa) else []
        if len(sir) >= r12["zile_consecutive"]:
            declansate[trafo] = sir[-r12["zile_consecutive"]:]
    stare = f"DECLANSATA (zilele {', '.join(z for z, _ in declansate[trafo])})" if trafo in declansate else "nu se aplica"
    print(f"   {trafo}: maxime zilnice {[zile[z][0] for z in sorted(zile)]} -> R-12 {stare}")
pauza()

# ------------------------------------------------------------------ 4. Validam propunerea de decizie
pas("4. Propunerea de decizie trece prin poarta SHACL")
dec = citeste_json(OM / "decizie_T14.json")
citiri_baza = [cid for _, cid in declansate.get(dec["echipament"], [])]
print(f"   Propunere: {dec['rezultat']}")
print(f"   Citiri la baza: {citiri_baza}")
print(f"   Regula: {dec['regula']}   Aprobat de: {dec['aprobat_de']}")

S = "https://exemplu.ro/solar#"
def uri(x):
    return "<" + S + x.replace(" ", "_").replace(":", "-") + ">"

tripleti = [f"{uri(dec['id'])} a <{S}Decizie> ; <{S}vizeaza> {uri(dec['echipament'])} ."]
legaturi = []  # legaturile deciziei catre dovezi
for cid in citiri_baza:
    m = g.find_node(cid)["metadata"]
    tripleti.append(f"{uri(cid)} a <{S}Citire> ; <{S}valoareC> \"{float(m['valoare'])}\"^^<http://www.w3.org/2001/XMLSchema#decimal> ; "
                    f"<{S}moment> \"{m['moment']}\"^^<http://www.w3.org/2001/XMLSchema#dateTime> .")
    legaturi.append(f"{uri(dec['id'])} <{S}bazatPe> {uri(cid)} .")
if g.has_node(dec["regula"]):
    tripleti.append(f"{uri(dec['regula'])} a <{S}Regula> .")
    legaturi.append(f"{uri(dec['id'])} <{S}justificatDe> {uri(dec['regula'])} .")
if dec.get("aprobat_de"):
    tripleti.append(f"{uri('pers_' + dec['aprobat_de'])} a <{S}Persoana> ; <{S}functie> \"{dec['functie_aprobator']}\" .")
    legaturi.append(f"{uri(dec['id'])} <{S}aprobatDe> {uri('pers_' + dec['aprobat_de'])} .")
date_ttl = "\n".join(tripleti + legaturi)
(IESIRI / "decizie_de_validat.ttl").write_text(date_ttl, encoding="utf-8")

raport = run_shacl_validation(date_ttl, (ONTOLOGIE / "reguli_business.ttl").read_text(encoding="utf-8"))
if not raport.conforms:
    print("\n   REZULTAT VALIDARE: RESPINSA")
    for v in raport.violations:
        print(f"   - {v.message}")
    print("\n   Decizia NU intra in graf. Graful ramane cel din scena 1.")
    print("   Pentru demo: completeaza \"aprobat_de\": \"Mihai Pop\" in decizii_om/decizie_T14.json")
    print("   si ruleaza din nou scena 2.")
    raise SystemExit(1)

print("\n   REZULTAT VALIDARE: CONFORMA. Decizia intra in graf.")

# ------------------------------------------------------------------ 5. Inregistram decizia in graf
pas("5. Inregistram decizia ca nod in graf, legata de cauzele ei")
g.add_decision(Decision(decision_id=dec["id"], category=dec["categorie"], scenario=dec["scenariu"],
                        reasoning=f"Regula {dec['regula']}: temperatura uleiului peste {r12['prag_temp_ulei_C']} C "
                                  f"{r12['zile_consecutive']} zile la rand, fara cauza externa",
                        outcome=dec["rezultat"], confidence=0.95,
                        timestamp=datetime.fromisoformat(dec["moment"]), decision_maker=dec["aprobat_de"],
                        valid_from=dec["moment"]))
g.add_edge(dec["id"], dec["echipament"], "VIZEAZA")
for cid in citiri_baza:
    g.add_edge(dec["id"], cid, "BAZAT_PE")
g.add_edge(dec["id"], dec["regula"], "JUSTIFICAT_DE")
pid = "pers_" + dec["aprobat_de"].lower().replace(" ", "_")
g.add_node(pid, "Persoana", content=dec["aprobat_de"], functie=dec["functie_aprobator"])
g.add_edge(dec["id"], pid, "APROBAT_DE")
if dec.get("precedent") and g.has_node(dec["precedent"]):
    g.add_causal_relationship(dec["precedent"], dec["id"], "PRECEDENT_FOR")

pm = manager_provenienta()
pm.track_entity(dec["id"], source="decizii_om/decizie_T14.json",
                metadata={"validat_cu": "ontologie/reguli_business.ttl", "aprobat_de": dec["aprobat_de"],
                          "validat_la": datetime.now().isoformat(timespec="seconds")})
salveaza_graf(g, GRAF_FINAL)
print(f"   Legaturi noi: decizie -BAZAT_PE-> {len(citiri_baza)} citiri, -JUSTIFICAT_DE-> {dec['regula']}, "
      f"-APROBAT_DE-> {dec['aprobat_de']}, -VIZEAZA-> {dec['echipament']}; {dec['precedent']} -PRECEDENT_FOR-> decizie")
print("   Graf salvat: iesiri/graf_final.json")
