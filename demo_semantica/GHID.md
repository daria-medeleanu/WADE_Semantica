# Demo Semantica: povestea transformatorului T-14

Ghid complet: ce instalezi, unde pui fișierele, ce rulezi, ce spui și când deschizi interfața.
Totul a fost rulat și testat cu **Semantica 0.7.0** și Python 3.13. Datele sunt fictive.

---

## 0. Ce e în pachet

```
demo_semantica/
├── GHID.md                        <- acest fișier
├── requirements.txt               <- ce se instalează
├── comun.py                       <- funcții comune (nu se rulează direct)
├── scena1_construire_graf.py      <- date împrăștiate -> graf, duplicate, conflict, proveniență
├── scena2_ontologie_validare.py   <- ontologie, SHACL, poarta de validare a deciziei
├── scena3_audit.py                <- "De ce s-a oprit T-14?" + călătorie în timp + export audit
├── scena4_context_ai.py           <- (opțional) contextul pentru AI
│
├── date/                          <- DATELE FIRMEI (fictive), cum ar veni din sisteme
│   ├── registru_echipamente.csv       export SAP: transformatoare și senzori
│   ├── scada_export.csv               citiri senzori; aici T-14 se scrie "T14"
│   ├── historian_export.csv           alt sistem; aici se scrie "Transformator T-14" și are o valoare diferită
│   ├── raport_mentenanta_martie.txt   text liber, scris de un tehnician
│   ├── procedura_R12.txt              procedura, în text
│   └── decizii_anterioare.json        decizia din aprilie (precedentul cu T-09)
│
├── decizii_om/                    <- CE DECIDE OMUL (fișiere pe care le editezi)
│   ├── aliasuri_confirmate.json       ce nume sunt același echipament
│   ├── surse_prioritare.json          ce sursă câștigă la conflict
│   ├── regula_R12.json                regula R-12 transcrisă din procedură
│   └── decizie_T14.json               propunerea de decizie (aprobat_de = null la început)
│
├── ontologie/                     <- SCRISE DE OM
│   ├── ontologie.ttl                  OWL: tipurile de noduri și legături
│   └── reguli_business.ttl            SHACL: "nicio decizie fără citire, regulă și aprobator"
│
├── capturi/                       <- capturi de ecran din Knowledge Explorer, ca să știi ce vei vedea
└── iesiri/                        <- se creează la rulare (grafuri, audit, prompturi)
```

Împărțirea pe foldere e și un mesaj pentru public: **`date/`** e ce are firma, **`decizii_om/`** și **`ontologie/`** sunt ce aduce omul, iar **`iesiri/`** e ce produce Semantica.

---

## 1. Ce îți trebuie

- Un laptop cu **Python 3.10, 3.11, 3.12 sau 3.13** (Semantica nu merge încă pe 3.14). Verifici cu `python --version` (pe macOS/Linux poate fi `python3 --version`).
- Un terminal: PowerShell pe Windows, Terminal pe macOS.
- Un editor de text pentru JSON (VS Code, Notepad++, chiar și Notepad).
- Internet doar la instalare. Demo-ul în sine rulează offline (scena 4 cu apel la model e opțională).

---

## 2. Instalare (o singură dată, cu o zi înainte)

1. Dezarhivează `demo_semantica.zip` într-un loc simplu, de exemplu `Documente/demo_semantica`.
2. Deschide terminalul **în acel folder**:
   ```
   cd cale/catre/demo_semantica
   ```
3. Creează un mediu Python separat (ca să nu strici alte instalări):
   ```
   python -m venv .venv
   ```
4. Activează-l:
   - Windows (PowerShell): `.venv\Scripts\Activate.ps1`
   - macOS / Linux: `source .venv/bin/activate`

   În fața liniei de comandă apare `(.venv)`. **Îl activezi de fiecare dată când deschizi un terminal nou pentru demo.**
5. Instalează Semantica și extensiile pentru SHACL și interfață:
   ```
   pip install -r requirements.txt
   ```
   Durează câteva minute.
