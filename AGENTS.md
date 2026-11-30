# Hinweise für KI-Assistenten (Claude Code, Codex & Co.)

JuleText ist eine lokale Web-App (Flask + PDF.js), die Text als Handschrift in PDFs
schreibt. Das Handschrift-Modell (TensorFlow) wird NICHT mitgeliefert, sondern von
`setup_model.py` aus dem Original-Repo geholt und gepatcht.

## Installation durchführen

Wenn der Nutzer um Installation bittet, diese Schritte im Projektordner ausführen
und nach jedem Schritt das Ergebnis prüfen:

1. **Python 3.9–3.11 finden.** TensorFlow 2.15 unterstützt KEIN Python 3.12+.
   - Prüfen: `python3.11 --version`, `python3.10 --version`, unter Windows `py -3.11 --version`.
   - Ist `uv` vorhanden (`uv --version`), kann es Python 3.11 selbst besorgen:
     `uv venv -p 3.11 .venv` (dann Schritt 2 überspringen und in Schritt 3
     `uv pip install -p .venv -r requirements.txt` verwenden).
   - Nichts davon vorhanden: dem Nutzer sagen, wie Python 3.11 installiert wird
     (macOS `brew install python@3.11`, Windows python.org-Installer, Debian/Ubuntu
     `sudo apt install python3.11 python3.11-venv`) – nicht eigenmächtig systemweit
     installieren, ohne zu fragen.
2. **Virtuelle Umgebung:** `python3.11 -m venv .venv` (Windows: `py -3.11 -m venv .venv`).
   Keine globalen Pakete installieren.
3. **Abhängigkeiten:** `.venv/bin/pip install -r requirements.txt`
   (Windows: `.venv\Scripts\pip install -r requirements.txt`). Dauert einige Minuten (~600 MB).
4. **Modell holen (Pflicht):** `.venv/bin/python setup_model.py`
   (Windows: `.venv\Scripts\python setup_model.py`). Braucht `git` und Internet.
   Erfolgreich, wenn die Ausgabe mit `Fertig.` endet und
   `hws/checkpoints/model-17900.index` existiert.
5. **Prüfen**, ohne den Server dauerhaft zu starten:
   ```bash
   .venv/bin/python -c "import app; c = app.app.test_client(); print(c.get('/').status_code); r = c.post('/api/generate', json={'text': 'Test', 'box': [0, 0, 200, 40]}); print(r.status_code, len(r.get_json()['strokes']) > 0)"
   ```
   Erwartet: `200` und `200 True` (TensorFlow-Warnungen auf stderr sind normal).
6. **Dem Nutzer erklären, wie er startet:** `start.command` (macOS, Doppelklick),
   `start.bat` (Windows), `./start.sh` (Linux) oder `.venv/bin/python app.py`,
   dann http://127.0.0.1:5055 öffnen. Den Server nicht selbst im Hintergrund
   laufen lassen, außer der Nutzer will das.

## Typische Fehler

- `No matching distribution found for tensorflow==2.15.1` → falsche Python-Version;
  `.venv` löschen und mit 3.11 neu anlegen.
- `Ordner 'hws' existiert, ist aber unvollständig` → `hws/` löschen, Schritt 4 wiederholen.
- `Das Handschrift-Modell fehlt` beim Start → Schritt 4 wurde nicht ausgeführt.

## Für Änderungen am Code

- `hws/` ist generiert (gitignored). Änderungen am Modellcode gehören in
  `patches/hws-tf2.patch` (erzeugen mit `git -C hws diff > patches/hws-tf2.patch`),
  sonst gehen sie bei Neuinstallation verloren.
- Code und Gewichte von sjvasquez/handwriting-synthesis haben keine Lizenz: niemals
  ins Repository committen.
- Oberfläche: `static/index.html` (wird vom Server direkt von der Platte geliefert,
  Browser-Reload genügt). Server-Code (`app.py`, `handwriting.py`, `pdf_textfix.py`)
  braucht einen Neustart.
