"""JuleText – Handschrift in PDFs einfügen.

Start:  .venv/bin/python app.py   ->  http://127.0.0.1:5055
"""
import io
import os
import threading
import uuid
import warnings

warnings.filterwarnings("ignore")

import pymupdf as fitz
from flask import Flask, jsonify, request, send_file, send_from_directory, abort

import handwriting as hw
import pdf_textfix

BASE = os.path.dirname(os.path.abspath(__file__))
UPLOADS = os.path.join(BASE, "uploads")
os.makedirs(UPLOADS, exist_ok=True)
for _f in os.listdir(UPLOADS):  # alte Uploads (> 1 Tag) aufräumen
    _p = os.path.join(UPLOADS, _f)
    if os.path.getmtime(_p) < __import__("time").time() - 86400:
        os.remove(_p)

app = Flask(__name__, static_folder=os.path.join(BASE, "static"), static_url_path="/static")
app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024

_preview_cache = {}
_preview_lock = threading.Lock()


def _pdf_path(doc_id):
    if not all(c in "0123456789abcdef" for c in doc_id):
        abort(400)
    p = os.path.join(UPLOADS, doc_id + ".pdf")
    if not os.path.exists(p):
        abort(404)
    return p


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.post("/api/upload")
def upload():
    f = request.files.get("file")
    if not f:
        return jsonify(error="Keine Datei"), 400
    data = f.read()
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception:
        return jsonify(error="Das ist keine lesbare PDF-Datei."), 400
    # kaputte Text-Zuordnungen reparieren, damit Kopieren richtigen Text liefert
    try:
        repaired = pdf_textfix.repair(doc)
    except Exception:  # noqa: BLE001
        app.logger.exception("text repair failed")
        repaired = 0
    if repaired:
        data = doc.tobytes(garbage=1, deflate=True)
    doc_id = uuid.uuid4().hex
    with open(os.path.join(UPLOADS, doc_id + ".pdf"), "wb") as out:
        out.write(data)
    pages = [{"w": p.rect.width, "h": p.rect.height} for p in doc]
    return jsonify(id=doc_id, name=f.filename, pages=pages, repaired=repaired)


@app.get("/api/pdf/<doc_id>")
def get_pdf(doc_id):
    return send_file(_pdf_path(doc_id), mimetype="application/pdf")


@app.post("/api/generate")
def generate():
    d = request.get_json(force=True)
    text = d.get("text", "")
    box = d["box"]  # [x, y, w, h] in PDF-Punkten
    try:
        res = hw.get_hand().layout(
            text,
            (float(box[0]), float(box[1]), float(box[2]), float(box[3])),
            style=int(d.get("style", 11)),
            bias=float(d.get("bias", 0.9)),
            line_height=float(d.get("line_height", 22)),
            autofit=bool(d.get("autofit", True)),
            natural=float(d.get("natural", 0.5)),
            spacing=float(d.get("spacing", 1.0)),
        )
    except Exception as e:  # noqa: BLE001
        app.logger.exception("generate failed")
        return jsonify(error=str(e)), 500
    return jsonify(res)


@app.get("/api/style_preview/<int:style>")
def style_preview(style):
    if not 0 <= style <= 12:
        abort(404)
    with _preview_lock:
        if style not in _preview_cache:
            r = hw.get_hand().layout("Liebe Grüße, Jule", (0, 0, 400, 40), style=style,
                                     bias=1.0, line_height=34, autofit=False)
            _preview_cache[style] = r["strokes"]
    return jsonify(strokes=_preview_cache[style])


@app.post("/api/export")
def export():
    d = request.get_json(force=True)
    doc = fitz.open(_pdf_path(d["id"]))
    for item in d.get("items", []):
        page = doc[int(item["page"])]
        color = tuple(int(item.get("color", "#1a2a7a")[i:i + 2], 16) / 255 for i in (1, 3, 5))
        width = float(item.get("width", 0.9))
        m = page.derotation_matrix  # sichtbare Koordinaten -> PDF-intern (gedrehte Seiten)
        shape = page.new_shape()
        for stroke in item.get("strokes", []):
            pts = [fitz.Point(x, y) * m for x, y in stroke]
            if len(pts) >= 2:
                shape.draw_polyline(pts)
        shape.finish(color=color, width=width, lineCap=1, lineJoin=1, closePath=False)
        shape.commit()
    buf = io.BytesIO()
    doc.save(buf, garbage=3, deflate=True)
    buf.seek(0)
    name = os.path.splitext(d.get("name") or "dokument.pdf")[0] + "_handschrift.pdf"
    return send_file(buf, mimetype="application/pdf", as_attachment=True, download_name=name)


def _warmup():
    hw.get_hand().char_width(11)


if __name__ == "__main__":
    port = int(os.environ.get("JULETEXT_PORT", "5055"))
    threading.Thread(target=_warmup, daemon=True).start()
    print(f"\n  JuleText läuft:  http://127.0.0.1:{port}   (Beenden mit Strg+C)\n")
    app.run(host="127.0.0.1", port=port, threaded=True)
