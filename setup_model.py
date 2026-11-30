"""Lädt das Handschrift-Modell (sjvasquez/handwriting-synthesis) herunter und
passt es an TensorFlow 2 an.

Das Original-Repository hat keine Lizenz und wird deshalb nicht mitgeliefert,
sondern hier direkt von GitHub geholt – auf genau dem getesteten Stand.

Aufruf:  python setup_model.py
"""
import os
import shutil
import subprocess
import sys

REPO = "https://github.com/sjvasquez/handwriting-synthesis.git"
COMMIT = "5f58984c3bc793bd8930bad7012cd2008d4a4a66"
BASE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(BASE, "hws")
PATCH = os.path.join(BASE, "patches", "hws-tf2.patch")


def run(*cmd, cwd=None):
    print("  $", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True)


def main():
    if shutil.which("git") is None:
        sys.exit("Fehler: 'git' wurde nicht gefunden. Bitte Git installieren (https://git-scm.com).")

    if os.path.exists(os.path.join(TARGET, "checkpoints", "model-17900.index")):
        print("Modell ist bereits eingerichtet (Ordner 'hws'). Nichts zu tun.")
        print("Zum Neu-Einrichten den Ordner 'hws' löschen und das Skript erneut starten.")
        return

    if os.path.exists(TARGET):
        sys.exit("Fehler: Ordner 'hws' existiert, ist aber unvollständig. Bitte löschen und neu starten.")

    try:
        print("1/3  Lade handwriting-synthesis von GitHub (ca. 85 MB) …")
        run("git", "clone", "--quiet", REPO, TARGET)
        run("git", "checkout", "--quiet", COMMIT, cwd=TARGET)

        print("2/3  Passe Code an TensorFlow 2 an …")
        run("git", "apply", "--whitespace=nowarn", PATCH, cwd=TARGET)
    except (subprocess.CalledProcessError, KeyboardInterrupt) as e:
        step = "Einrichten" if os.path.exists(os.path.join(TARGET, ".git")) else "Download"
        shutil.rmtree(TARGET, ignore_errors=True)  # halben Download nicht liegen lassen
        sys.exit(f"\nFehler beim {step} ({e.__class__.__name__}). Bitte Internetverbindung prüfen "
                 "und das Skript erneut starten.")

    print("3/3  Prüfe Dateien …")
    for f in ("checkpoints/model-17900.index", "checkpoints/model-17900.data-00000-of-00001",
              "styles/style-11-strokes.npy", "rnn.py"):
        if not os.path.exists(os.path.join(TARGET, f)):
            sys.exit(f"Fehler: {f} fehlt.")
    print("\nFertig. Starten mit:  python app.py")


if __name__ == "__main__":
    main()
