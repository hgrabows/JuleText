"""Repariert kaputte Text-Zuordnungen (ToUnicode) in PDFs.

Manche PDFs (z. B. aus iOS/Quartz) betten Schrift-Teilmengen ein, deren ToUnicode-Tabelle
falsch ist: Beim Kopieren kommt "0LJUDQWV" statt "Migrants". Die Glyphen-Umrisse selbst
sind aber original. Wir vergleichen jeden Umriss mit der installierten Systemschrift und
schreiben eine korrekte ToUnicode-Tabelle.
"""
import glob
import io
import os
import re

import pymupdf as fitz
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTCollection, TTFont

FONT_DIRS = [
    # macOS
    "/System/Library/Fonts/Supplemental", "/System/Library/Fonts", "/Library/Fonts",
    os.path.expanduser("~/Library/Fonts"),
    # Windows
    os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"),
    os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"),
    # Linux
    "/usr/share/fonts", "/usr/local/share/fonts", os.path.expanduser("~/.local/share/fonts"),
    os.path.expanduser("~/.fonts"),
]

# PostScript-Name (ohne Subset-Präfix) -> Datei; wird beim ersten Gebrauch aufgebaut
_font_files = None
_glyph_maps = {}


def _index_fonts():
    global _font_files
    _font_files = {}
    for d in FONT_DIRS:
        if not d or not os.path.isdir(d):
            continue
        paths = {os.path.realpath(p) for ext in ("ttf", "ttc", "otf", "TTF", "TTC", "OTF")
                 for p in glob.glob(os.path.join(d, "**", "*." + ext), recursive=True)}
        for path in sorted(paths):
            try:
                if path.lower().endswith(".ttc"):
                    fonts_list = TTCollection(path, lazy=True).fonts
                else:
                    fonts_list = [TTFont(path, lazy=True)]
                for i, f in enumerate(fonts_list):
                    ps = f["name"].getDebugName(6)
                    if ps and ps not in _font_files:
                        _font_files[ps] = (path, i)
            except Exception:
                continue


def _outline(glyphset, name):
    pen = DecomposingRecordingPen(glyphset)
    glyphset[name].draw(pen)
    return pen.value


def _outline_key(glyphset, name):
    v = _outline(glyphset, name)
    if not v:
        return None
    return repr([(op, tuple((round(x), round(y)) for x, y in args)) for op, args in v])


def _sig_pts(v):
    sig = tuple((op, len(args)) for op, args in v)
    pts = [c for _, args in v for p in args for c in p]
    return sig, pts


def _fuzzy(sysmap, glyphset, name, tol=12.0):
    """Ähnlichster Umriss mit gleicher Struktur (für leicht abweichende Schriftversionen)."""
    v = _outline(glyphset, name)
    if not v:
        return None
    sig, pts = _sig_pts(v)
    best, bd = None, tol
    for cpts, ch in sysmap["__fuzzy__"].get(sig, ()):
        d = sum(abs(a - b) for a, b in zip(pts, cpts)) / max(1, len(pts))
        if d < bd:
            best, bd = ch, d
    return best


def _system_map(psname):
    """Umriss -> Unicode-Zeichen für eine installierte Schrift."""
    if psname in _glyph_maps:
        return _glyph_maps[psname]
    if _font_files is None:
        _index_fonts()
    m = None
    if psname in _font_files:
        path, num = _font_files[psname]
        f = TTFont(path, fontNumber=num)
        gs = f.getGlyphSet()
        cmap = f.getBestCmap()
        m = {}
        fuzzy = {}
        for cp, gname in sorted(cmap.items()):  # niedrigster Codepunkt gewinnt
            if cp < 32 or 0xE000 <= cp <= 0xF8FF:
                continue
            try:
                v = _outline(gs, gname)
            except Exception:
                continue
            if not v:
                continue
            k = repr([(op, tuple((round(x), round(y)) for x, y in args)) for op, args in v])
            if k not in m:
                m[k] = chr(cp)
                sig, pts = _sig_pts(v)
                fuzzy.setdefault(sig, []).append((pts, chr(cp)))
        m["__fuzzy__"] = fuzzy
        m["__upm__"] = f["head"].unitsPerEm
        m["__space__"] = {f["hmtx"][cmap[32]][0]} if 32 in cmap else set()
    _glyph_maps[psname] = m
    return m


def _parse_tounicode(data):
    """Minimaler CMap-Parser (bfchar/bfrange) -> {code: str}."""
    out = {}
    txt = data.decode("latin-1")
    for block in re.findall(r"beginbfchar(.*?)endbfchar", txt, re.S):
        for src, dst in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]*)>", block):
            out[int(src, 16)] = _hex_to_str(dst)
    for block in re.findall(r"beginbfrange(.*?)endbfrange", txt, re.S):
        for a, b, dst in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", block):
            base = int(dst, 16)
            for i, code in enumerate(range(int(a, 16), int(b, 16) + 1)):
                out[code] = chr(base + i)
    return out


def _hex_to_str(h):
    try:
        return bytes.fromhex(h).decode("utf-16-be")
    except Exception:
        return ""


