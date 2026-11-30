"""Handschrift-Engine auf Basis von sjvasquez/handwriting-synthesis.

Erzeugt Strichzüge für Text, umbrochen auf eine Kastenbreite, und
liefert sie als Polylinien in PDF-Koordinaten (Punkte, Ursprung oben links).
"""
import os
import sys
import threading
import logging

import numpy as np

HWS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hws")
sys.path.insert(0, HWS_DIR)
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

if not os.path.exists(os.path.join(HWS_DIR, "checkpoints", "model-17900.index")):
    raise SystemExit("Das Handschrift-Modell fehlt. Bitte zuerst ausführen:  python setup_model.py")

import drawing  # noqa: E402

ALPHABET = set(drawing.alphabet)
CHUNK_CHARS = 40        # Modell wird bei langen Zeilen unzuverlässig -> Stücke
MODEL_LINE_HEIGHT = 60.0  # Zeilenhöhe in Modelleinheiten (wie im Original-Demo)
SCALE_RAW = 1.5           # Original-Demo skaliert Offsets um 1.5

# Ersatz für Zeichen, die das Modell nicht kennt
REPLACE = {
    "ß": "ss", "Q": "q", "X": "x", "Z": "z",
    "„": '"', "“": '"', "”": '"', "‚": "'", "‘": "'", "’": "'", "´": "'", "`": "'",
    "–": "-", "—": "-", "…": "...", "&": "u.", "/": "-", "+": "-",
    " ": " ", "*": "", "_": "-", "[": "(", "]": ")", "{": "(", "}": ")",
    "é": "e", "è": "e", "ê": "e", "à": "a", "á": "a", "ç": "c", "ñ": "n",
}
# Umlaute: Grundbuchstabe + zwei Punkte
UMLAUTS = {"ä": "a", "ö": "o", "ü": "u", "Ä": "A", "Ö": "O", "Ü": "U"}


def normalize(text):
    """Text -> (modelltauglicher Text, Liste der Indizes mit Umlautpunkten)."""
    out = []
    dots = []
    for ch in text:
        if ch in UMLAUTS:
            dots.append(len(out))
            out.append(UMLAUTS[ch])
            continue
        rep = REPLACE.get(ch, ch)
        for c in rep:
            if c in ALPHABET:
                out.append(c)
    return "".join(out), dots