6. Test rapid:
   ```
   python -c "import semantica; print('ok')"
   ```
   Prima rulare a oricărui script e mai lentă (10–30 s), pentru că Semantica își încarcă modulele. A doua oară merge mai repede. **De aceea faci o repetiție înainte de prezentare.**

> Mesajul `gensim is required for Node2Vec` care poate apărea e inofensiv: e o funcție opțională pe care demo-ul nu o folosește.

---

## 3. Cum rulezi o scenă

Din folderul demo-ului, cu `.venv` activat:

```
python scena1_construire_graf.py
```

Scenele se opresc între pași cu `[Enter pentru a continua]`, ca să poți explica. Pentru o repetiție fără opriri:

- Windows (PowerShell): `$env:DEMO_FARA_PAUZE="1"` apoi rulezi scenele
- macOS / Linux: `DEMO_FARA_PAUZE=1 python scena1_construire_graf.py`

Ordinea e obligatorie: 1 → 2 → 3 → 4. Fiecare scenă folosește ce a salvat cea dinainte în `iesiri/`.

---

## 4. Demo-ul, scenă cu scenă

Timp total: 10–12 minute (fără scena 4: 8–9 minute). Recomand **două terminale** deschise: unul pentru scripturi, unul pentru Knowledge Explorer.

### Scena 1: din date împrăștiate, un graf (≈3 min)

**Ce spui înainte:** „Firma are datele în patru locuri. Fiecare sistem scrie altfel numele transformatorului: SAP zice T-14, SCADA zice T14, historian-ul zice «Transformator T-14». Iar două sisteme nu sunt de acord asupra aceleiași temperaturi."

Poți deschide rapid `date/scada_export.csv` și `date/historian_export.csv` ca să vadă diferența.

**Rulezi:** `python scena1_construire_graf.py`

**Ce apare și ce comentezi, pe pași:**

| Pas | Ce apare pe ecran | Ce spui |
|---|---|---|
| 1–2 | Echipamentele din registru și numele diferite din SCADA și historian | Datele brute, cu inconsecvențele lor. |
| 3 | Extractorul **generic** găsește „Andrei Ionescu", dar ia și „Parc Solar Arad Pe" drept persoană. Extractorul **cu tipare de domeniu** găsește T14, P-2, PR-MENT-04 și data. | Un extractor generic nu știe ce e un transformator. Cunoașterea domeniului o aduce omul. |
| 4 | Semantica propune 15 perechi de posibile duplicate. Omul a confirmat 4. **Propunerea cu scorul cel mai mare (0.87, T-14 = T-22) e greșită.** | Momentul cheie: unealta propune, omul decide. Deciziile omului sunt în `decizii_om/aliasuri_confirmate.json`. |
| 5 | CONFLICT la citirea din 1 decembrie: SCADA 87.0, historian 91.0. | Semantica nu suprascrie în tăcere. Semnalează, iar regula omului (`surse_prioritare.json`) spune care sursă câștigă. Valoarea pierzătoare nu se șterge. |
| 6–7 | Graful e salvat. Pentru citirea de 87 °C se văd ambele surse: fișier, rând, sistem, valoare. | Asta e proveniența: fiecare fapt știe de unde vine. |

**Opțional, deschide interfața acum** (vezi secțiunea 5) cu `iesiri/graf_pas1.json` și arată **Knowledge Explorer**: nodurile colorate pe tipuri și bara de timp de jos (TEMPORAL SCRUBBER). Captura `capturi/1_graf_explorer.png` arată cum va arăta.

### Scena 2: ontologie, reguli și poarta de validare (≈3 min)

**Ce spui înainte:** „Graful are acum date. Dar cine spune ce tipuri de lucruri există și ce date au voie să intre?"

**Rulezi:** `python scena2_ontologie_validare.py`

