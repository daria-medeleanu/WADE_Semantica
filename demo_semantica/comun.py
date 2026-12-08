"""Functii comune pentru cele 4 scene ale demo-ului. Nu se ruleaza direct."""
import json
import logging
import os
import warnings
from pathlib import Path

# Semantica scrie multe mesaje tehnice in consola. Le ascundem, ca publicul sa vada doar povestea.
warnings.filterwarnings("ignore")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
logging.disable(logging.WARNING)

RADACINA = Path(__file__).resolve().parent
DATE = RADACINA / "date"
OM = RADACINA / "decizii_om"
ONTOLOGIE = RADACINA / "ontologie"
IESIRI = RADACINA / "iesiri"
IESIRI.mkdir(exist_ok=True)

GRAF_PAS1 = IESIRI / "graf_pas1.json"      # dupa scena 1
GRAF_FINAL = IESIRI / "graf_final.json"    # dupa scena 2 (cu decizia)
PROVENIENTA_DB = IESIRI / "provenienta.db" # registrul de provenienta (SQLite)


def titlu(text):
    print("\n" + "=" * 70)
    print("  " + text)
    print("=" * 70)


def pas(text):
    print("\n>> " + text)


def citeste_json(cale):
    with open(cale, encoding="utf-8") as f:
        date = json.load(f)
    if isinstance(date, dict):
        date.pop("_explicatie", None)
    return date


def pauza():
    """Opreste scena pana apesi Enter (util in prezentare). Dezactivata cu DEMO_FARA_PAUZE=1."""
    if os.environ.get("DEMO_FARA_PAUZE") != "1":
        input("\n   [Enter pentru a continua] ")


def incarca_graf(cale):
    from semantica.context import ContextGraph
    if not Path(cale).exists():
        raise SystemExit(f"Lipseste {cale.name}. Ruleaza intai scena anterioara.")
    g = ContextGraph()
    g.load_from_file(str(cale))
    return g


def manager_provenienta():
    from semantica.provenance import ProvenanceManager
    return ProvenanceManager(storage_path=str(PROVENIENTA_DB))


def surse_pentru(pm, node_id):
    """Intoarce lista de surse inregistrate pentru un nod, ca text scurt."""
    rez = []
    for s in pm.get_all_sources(node_id) or []:
        meta = s.get("metadata") or {}
        detalii = ", ".join(f"{k}={v}" for k, v in meta.items())
        rez.append(f"{s.get('source')}" + (f" ({detalii})" if detalii else ""))
    return rez


def salveaza_graf(g, cale):
    """Salveaza graful ca JSON (formatul pe care il deschide Knowledge Explorer).

    In Semantica 0.7.0, add_decision() eticheteaza nodul "Decision", iar Explorer-ul cauta
    nodurile "decision". Uniformizam eticheta ca deciziile sa apara si in tab-ul Decisions.
    """
    g.save_to_file(str(cale))
    with open(cale, encoding="utf-8") as f:
        date = json.load(f)
    for n in date.get("nodes", []):
        if n.get("type") == "Decision":
            n["type"] = "decision"
    with open(cale, "w", encoding="utf-8") as f:
        json.dump(date, f, ensure_ascii=False, indent=2)