class Hand:
    def __init__(self):
        cwd = os.getcwd()
        os.chdir(HWS_DIR)
        try:
            from rnn import rnn
            self.nn = rnn(
                log_dir="logs", checkpoint_dir="checkpoints", prediction_dir="predictions",
                learning_rates=[.0001, .00005, .00002], batch_sizes=[32, 64, 64],
                patiences=[1500, 1000, 500], beta1_decays=[.9, .9, .9],
                validation_batch_size=32, optimizer="rms", num_training_steps=100000,
                warm_start_init_step=17900, regularization_constant=0.0, keep_prob=1.0,
                enable_parameter_averaging=False, min_steps_to_checkpoint=2000,
                log_interval=20, logging_level=logging.CRITICAL, grad_clip=10,
                lstm_size=400, output_mixture_components=20, attention_mixture_components=10,
            )
            self.nn.restore()
        finally:
            os.chdir(cwd)
        self.lock = threading.Lock()
        self.styles = {}
        for i in range(13):
            s = np.load(os.path.join(HWS_DIR, "styles", f"style-{i}-strokes.npy"))
            c = np.load(os.path.join(HWS_DIR, "styles", f"style-{i}-chars.npy")).tobytes().decode("utf-8")
            self.styles[i] = (s, c)
        self._char_width = {}

    # ------------------------------------------------------------------ Modell
    def _sample(self, lines, style, bias):
        """lines: Liste modelltauglicher Strings. -> Liste (coords[N,3], charidx[N])"""
        n = len(lines)
        x_p, c_p = self.styles[style]
        prefix = c_p + " "
        enc = [drawing.encode_ascii(prefix + l) for l in lines]
        maxc = max(len(e) for e in enc)
        x_prime = np.zeros([n, len(x_p), 3])
        x_prime_len = np.full([n], len(x_p))
        chars = np.zeros([n, maxc])
        chars_len = np.zeros([n])
        for i, e in enumerate(enc):
            x_prime[i] = x_p
            chars[i, :len(e)] = e
            chars_len[i] = len(e)
        with self.lock:
            samples, phis = self.nn.session.run(
                [self.nn.sampled_sequence, self.nn.sampled_phi],
                feed_dict={
                    self.nn.prime: True,
                    self.nn.x_prime: x_prime,
                    self.nn.x_prime_len: x_prime_len,
                    self.nn.num_samples: n,
                    self.nn.sample_tsteps: 40 * max(len(l) for l in lines) + 40,
                    self.nn.c: chars,
                    self.nn.c_len: chars_len,
                    self.nn.bias: [bias] * n,
                },
            )
        res = []
        for i in range(n):
            mask = ~np.all(samples[i] == 0.0, axis=1)
            off = samples[i][mask].copy()
            # phi[t] = Aufmerksamkeit auf Zeichen; Ausgabe t ist Eingabe t+1
            ph = phis[i][mask]
            cidx = np.argmax(ph, axis=1) - len(prefix)
            # Kritzel nach dem letzten Zeichen abschneiden
            past = np.where(cidx >= len(lines[i]))[0]
            if len(past) and past[0] > 2:
                # bis zum nächsten Absetzen des Stifts weiterschreiben lassen
                ups = np.where(off[past[0]:, 2] == 1)[0]
                if len(ups):
                    cut = past[0] + ups[0] + 1
                    off, cidx = off[:cut], cidx[:cut]
            if len(off) < 2:
                res.append((np.zeros((0, 3)), np.zeros(0, int)))
                continue
            off[:, :2] *= SCALE_RAW
            coords = drawing.offsets_to_coords(off)
            coords = drawing.denoise(coords)
            coords[:, :2] = drawing.align(coords[:, :2])
            coords[:, 1] *= -1  # y nach unten
            coords[:, 0] -= coords[:, 0].min()
            res.append((coords, cidx))
        return res

    def sample_lines(self, lines, style, bias, batch=12, retries=4):
        out = [None] * len(lines)
        todo = list(range(len(lines)))
        for attempt in range(retries + 1):
            bad = []
            for k in range(0, len(todo), batch):
                idx = todo[k:k + batch]
                for i, r in zip(idx, self._sample([lines[i] for i in idx], style, bias)):
                    q = _quality(r, lines[i])
                    if out[i] is None or q > out[i][1]:
                        out[i] = (r, q)
                    if q < 0:
                        bad.append(i)
            if not bad:
                break
            todo = bad
        return [r for r, _ in out]

    def char_width(self, style):
        """Durchschnittliche Breite pro Zeichen (Modelleinheiten), einmal gemessen."""
        if style not in self._char_width:
            txt = ["the quick brown fox jumps over the lazy dog", "Hallo, wie geht es dir heute?"]
            r = self.sample_lines(txt, style, 0.9)
            w = [c[:, 0].max() / len(t) for (c, _), t in zip(r, txt) if len(c)]
            self._char_width[style] = float(np.median(w)) if w else 14.0
        return self._char_width[style]

    # ------------------------------------------------------------------ Layout
    @staticmethod
    def wrap(text, max_chars_for_width):
        """Umbruch; behält Zeilenumbrüche, Leerzeilen und Einrückung.
        Liefert Liste von (Einrückung in Zeichen, Zeilentext) bzw. None für Leerzeile."""
        out = []
        text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\t", "    ")
        for para in text.split("\n"):
            if not para.strip():
                out.append(None)
                continue
            indent = len(para) - len(para.lstrip(" "))
            limit = max(4, max_chars_for_width - indent)
            words = para.strip().split()
            cur = ""
            first = True
            for w in words:
                while len(w) > limit:  # überlange Wörter hart trennen
                    if cur:
                        out.append((indent if first else 0, cur)); first = False; cur = ""
                    out.append((indent if first else 0, w[:limit - 1] + "-")); first = False
                    w = w[limit - 1:]
                cand = (cur + " " + w) if cur else w
                lim = limit if first else max(4, max_chars_for_width)
                if len(cand) <= lim:
                    cur = cand
                else:
                    out.append((indent if first else 0, cur)); first = False
                    cur = w
            if cur:
                out.append((indent if first else 0, cur))
        return out

    def layout(self, text, box, style=9, bias=0.75, line_height=None, autofit=True, natural=0.5, spacing=1.0):
        """box: (x, y, w, h) in PDF-Punkten. Liefert dict mit Polylinien.
        natural: 0 = Zeilen schnurgerade, 1 = deutlich schief/wellig (wie freihand ohne Linien)."""
        x0, y0, bw, bh = box
        spacing = max(0.6, float(spacing or 1.0))  # Zeilenabstand als Vielfaches der Schriftgröße
        k = max(0.0, float(natural))
        rng = np.random.default_rng()
        box_slope = np.radians(rng.normal(0, 0.9)) * k  # ganzer Text driftet leicht
        cw = self.char_width(style)  # Modelleinheiten pro Zeichen

        def plan(lh):
            s = lh / MODEL_LINE_HEIGHT
            maxc = int(bw / (cw * s * 1.05))
            return self.wrap(text, maxc)

        if autofit or not line_height:
            lh = min(line_height or 40.0, bh)
            while lh > 6:
                rows = plan(lh)
                if (len(rows) - 1) * lh * spacing + lh <= bh:
                    break
                lh *= 0.95
        else:
            lh = line_height
        rows = plan(lh)
        scale = lh / MODEL_LINE_HEIGHT
        pitch = lh * spacing

        # jede Zeile in Stücke <= CHUNK_CHARS (an Wortgrenzen) zerlegen
        row_chunks = []
        flat = []
        for r in rows:
            if r is None:
                row_chunks.append(None)
                continue
            chunks = []
            for piece in _chunk(r[1], CHUNK_CHARS):
                t, d = normalize(piece)
                if t.strip():
                    chunks.append((len(flat), d))
                    flat.append(t)
            row_chunks.append(chunks)
        samples = self.sample_lines(flat, style, bias) if flat else []
        space = cw * scale * 0.9

        strokes = []
        y = y0
        overflow = False
        for r, chunks in zip(rows, row_chunks):
            if r is None or not chunks:
                y += pitch
                continue
            parts = [(samples[i], d) for i, d in chunks if len(samples[i][0])]
            if not parts:
                y += pitch
                continue
            indent_pt = r[0] * cw * scale
            total = sum(c[:, 0].max() for (c, _), _ in parts) * scale + space * (len(parts) - 1)
            avail = bw - indent_pt
            s = scale * min(1.0, avail / total) if total > 0 else scale  # zu breit -> verkleinern
            gap = space * s / scale
            baseline = y + lh * 0.62
            x = x0 + indent_pt
            line_strokes = []
            for (coords, cidx), dots in parts:
                pts = np.empty((len(coords), 2))
                pts[:, 0] = x + coords[:, 0] * s
                # jedes Stück (ca. 40 Zeichen) sitzt minimal anders auf der Zeile
                pts[:, 1] = baseline + coords[:, 1] * s + rng.normal(0, 0.04 * lh) * k
                line_strokes.extend(_split_strokes(pts, coords[:, 2]))
                line_strokes.extend(_umlaut_dots(pts, cidx, dots, s, coords))
                x += coords[:, 0].max() * s + gap
            if k > 0:
                line_strokes = _wobble(line_strokes, x0 + indent_pt, lh, k, box_slope, rng)
            strokes.extend(line_strokes)
            if y + lh > y0 + bh + 0.5:
                overflow = True
            y += pitch
        return {"strokes": strokes, "line_height": lh, "overflow": overflow, "scale": scale}