| Pas | Ce apare | Ce spui |
|---|---|---|
| 1 | Ontologia **propusă automat**: clase (Transformator, Senzor, Citire...) și legături (areSenzor: Transformator → Senzor...). Salvată în `iesiri/ontologie_propusa.ttl`. | Semantica propune ontologia din date. Omul o corectează. Varianta aprobată e `ontologie/ontologie.ttl`. |
| 2 | Semantica **generează automat 9 forme SHACL**, salvate în `iesiri/reguli_shacl_generate.ttl`. Apare și o observație: generatorul a scris greșit tipurile de date, iar scriptul le corectează. | Regulile generate verifică doar **structura**. Nu știu că „orice decizie trebuie aprobată". Regulile de business le scrie omul: `ontologie/reguli_business.ttl`. Și: ce generează unealta trebuie verificat. |
| 3 | R-12 pe date: T-14 **DECLANȘATĂ** (29.11, 30.11, 01.12), T-22 nu se aplică. | Verificarea e deterministă: aceleași date dau mereu același rezultat. Nu e AI. |
| 4 | **REZULTAT VALIDARE: RESPINSĂ – Decizia trebuie aprobată de o persoană.** | Decizia nu intră în graf. Nu poți avea o decizie fără responsabil. |

**Momentul live:**
1. Deschide `decizii_om/decizie_T14.json` în editor.
2. Schimbă `"aprobat_de": null` în `"aprobat_de": "Mihai Pop"` (cu ghilimele). Salvează.
3. Rulează din nou `python scena2_ontologie_validare.py`.
4. Acum apare **CONFORMĂ. Decizia intră în graf**, cu legăturile: decizie → BAZAT_PE → 3 citiri, → JUSTIFICAT_DE → R-12, → APROBAT_DE → Mihai Pop, plus precedentul.

**Opțional, în interfață** (merge cu orice graf deschis): **Ontology Hub → Load Ontology → File Upload →** alegi `ontologie/ontologie.ttl` **→ Load File**, apoi tab-ul **Editor**. Se vede ontologia ca diagramă (captura `capturi/3_ontologie_editor.png`). Butonul **Propose** trimite modificările într-un flux de propunere și aprobare. Tab-ul **SHACL** (SHACL Studio) generează forme din ontologie, dar pentru ontologia noastră ele ies fără constrângeri. Asta confirmă ce ai spus la pasul 2: regulile de business le scrie omul.

### Scena 3: auditul (≈3 min) – momentul principal

**Ce spui înainte:** „A trecut o lună. Regulatorul întreabă: de ce ați oprit T-14 în plină zi?"

**Rulezi:** `python scena3_audit.py`

| Pas | Ce apare | Ce spui |
|---|---|---|
| 1 | Decizia DEC-2026-12-T14, cu rezultat, motivare și moment. | Pornim de la decizie. |
| 2 | Cele 3 citiri, fiecare cu sursa (fișier, rând, sistem). La 87 °C apare **conflictul** și cine l-a rezolvat. Apoi regula R-12 cu sursa ei, aprobatorul și nota din raport despre pompa P-2. | Asta e trasabilitatea: de la decizie înapoi la fiecare sursă. Nimic nu depinde de memoria cuiva. |
| 3 | Precedentul: T-09, aprilie, inspecție amânată, avarie după 9 zile. | Graful leagă deciziile între ele. Precedentul explică de ce nu s-a mai amânat. |
| 4 | Călătoria în timp: la 1 septembrie, 17 noduri, temperatura 72.4 °C, nicio decizie T-14. La 1 decembrie, 87 °C și decizia. | Faptele nu se șterg. Poți vedea exact ce știa sistemul la orice dată. |
| 5 | Exportul: `audit_T14.json`, `audit_T14_provenienta.ttl` (standard W3C PROV-O), `audit_T14_decizie.md`. Integritate: OK. | Dosarul pleacă la auditor într-un format standard. Registrul de proveniență are sume de control, deci se vede dacă a fost modificat. |

