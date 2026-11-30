# JuleText – Handschrift ins PDF

Ein bestehendes PDF öffnen, einen Kasten aufziehen, Text hineinkopieren – und der Text
erscheint als **echte, gezeichnete Handschrift** genau in diesem Kasten. Ideal für
Arbeitsblätter, Formulare oder Briefe, die „handschriftlich" ausgefüllt aussehen sollen.

Die Handschrift erzeugt ein neuronales Netz (Alex Graves, *Generating Sequences with
Recurrent Neural Networks*, in der Umsetzung von
[sjvasquez/handwriting-synthesis](https://github.com/sjvasquez/handwriting-synthesis)).
Alles läuft lokal auf deinem Rechner – kein Text verlässt den Computer.

## Funktionen

- PDF öffnen (Knopf oder per Drag & Drop), beliebig viele Kästen auf beliebigen Seiten
- Zeilenumbrüche, Leerzeilen und Einrückungen bleiben erhalten; lange Zeilen werden an
  der Kastenbreite umbrochen, auf Wunsch wird die Schrift automatisch verkleinert
- 13 Schriftstile (Stil 11 = Schreibschrift), Sauberkeit, Schriftgröße, Zeilenabstand,
  „krumme Zeilen" (schief/wellig wie ohne Lineal), Strichstärke und Farbe
- Jedes Erzeugen liefert eine neue Variante; entgleiste Zeilen werden automatisch neu erzeugt
- Umlaute (ä ö ü) werden unterstützt; ß wird als „ss" geschrieben
- Text aus dem PDF markieren und kopieren (Modus „Text markieren")
- Repariert PDFs mit kaputter Textkodierung (z. B. vom iPhone/iPad erzeugt, wo beim
  Kopieren „0LJUDQWV" statt „Migrants" herauskommt)
- Die Handschrift wird als Vektorlinien ins PDF geschrieben – keine unsichtbare
  Textebene, es sieht aus wie wirklich geschrieben

## Installation

### Voraussetzungen

| | |
|---|---|
| **Python 3.9, 3.10 oder 3.11** | TensorFlow 2.15 läuft **nicht** mit Python 3.12 oder neuer |
| **Git** | zum Herunterladen von Projekt und Modell |
| **Internet** | einmalig für die Installation (~600 MB) und für die PDF-Anzeige im Browser |

Läuft auf macOS (Intel und Apple Silicon), Windows und Linux.

<details>
<summary><b>Python 3.11 installieren, falls nicht vorhanden</b></summary>

- **macOS:** `brew install python@3.11` (mit [Homebrew](https://brew.sh)) oder
  [Installer von python.org](https://www.python.org/downloads/release/python-3119/)
- **Windows:** [Installer von python.org](https://www.python.org/downloads/release/python-3119/)
  – beim Installieren **„Add python.exe to PATH"** anhaken
- **Linux (Ubuntu/Debian):** `sudo apt install python3.11 python3.11-venv`
- **Alternativ überall:** mit [uv](https://docs.astral.sh/uv/) – siehe unten

Prüfen mit `python3.11 --version` (Windows: `py -3.11 --version`).
</details>

### Schritt für Schritt

**macOS / Linux** (Terminal):

```bash
git clone https://github.com/<DEIN-NAME>/JuleText.git
cd JuleText
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python setup_model.py
```

**Windows** (Eingabeaufforderung oder PowerShell):

```bat
git clone https://github.com/<DEIN-NAME>/JuleText.git
cd JuleText
py -3.11 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python setup_model.py
```

<details>
<summary><b>Variante mit uv (holt Python 3.11 automatisch)</b></summary>

```bash
git clone https://github.com/<DEIN-NAME>/JuleText.git
cd JuleText
uv venv -p 3.11 .venv
uv pip install -p .venv -r requirements.txt
.venv/bin/python setup_model.py        # Windows: .venv\Scripts\python setup_model.py
```
</details>

`setup_model.py` lädt das Handschrift-Modell (ca. 85 MB) von GitHub und passt es an
TensorFlow 2 an. Das Original wird nicht in diesem Repository mitgeliefert, weil es
keine Lizenz hat (siehe [Rechtliches](#rechtliches)).

## Starten

| System | |
|---|---|
| macOS | Doppelklick auf **`start.command`** (beim ersten Mal: Rechtsklick → Öffnen) |
| Windows | Doppelklick auf **`start.bat`** |
| Linux | `./start.sh` |
| Überall | `.venv/bin/python app.py` (Windows: `.venv\Scripts\python app.py`) |

Dann im Browser **http://127.0.0.1:5055** öffnen (die Start-Skripte machen das automatisch).
Beenden mit `Strg+C` im Terminalfenster.

Anderer Port: Umgebungsvariable `JULETEXT_PORT`, z. B. `JULETEXT_PORT=8080 .venv/bin/python app.py`.

## Bedienung

1. **PDF öffnen** – Knopf oben links oder Datei ins Fenster ziehen.
2. **Kasten aufziehen** – auf der Seite klicken und ziehen. Kästen lassen sich
   verschieben und an der Ecke unten rechts vergrößern; `Entf` löscht.
3. **Text einfügen** – rechts ins Textfeld.
4. **Handschrift erzeugen** (`⌘/Strg + Enter`). Gefällt es nicht: nochmal klicken.
5. Einstellungen ändern → **„↻ Aktualisieren"** klicken.
6. **PDF speichern** – lädt `<name>_handschrift.pdf` herunter.

Text aus dem PDF kopieren: oben auf **„Text markieren"** umschalten (Taste `T`),
markieren, `⌘/Strg + C`. Zurück zum Kastenzeichnen mit `B`.

| Einstellung | Wirkung |
|---|---|
| Schriftstil | 11 = Schreibschrift, 0/1 = halb verbunden, übrige eher Druckschrift, 2 = verbunden, aber unzuverlässig |
| Sauberkeit | höher = ordentlicher, niedriger = lebendiger (und fehleranfälliger) |
| Krumme Zeilen | 0 = schnurgerade, ab ~1 deutlich schief und wellig |
| Schriftgröße / Zeilenabstand | Größe der Schrift / Abstand als Vielfaches davon |
| Strichstärke / Farbe | wirken sofort, ohne Neuberechnung |

## Grenzen

- Das Modell wurde mit englischer Handschrift trainiert. Es kennt kein großes Q, X, Z
  und kein ß (→ q, x, z, ss). Umlaut-Punkte werden nachträglich gesetzt.
- Gelegentlich verschreibt sich das Modell (zusammengezogene Wörter, unleserliche
  Buchstaben) → einfach neu erzeugen.
- Die PDF-Anzeige (PDF.js) wird aus dem Internet geladen.
- Die Reparatur kaputter Textkodierung braucht die passende Schrift auf dem Rechner
  (z. B. Arial).

## Aufbau

| Datei | Inhalt |
|---|---|
| `app.py` | Lokaler Webserver (Flask) |
| `static/index.html` | Oberfläche (PDF.js) |
| `handwriting.py` | Umbruch, Layout, Umlaute, krumme Zeilen, Qualitätsprüfung |
| `pdf_textfix.py` | Repariert falsche Textkodierung in PDFs |
| `setup_model.py` | Holt das Modell und wendet `patches/hws-tf2.patch` an |
| `patches/hws-tf2.patch` | Portierung von TensorFlow 1.6 auf 2.15 (`tf.compat.v1`) |

## Rechtliches

Der Code dieses Projekts steht unter der in `LICENSE` genannten Lizenz.

Das Handschrift-Modell (Code und trainierte Gewichte) stammt von
[sjvasquez/handwriting-synthesis](https://github.com/sjvasquez/handwriting-synthesis).
Dieses Repository hat keine Lizenz und wird daher **nicht** mitgeliefert, sondern bei der
Installation direkt vom Original geladen. Die Datei `patches/hws-tf2.patch` enthält nur
die Änderungen für TensorFlow 2. Das Modell wurde auf dem
[IAM On-Line Handwriting Database](https://fki.tic.heia-fr.ch/databases/iam-on-line-handwriting-database)
trainiert, die nur für nicht-kommerzielle Forschung freigegeben ist – bitte entsprechend nutzen.