def _wobble(strokes, xs, lh, k, box_slope, rng):
    """Zeile leicht schief, wellig und versetzt – wie von Hand ohne Lineal."""
    angle = box_slope + np.radians(rng.normal(0, 1.3)) * k
    dy = rng.normal(0, 0.08 * lh) * k
    dx = abs(rng.normal(0, 0.10 * lh)) * k          # Rand wandert nur nach rechts (bleibt im Kasten)
    amp = 0.12 * lh * k * rng.uniform(0.5, 1.0)      # sanfte Welle
    period = rng.uniform(6, 12) * lh
    phase = rng.uniform(0, 2 * np.pi)
    t = np.tan(angle)
    out = []
    for st in strokes:
        a = np.asarray(st, dtype=float)
        px = a[:, 0] - xs
        a[:, 1] += dy + px * t + amp * np.sin(2 * np.pi * px / period + phase)
        a[:, 0] += dx
        out.append(np.round(a, 2).tolist())
    return out


def _quality(res, text):
    """0 = gut, < 0 = vermutlich entgleist (Aufmerksamkeit springt / Zeichen übersprungen)."""
    coords, cidx = res
    n = len(text)
    if len(coords) < 3 or n == 0:
        return -100.0
    cnt = np.bincount(np.clip(cidx, 0, n), minlength=n + 1)[:n]
    missing = sum(1 for i in range(n) if text[i] != " " and cnt[i] == 0)
    jumps = int(np.sum(np.diff(cidx) > 1))
    score = -(3 * missing + max(0, jumps - 1))
    return float(score)