**Acum deschizi interfața** cu `iesiri/graf_final.json` (secțiunea 5):
- **Decisions → DEC-2026-12-T14**: lanțul arată exact dovezile: BAZAT_PE (cele 3 citiri), JUSTIFICAT_DE (R-12), APROBAT_DE (Mihai Pop). Vezi `capturi/2_decizie_T14.png`. Lista continuă cu vecinii mai depărtați (senzori, raport, conflict). Toate legăturile pleacă din decizie, chiar dacă interfața le afișează una sub alta.
- **Decisions → DEC-2026-04-T09**: legătura PRECEDENT_FOR către decizia T-14.
- **Knowledge Explorer**: trage de bara de timp de jos între 2018 și 2026 și arată cum apar nodurile în timp.

Poți deschide și `iesiri/audit_T14.json` într-un editor, ca să vadă că exportul e lizibil.

### Scena 4 (opțională): contextul pentru AI (≈2 min)

**Ce spui înainte:** „Cum folosește un AI tot acest graf? Nu îl primește întreg."

**Rulezi:** `python scena4_context_ai.py`

1. Apare subgraful din jurul deciziei: **15 noduri din 34**, scrise ca text. Fiecare fapt are sursa lângă el.
2. Se pregătesc două întrebări:
   - „De ce s-a oprit T-14 și cine a aprobat?" (răspunsul e în graf);
   - „Cât a costat pompa înlocuită?" (răspunsul **nu** e în graf).

**Două variante de rulare:**
- **Fără cheie API (merge oricum):** scriptul salvează prompturile în `iesiri/prompt_de_ce_T14.txt` și `iesiri/prompt_cost_pompa.txt`. Deschizi fișierul, copiezi tot textul și îl lipești în Claude, în browser. Pregătește-le înainte, ca să nu pierzi timp.
- **Cu cheie API Anthropic:** `pip install anthropic`, setezi `ANTHROPIC_API_KEY` (PowerShell: `$env:ANTHROPIC_API_KEY="..."`) și scriptul întreabă modelul direct. Modelul implicit este `claude-sonnet-5-5`. Îl schimbi cu variabila `DEMO_MODEL`.

**Ce spui la final:** „La prima întrebare, AI-ul răspunde și citează sursele. La a doua, trebuie să spună că nu știe. Graful garantează ce context a primit modelul. Nu garantează că modelul îl folosește corect, deci răspunsul se verifică față de surse."

---

## 5. Knowledge Explorer (interfața)

**Când îl deschizi:** după scena 1 (opțional), după scena 2 pentru ontologie (opțional) și **obligatoriu după scena 3**.

**Cum îl pornești:** în al doilea terminal, în folderul demo-ului, cu `.venv` activat:

- macOS / Linux:
  ```
  SEMANTICA_ALLOW_ANONYMOUS=true semantica-explorer --graph iesiri/graf_final.json
  ```
- Windows (PowerShell):
  ```
  $env:SEMANTICA_ALLOW_ANONYMOUS="true"
  semantica-explorer --graph iesiri/graf_final.json
  ```

Se deschide browserul la `http://127.0.0.1:8000`. Dacă nu se deschide singur, scrie adresa manual. Pornirea durează 15–30 de secunde.

**Important:**
- `SEMANTICA_ALLOW_ANONYMOUS=true` e necesar. Fără el, interfața pornește, dar nu primește date (serverul cere autentificare). E sigur aici, pentru că serverul ascultă doar pe calculatorul tău.
- Explorer-ul încarcă graful **la pornire**. Dacă rulezi din nou o scenă, oprești Explorer-ul cu `Ctrl+C` și îl pornești iar.
- Pentru graful de după scena 1, folosește `--graph iesiri/graf_pas1.json`.
- Dacă portul 8000 e ocupat, adaugă `--port 8010`.

**Ce secțiuni folosești (meniul din stânga):**

| Secțiune | La ce o folosești în demo |
|---|---|
| Knowledge Explorer | Graful vizual, culori pe tipuri, căutare de noduri, bara de timp (Temporal Scrubber) |
| Decisions | Lista deciziilor și lanțul fiecăreia: dovezi, regulă, aprobator, precedent |
| Ontology Hub | Încărcare și editare vizuală a ontologiei, fluxul Propose, SHACL Studio |
| Analyze, Enrich, Manage | Nu le folosim în demo |

