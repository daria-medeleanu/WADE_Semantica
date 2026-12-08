"""
SCENA 4 (optionala) - AI-ul primeste context din graf.

Ce arata publicului:
  1. AI-ul NU primeste tot graful, ci doar subgraful din jurul intrebarii (vecinii deciziei, la 1-2 pasi).
  2. Subgraful se transforma in text, cu sursa langa fiecare fapt, si se pune in prompt.
  3. Intrebare cu raspuns in graf  -> AI-ul raspunde si citeaza sursele.
  4. Intrebare FARA raspuns in graf -> AI-ul trebuie sa spuna ca nu stie.

Rulare:  python scena4_context_ai.py
  - Daca ai variabila ANTHROPIC_API_KEY setata si pachetul `anthropic` instalat, scena intreaba modelul direct.
  - Altfel, scrie prompturile in iesiri/ ca sa le lipesti tu in Claude (claude.ai). Demo-ul merge si asa.
"""
import os

from comun import GRAF_FINAL, IESIRI, incarca_graf, manager_provenienta, pas, pauza, surse_pentru, titlu

titlu("SCENA 4 - AI-ul primeste context din graf")
g = incarca_graf(GRAF_FINAL)
pm = manager_provenienta()
muchii = g.to_dict()["edges"]


def eticheta(n):
    return n["id"] if n["type"] in ("Decision", "decision") else (n.get("content") or n["id"])


def descriere(n):
    """Un fapt despre nod, cu atributele utile si sursa lui."""
    m = n.get("metadata", {})
    if n["type"] in ("Decision", "decision"):
        text = f"Decizia {n['id']} ({str(m.get('timestamp'))[:10]}, decis de {m.get('decision_maker')}): " \
               f"{m.get('outcome')}. Motivare: {m.get('reasoning')}"
    else:
        extra = {k: m[k] for k in ("functie", "nota", "rezolvare", "rezolvat_de", "sarcina_pct", "temp_exterior_C")
                 if k in m}
        text = f"{n['type']}: {eticheta(n)}" + (f" {extra}" if extra else "")
    surse = surse_pentru(pm, n["id"])
    return f"- {text}" + (f"  [sursa: {'; '.join(surse)}]" if surse else "")


def subgraf_text(start, pasi=2):
    """Pornim de la un nod si colectam vecinii pe `pasi` pasi, in ambele directii (traversare de graf)."""
    vazut, frontiera, relatii = {start}, [start], []
    for _ in range(pasi):
        urm = []
        for nid in frontiera:
            for e in muchii:
                if nid not in (e["source"], e["target"]) or e["type"] in ("belongs_to", "made_by"):
                    continue
                rel = f"- {eticheta(g.find_node(e['source']))} --{e['type']}--> {eticheta(g.find_node(e['target']))}"
                if rel not in relatii:
                    relatii.append(rel)
                alt = e["target"] if e["source"] == nid else e["source"]
                if alt not in vazut:
                    vazut.add(alt)
                    urm.append(alt)
        frontiera = urm
    fapte = [descriere(g.find_node(n)) for n in sorted(vazut)]
    return fapte, relatii, vazut


INSTRUCTIUNI = ("Esti asistentul centrului de control al parcului solar. Raspunde DOAR pe baza contextului de mai jos, "
                "extras din graful de cunostinte al firmei. Citeaza sursa pentru fiecare afirmatie. "
                "Daca informatia nu este in context, spune clar ca nu o ai si nu ghici.")

pas("1. Extragem din graf subgraful din jurul deciziei DEC-2026-12-T14 (2 pasi)")
fapte, relatii, noduri = subgraf_text("DEC-2026-12-T14", pasi=2)
context = "FAPTE:\n" + "\n".join(fapte) + "\n\nLEGATURI:\n" + "\n".join(relatii)
print(f"   Graful are {len(g.to_dict()['nodes'])} noduri; in context intra doar {len(noduri)}.")
print("\n" + "\n".join("   " + l for l in context.splitlines()))
pauza()

intrebari = {
    "prompt_de_ce_T14.txt": "De ce s-a oprit transformatorul T-14 si cine a aprobat?",
    "prompt_cost_pompa.txt": "Cat a costat pompa de racire inlocuita la T-14?",
}

cheie = os.environ.get("ANTHROPIC_API_KEY")
client = None
if cheie:
    try:
        import anthropic
        client = anthropic.Anthropic()
    except ImportError:
        print("\n   (Pachetul anthropic lipseste: pip install anthropic. Continui fara apel la model.)")

for nr, (fisier, intrebare) in enumerate(intrebari.items(), start=2):
    pas(f"{nr}. Intrebare: {intrebare}")
    prompt = f"{INSTRUCTIUNI}\n\nCONTEXT DIN GRAF:\n{context}\n\nINTREBARE: {intrebare}"
    (IESIRI / fisier).write_text(prompt, encoding="utf-8")
    if client:
        r = client.messages.create(model=os.environ.get("DEMO_MODEL", "claude-sonnet-5-5"), max_tokens=500,
                                   messages=[{"role": "user", "content": prompt}])
        print("\n   RASPUNSUL MODELULUI:\n")
        print("   " + r.content[0].text.replace("\n", "\n   "))
    else:
        print(f"   Prompt salvat in iesiri/{fisier}. Deschide-l, copiaza tot textul si lipeste-l in Claude.")
    pauza()

print("\nDe retinut: graful garanteaza CE context a primit modelul si DE UNDE vine fiecare fapt.")
print("Nu garanteaza ca modelul il foloseste corect. De aceea raspunsul se verifica fata de surse.")