def _split_strokes(pts, eos):
    out = []
    start = 0
    for i in range(len(pts)):
        if eos[i] == 1 or i == len(pts) - 1:
            seg = pts[start:i + 1]
            if len(seg) >= 2:
                out.append(np.round(seg, 2).tolist())
            start = i + 1
    return out


def _chunk(line, n):
    words = line.split(" ")
    out, cur = [], ""
    for w in words:
        while len(w) > n:
            if cur:
                out.append(cur); cur = ""
            out.append(w[:n]); w = w[n:]
        cand = (cur + " " + w) if cur else w
        if len(cand) <= n:
            cur = cand
        else:
            out.append(cur); cur = w
    if cur:
        out.append(cur)
    return out


def _umlaut_dots(pts, cidx, dots, s, coords):
    """Zwei kleine Striche über den Grundbuchstaben der Umlaute."""
    out = []
    n = len(pts)
    for d in dots:
        idx = np.where(cidx == d)[0]
        if len(idx) < 2:
            continue
        # Aufmerksamkeit eilt leicht voraus -> Bereich etwas nach hinten verschieben
        lo, hi = idx.min(), idx.max()
        shift = max(1, (hi - lo) // 4)
        lo, hi = min(n - 1, lo + shift), min(n, hi + shift + 1)
        seg = pts[lo:hi]
        if len(seg) < 2:
            continue
        xc = float(np.median(seg[:, 0]))
        top = float(np.percentile(seg[:, 1], 5))
        is_cap = (top - pts[:, 1].min()) < 3 * s or (np.median(pts[:, 1]) - top) > 22 * s
        gap = 5.5 * s
        yy = top - (5.0 if is_cap else 8.5) * s
        size = 2.0 * s
        for dx in (-gap / 2, gap / 2):
            out.append([[round(xc + dx, 2), round(yy, 2)], [round(xc + dx + size * 0.6, 2), round(yy - size, 2)]])
    return out


_hand = None
_hand_lock = threading.Lock()


def get_hand():
    global _hand
    with _hand_lock:
        if _hand is None:
            _hand = Hand()
    return _hand