---

## 6. Resetarea între repetiții

Înainte de prezentare, după repetiție:
1. În `decizii_om/decizie_T14.json` pune la loc `"aprobat_de": null`.
2. Șterge folderul `iesiri/`. Se recreează singur.
3. Oprește Explorer-ul (`Ctrl+C`).

Scena 1 pornește oricum curat: își șterge singură registrul de proveniență.

---

## 7. Ce am aflat testând (bun de știut pentru întrebări)

Câteva lucruri diferă de ce discutasem pe baza documentației:

- **Semantica generează și reguli SHACL** (`SHACLGenerator`), nu doar le validează. Dar sunt structurale: tipuri de date și tipuri de noduri. Regulile de business rămân la om.
- **Ontology Hub are un flux de aprobare** (Propose, approve, reject, publish), deci „omul aprobă ontologia" se poate face și din interfață.
- **Unealta greșește, iar demo-ul o arată:** extractorul generic a luat „Parc Solar Arad" drept persoană, deduplicarea a dat scorul cel mai mare unei perechi greșite (T-14 = T-22), iar generatorul SHACL a scris tipuri de date invalide (`xsd:xsd:string`). Toate trei susțin mesajul „omul rămâne în buclă".
- **Detalii tehnice ocolite în cod** (versiunea 0.7.0):
  - Explorer-ul afișează doar nodurile de tip `decision` scris cu literă mică, iar `add_decision()` scrie `Decision`. `comun.py` uniformizează eticheta la salvare.
  - Lanțul din Explorer urmează legăturile care **pleacă** din decizie. De aceea legăturile merg de la decizie la dovezi (BAZAT_PE, JUSTIFICAT_DE, APROBAT_DE). Ontologia și regulile SHACL sunt scrise în același sens.

**Ce e simplificat în demo, ca să ruleze offline și previzibil:**
- Extracția din raport folosește tipare (regex) date de om, nu un LLM. Semantica poate face extracție și cu LLM, dar ar cere cheie API și ar da rezultate variabile.
- Verificarea regulii R-12 e scrisă în Python, în scena 2. Semantica are și motoare de reguli (Datalog, Rete), dar pentru o regulă atât de simplă codul direct e mai ușor de arătat.
- Legătura T-14 → pompa P-2 e pusă direct în scenă, nu dedusă din text.

---

## 8. Probleme frecvente

| Problemă | Soluție |
|---|---|
| `No module named semantica` | Nu ai activat `.venv`. Vezi pasul 2.4. |
| `pyshacl is required` | Ai instalat fără extensii. Rulează `pip install -r requirements.txt`. |
| `Lipseste graf_pas1.json` / `graf_final.json` | Ai sărit o scenă. Rulează-le în ordine. |
| Scena 2 trece din prima | `aprobat_de` e deja completat de la repetiție. Vezi secțiunea 6. |
| Explorer: pagina se deschide, dar nu apar date | Lipsește `SEMANTICA_ALLOW_ANONYMOUS=true`. |
| Explorer: nu apare decizia T-14 | Explorer-ul a pornit înainte de scena 2. Repornește-l. |
| Activarea `.venv` e blocată în PowerShell | Rulează o dată `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. |
| Scripturile pornesc greu | E normal la prima rulare. Fă repetiția înainte. |

---

## 9. Plan B

Proiectul e la versiunea 0.x, deci înainte de prezentare:
- Rulează toate scenele o dată și păstrează folderul `iesiri/`. Dacă ceva cade live, arăți fișierele salvate și pornești Explorer-ul pe `iesiri/graf_final.json`.
- Fă capturi de ecran sau o înregistrare video a terminalului și a Explorer-ului.
- Fixează versiunea: `requirements.txt` cere exact `semantica 0.7.0`. Nu face upgrade înainte de prezentare.