def _build_cmap(mapping, two_byte=False):
    fmt = "{:04X}" if two_byte else "{:02X}"
    lines = ["/CIDInit /ProcSet findresource begin", "12 dict begin", "begincmap",
             "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def",
             "/CMapName /Adobe-Identity-UCS def", "/CMapType 2 def",
             "1 begincodespacerange", "<0000> <FFFF>" if two_byte else "<00> <FF>", "endcodespacerange"]
    items = sorted(mapping.items())
    for k in range(0, len(items), 100):
        chunk = items[k:k + 100]
        lines.append(f"{len(chunk)} beginbfchar")
        for code, s in chunk:
            lines.append(f"<{fmt.format(code)}> <{s.encode('utf-16-be').hex().upper()}>")
        lines.append("endbfchar")
    lines += ["endcmap", "CMapName currentdict /CMap defineresource pop", "end", "end"]
    return "\n".join(lines).encode("ascii")


def repair(doc):
    """Repariert alle betroffenen Schriften im Dokument. Gibt Anzahl korrigierter Zeichen zurück."""
    fixed = 0
    seen = set()
    for page in doc:
        for f in page.get_fonts(full=True):
            xref, ext, ftype, basefont = f[0], f[1], f[2], f[3]
            if xref in seen or ext != "ttf" or ftype not in ("TrueType", "Type0"):
                continue
            seen.add(xref)
            try:
                if ftype == "Type0":
                    fixed += _repair_cidfont(doc, xref, basefont)
                else:
                    fixed += _repair_font(doc, xref, basefont)
            except Exception:
                continue
    return fixed


def _repair_font(doc, xref, basefont):
    ps = basefont.split("+", 1)[-1]
    sysmap = _system_map(ps)
    if not sysmap:
        return 0
    tu = doc.xref_get_key(xref, "ToUnicode")
    if tu[0] != "xref":
        return 0
    tu_xref = int(tu[1].split()[0])
    old = _parse_tounicode(doc.xref_stream(tu_xref))
    _, _, _, buf = doc.extract_font(xref)
    if not buf:
        return 0
    sub = TTFont(io.BytesIO(buf))
    if sub["head"].unitsPerEm != sysmap["__upm__"]:
        return 0
    gs = sub.getGlyphSet()
    code2glyph = {}
    for t in sub["cmap"].tables:
        if t.platformID == 1 or (t.platformID == 3 and t.platEncID == 0):
            for code, g in t.cmap.items():
                code2glyph.setdefault(code & 0xFF, g)
    new = dict(old)
    changed = 0
    for code, g in code2glyph.items():
        try:
            k = _outline_key(gs, g)
        except Exception:
            continue
        if k is None:
            # leerer Glyph: Leerzeichen, wenn Breite passt
            ch = " " if sub["hmtx"][g][0] in sysmap["__space__"] else None
        else:
            ch = sysmap.get(k) or _fuzzy(sysmap, gs, g)
        if ch and old.get(code) != ch:
            new[code] = ch
            changed += 1
    if changed:
        doc.update_stream(tu_xref, _build_cmap(new))
    return changed


def _repair_cidfont(doc, xref, basefont):
    """Type0/Identity-H: Code = CID = Glyphnummer (bei CIDToGIDMap /Identity)."""
    ps = basefont.split("+", 1)[-1]
    sysmap = _system_map(ps)
    if not sysmap or doc.xref_get_key(xref, "Encoding")[1] != "/Identity-H":
        return 0
    desc = doc.xref_get_key(xref, "DescendantFonts")
    m = re.search(r"(\d+) 0 R", desc[1])
    if not m:
        return 0
    c2g = doc.xref_get_key(int(m.group(1)), "CIDToGIDMap")
    if c2g[0] not in ("null", "name") or (c2g[0] == "name" and c2g[1] != "/Identity"):
        return 0
    _, _, _, buf = doc.extract_font(xref)
    if not buf:
        return 0
    sub = TTFont(io.BytesIO(buf))
    if sub["head"].unitsPerEm != sysmap["__upm__"]:
        return 0
    tu = doc.xref_get_key(xref, "ToUnicode")
    old = _parse_tounicode(doc.xref_stream(int(tu[1].split()[0]))) if tu[0] == "xref" else {}
    gs = sub.getGlyphSet()
    order = sub.getGlyphOrder()
    # 1. Wahl: die Unicode-Tabelle der eingebetteten Schrift selbst (Glyph -> Codepunkt)
    own = {}
    for t in sub["cmap"].tables if "cmap" in sub else []:
        if t.isUnicode():
            for cp, g in sorted(t.cmap.items()):
                if cp >= 32 and not 0xE000 <= cp <= 0xF8FF:
                    own.setdefault(g, chr(cp))
    new = dict(old)
    changed = 0
    for gid, gname in enumerate(order):
        if gid == 0:
            continue
        if gname in own:
            ch = own[gname]
            if old.get(gid) != ch:
                new[gid] = ch
                changed += 1
            continue
        try:
            k = _outline_key(gs, gname)
        except Exception:
            continue
        if k is None:
            ch = " " if (gname in ("space", "uni00A0", "nbspace") or gid == 3) else None
        else:
            ch = sysmap.get(k) or _fuzzy(sysmap, gs, gname)
        if ch and old.get(gid) != ch:
            new[gid] = ch
            changed += 1
    if not changed:
        return 0
    data = _build_cmap(new, two_byte=True)
    if tu[0] == "xref":
        doc.update_stream(int(tu[1].split()[0]), data)
    else:
        nx = doc.get_new_xref()
        doc.update_object(nx, "<<>>")
        doc.update_stream(nx, data)
        doc.xref_set_key(xref, "ToUnicode", f"{nx} 0 R")
    return changed
