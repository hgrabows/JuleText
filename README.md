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

### Am einfachsten: von einem KI-Assistenten installieren lassen

Wer [Claude Code](https://claude.com/claude-code), Codex oder einen ähnlichen
Coding-Assistenten nutzt: Projekt herunterladen, im Ordner `JuleText` den Assistenten
starten und diesen Satz eingeben:

```text
Installiere JuleText nach der Anleitung in AGENTS.md und prüfe, ob es funktioniert.
```

Der Assistent findet die passende Python-Version, richtet alles ein, lädt das Modell
und testet die Installation. Die genauen Schritte für Assistenten stehen in
[AGENTS.md](AGENTS.md) (Claude Code liest sie über `CLAUDE.md` automatisch mit).

Projekt herunterladen geht mit `git clone https://github.com/hgrabows/JuleText.git`
oder auf GitHub über **Code → Download ZIP** (dann entpacken).

### Von Hand installieren

#### Voraussetzungen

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

#### Schritt für Schritt

Die Installation besteht aus **vier Schritten** und dauert je nach Internet 5–15 Minuten.
Alle Befehle werden in einem Terminal eingegeben (macOS: Programm „Terminal";
Windows: „Eingabeaufforderung" oder „PowerShell"; Linux: beliebiges Terminal).

##### 1. Projekt herunterladen

```bash
git clone https://github.com/hgrabows/JuleText.git
cd JuleText
```

Alle weiteren Befehle werden **in diesem Ordner `JuleText`** ausgeführt.

##### 2. Python-Umgebung anlegen

Eine eigene Umgebung (`.venv`) sorgt dafür, dass nichts an deiner restlichen
Python-Installation verändert wird.

| macOS / Linux | Windows |
|---|---|
| `python3.11 -m venv .venv` | `py -3.11 -m venv .venv` |

##### 3. Abhängigkeiten installieren (ca. 600 MB, u. a. TensorFlow)

| macOS / Linux | Windows |
|---|---|
| `.venv/bin/pip install -r requirements.txt` | `.venv\Scripts\pip install -r requirements.txt` |

##### 4. Handschrift-Modell herunterladen ⚠️ Pflicht

Das eigentliche Handschrift-Modell ist **nicht** in diesem Repository enthalten
(Begründung unter [Rechtliches](#rechtliches)). Dieser Schritt lädt es einmalig vom
Original-Projekt [sjvasquez/handwriting-synthesis](https://github.com/sjvasquez/handwriting-synthesis)
herunter (ca. 85 MB), legt es im Unterordner `hws/` ab und passt es an TensorFlow 2 an:

| macOS / Linux | Windows |
|---|---|
| `.venv/bin/python setup_model.py` | `.venv\Scripts\python setup_model.py` |

So sieht es aus, wenn alles geklappt hat:

```text
1/3  Lade handwriting-synthesis von GitHub (ca. 85 MB) …
2/3  Passe Code an TensorFlow 2 an …
3/3  Prüfe Dateien …

Fertig. Starten mit:  python app.py
```

Ohne diesen Schritt startet JuleText nicht, sondern meldet:
`Das Handschrift-Modell fehlt. Bitte zuerst ausführen: python setup_model.py`

**Fertig!** Weiter mit [Starten](#starten).

<details>
<summary><b>Alternative: alles mit uv (holt Python 3.11 automatisch, schneller)</b></summary>

Wenn [uv](https://docs.astral.sh/uv/) installiert ist, ersetzen die folgenden Befehle
die Schritte 2–4 (Python muss dann nicht separat installiert werden):

```bash
uv venv -p 3.11 .venv
uv pip install -p .venv -r requirements.txt
.venv/bin/python setup_model.py        # Windows: .venv\Scripts\python setup_model.py
```
</details>

### Probleme bei der Installation

| Meldung / Problem | Lösung |
|---|---|
| `python3.11: command not found` bzw. `py -3.11` findet nichts | Python 3.11 installieren (siehe oben) oder die uv-Variante nutzen |
| `No matching distribution found for tensorflow==2.15.1` | Falsche Python-Version (3.12+). Ordner `.venv` löschen und Schritt 2 mit Python 3.11 wiederholen |
| `Fehler: 'git' wurde nicht gefunden` | [Git installieren](https://git-scm.com/downloads), Terminal neu öffnen, Schritt 4 wiederholen |
| `Ordner 'hws' existiert, ist aber unvollständig` | Download wurde abgebrochen: Ordner `hws` löschen und Schritt 4 wiederholen |
| `Modell ist bereits eingerichtet` | Alles gut – Schritt 4 wurde schon erledigt |
| Netzwerkfehler beim Download | Internetverbindung prüfen und Schritt 4 wiederholen |

### Aktualisieren

```bash
git pull
.venv/bin/pip install -r requirements.txt     # Windows: .venv\Scripts\pip install -r requirements.txt
```

Das Modell im Ordner `hws/` bleibt dabei erhalten. Nur wenn in den Versionshinweisen
steht, dass sich der Patch geändert hat: Ordner `hws` löschen und Schritt 4 wiederholen.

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
| `AGENTS.md` / `CLAUDE.md` | Installations- und Arbeitshinweise für KI-Assistenten |
| `app.py` | Lokaler Webserver (Flask) |
| `static/index.html` | Oberfläche (PDF.js) |
| `handwriting.py` | Umbruch, Layout, Umlaute, krumme Zeilen, Qualitätsprüfung |
| `pdf_textfix.py` | Repariert falsche Textkodierung in PDFs |
| `setup_model.py` | Holt das Modell und wendet `patches/hws-tf2.patch` an |
| `patches/hws-tf2.patch` | Portierung von TensorFlow 1.6 auf 2.15 (`tf.compat.v1`) |

## Rechtliches

Der Code dieses Projekts steht unter der [MIT-Lizenz](LICENSE).

Das Handschrift-Modell (Code und trainierte Gewichte) stammt von
[sjvasquez/handwriting-synthesis](https://github.com/sjvasquez/handwriting-synthesis).
Dieses Repository hat keine Lizenz und wird daher **nicht** mitgeliefert, sondern bei der
Installation direkt vom Original geladen. Die Datei `patches/hws-tf2.patch` enthält nur
die Änderungen für TensorFlow 2. Das Modell wurde auf dem
[IAM On-Line Handwriting Database](https://fki.tic.heia-fr.ch/databases/iam-on-line-handwriting-database)
trainiert, die nur für nicht-kommerzielle Forschung freigegeben ist – bitte entsprechend nutzen.
