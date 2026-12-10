"""A small, dependency-free PDF writer (pure Python: runs on desktop, in the browser and on Android).

Features: A4 pages, the game's own TrueType fonts embedded (Andika for reading, Fredoka for headings;
both SIL Open Font License), exact text measurement and word wrapping, colours, lines, rounded boxes,
circles and polygons (for charts), compressed page content, page numbers.

Coordinates are in points (1/72 inch) measured from the TOP-LEFT of the page, like the screen.
"""
import os
import struct
import zlib

A4 = (595.28, 841.89)
_K = 0.5523          # Bezier circle constant

# characters outside Windows-1252 are replaced by close equivalents
_REPL = {"–": "-", "—": "-", "‘": "'", "’": "'", "“": '"', "”": '"', "…": "...",
         "→": "->", "←": "<-", "•": "-", "₹": "Rs ", "−": "-", " ": " "}


def _clean(s):
    s = str(s)
    for a, b in _REPL.items():
        s = s.replace(a, b)
    return s.encode("cp1252", "replace").decode("cp1252")


class TTF:
    """Just enough TrueType parsing to embed a font as a simple (WinAnsi) PDF font."""

    def __init__(self, path, name):
        self.name = name
        self.data = open(path, "rb").read()
        d = self.data
        n = struct.unpack(">H", d[4:6])[0]
        self.tables = {}
        for i in range(n):
            tag, _, off, ln = struct.unpack(">4sIII", d[12 + 16 * i:28 + 16 * i])
            self.tables[tag.decode("latin1")] = (off, ln)
        off = self.tables["head"][0]
        self.upm = struct.unpack(">H", d[off + 18:off + 20])[0]
        self.bbox = struct.unpack(">hhhh", d[off + 36:off + 44])
        off = self.tables["hhea"][0]
        self.ascent, self.descent = struct.unpack(">hh", d[off + 4:off + 8])
        n_hm = struct.unpack(">H", d[off + 34:off + 36])[0]
        off = self.tables["hmtx"][0]
        self.adv = [struct.unpack(">H", d[off + 4 * i:off + 4 * i + 2])[0] for i in range(n_hm)]
        self.cap = self.ascent
        if "OS/2" in self.tables:
            o = self.tables["OS/2"][0]
            ver = struct.unpack(">H", d[o:o + 2])[0]
            if ver >= 2:
                self.cap = struct.unpack(">h", d[o + 88:o + 90])[0] or self.ascent
        self.cmap = self._cmap()
        self.widths = {}
        for code in range(32, 256):
            ch = bytes([code]).decode("cp1252", "replace")
            gid = self.cmap.get(ord(ch), 0)
            a = self.adv[min(gid, len(self.adv) - 1)] if self.adv else self.upm // 2
            self.widths[code] = int(round(a * 1000 / self.upm))

    def _cmap(self):
        d = self.data
        off = self.tables["cmap"][0]
        n = struct.unpack(">H", d[off + 2:off + 4])[0]
        sub = None
        for i in range(n):
            pid, eid, so = struct.unpack(">HHI", d[off + 4 + 8 * i:off + 12 + 8 * i])
            if pid == 3 and eid in (1, 10):
                sub = off + so
                break
        out = {}
        if sub is None or struct.unpack(">H", d[sub:sub + 2])[0] != 4:
            return out
        segx2 = struct.unpack(">H", d[sub + 6:sub + 8])[0]
        seg = segx2 // 2
        ends = struct.unpack(f">{seg}H", d[sub + 14:sub + 14 + segx2])
        p = sub + 16 + segx2
        starts = struct.unpack(f">{seg}H", d[p:p + segx2])
        p += segx2
        deltas = struct.unpack(f">{seg}h", d[p:p + segx2])
        p += segx2
        ro_off = p
        ranges = struct.unpack(f">{seg}H", d[p:p + segx2])
        for i in range(seg):
            for c in range(starts[i], min(ends[i], 0x2FFF) + 1):
                if c == 0xFFFF:
                    continue
                if ranges[i] == 0:
                    g = (c + deltas[i]) & 0xFFFF
                else:
                    gp = ro_off + 2 * i + ranges[i] + 2 * (c - starts[i])
                    g = struct.unpack(">H", d[gp:gp + 2])[0]
                    if g:
                        g = (g + deltas[i]) & 0xFFFF
                if g:
                    out[c] = g
        return out

    def width(self, s, size):
        return sum(self.widths.get(b, 500) for b in _clean(s).encode("cp1252", "replace")) * size / 1000.0


class PDF:
    def __init__(self, font_dir, title="Report", author="Cognitive Adventure"):
        self.w, self.h = A4
        self.title, self.author = title, author
        self.fonts = {
            "body": TTF(os.path.join(font_dir, "Andika-Regular.ttf"), "Andika-Regular"),
            "bold": TTF(os.path.join(font_dir, "Andika-Bold.ttf"), "Andika-Bold"),
            "title": TTF(os.path.join(font_dir, "Fredoka-SemiBold.ttf"), "Fredoka-SemiBold"),
        }
        self._fid = {"body": "F1", "bold": "F2", "title": "F3"}
        self.pages = []
        self.cur = None
        self.margin = 42
        self.footer = None

    # ------------------------------------------------------------------ pages
    def add_page(self):
        self.cur = []
        self.pages.append(self.cur)
        return self

    def _op(self, s):
        self.cur.append(s)

    @staticmethod
    def _c(rgb):
        return "%.3f %.3f %.3f" % tuple(max(0, min(255, v)) / 255.0 for v in rgb[:3])

    def _y(self, y):
        return self.h - y

    # ------------------------------------------------------------------ text
    def text_width(self, s, size, font="body"):
        return self.fonts[font].width(s, size)

    def text(self, x, y, s, size=11, font="body", color=(30, 34, 58), align="left"):
        """Draw one line; y is the BASELINE measured from the top of the page."""
        s = _clean(s)
        if align != "left":
            w = self.text_width(s, size, font)
            x -= w if align == "right" else w / 2.0
        esc = s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        enc = esc.encode("cp1252", "replace").decode("latin1")
        self._op(f"BT {self._c(color)} rg /{self._fid[font]} {size:.2f} Tf 1 0 0 1 {x:.2f} {self._y(y):.2f} Tm ({enc}) Tj ET")

    def wrap(self, s, size, width, font="body"):
        out = []
        for para in _clean(s).split("\n"):
            words, line = para.split(" "), ""
            for w in words:
                test = (line + " " + w).strip()
                if self.text_width(test, size, font) <= width or not line:
                    line = test
                else:
                    out.append(line)
                    line = w
            out.append(line)
        return out

    def paragraph(self, x, y, width, s, size=11, font="body", color=(30, 34, 58), leading=1.35, align="left"):
        """Wrapped text starting with its top at y. Returns the y below the paragraph."""
        lh = size * leading
        for ln in self.wrap(s, size, width, font):
            ax = x + (width / 2.0 if align == "center" else (width if align == "right" else 0))
            self.text(ax, y + size, ln, size, font, color, align)
            y += lh
        return y

    def para_height(self, s, size, width, font="body", leading=1.35):
        return len(self.wrap(s, size, width, font)) * size * leading

    # ------------------------------------------------------------------ shapes
    def _path_rrect(self, x, y, w, h, r):
        r = max(0.0, min(r, w / 2.0, h / 2.0))
        X, Y = x, self._y(y + h)           # bottom-left in PDF space
        k = r * _K
        if r <= 0:
            return f"{X:.2f} {Y:.2f} {w:.2f} {h:.2f} re"
        p = [f"{X + r:.2f} {Y:.2f} m", f"{X + w - r:.2f} {Y:.2f} l",
             f"{X + w - r + k:.2f} {Y:.2f} {X + w:.2f} {Y + r - k:.2f} {X + w:.2f} {Y + r:.2f} c",
             f"{X + w:.2f} {Y + h - r:.2f} l",
             f"{X + w:.2f} {Y + h - r + k:.2f} {X + w - r + k:.2f} {Y + h:.2f} {X + w - r:.2f} {Y + h:.2f} c",
             f"{X + r:.2f} {Y + h:.2f} l",
             f"{X + r - k:.2f} {Y + h:.2f} {X:.2f} {Y + h - r + k:.2f} {X:.2f} {Y + h - r:.2f} c",
             f"{X:.2f} {Y + r:.2f} l",
             f"{X:.2f} {Y + r - k:.2f} {X + r - k:.2f} {Y:.2f} {X + r:.2f} {Y:.2f} c", "h"]
        return " ".join(p)

    def _paint(self, path, fill, stroke, width):
        ops = []
        if fill is not None:
            ops.append(f"{self._c(fill)} rg")
        if stroke is not None:
            ops.append(f"{self._c(stroke)} RG {width:.2f} w")
        op = "B" if (fill is not None and stroke is not None) else ("f" if fill is not None else "S")
        self._op(" ".join(ops + [path, op]))

    def rect(self, x, y, w, h, fill=None, stroke=None, radius=0, width=1.0):
        self._paint(self._path_rrect(x, y, w, h, radius), fill, stroke, width)

    def line(self, x1, y1, x2, y2, color=(180, 186, 206), width=1.0):
        self._op(f"{self._c(color)} RG {width:.2f} w 1 J {x1:.2f} {self._y(y1):.2f} m {x2:.2f} {self._y(y2):.2f} l S")

    def polyline(self, pts, color, width=1.5):
        if len(pts) < 2:
            return
        p = " ".join(f"{x:.2f} {self._y(y):.2f} {'m' if i == 0 else 'l'}" for i, (x, y) in enumerate(pts))
        self._op(f"{self._c(color)} RG {width:.2f} w 1 J 1 j {p} S")

    def polygon(self, pts, fill=None, stroke=None, width=1.0):
        if len(pts) < 3:
            return
        p = " ".join(f"{x:.2f} {self._y(y):.2f} {'m' if i == 0 else 'l'}" for i, (x, y) in enumerate(pts)) + " h"
        self._paint(p, fill, stroke, width)

    def circle(self, cx, cy, r, fill=None, stroke=None, width=1.0):
        X, Y, k = cx, self._y(cy), r * _K
        p = (f"{X + r:.2f} {Y:.2f} m {X + r:.2f} {Y + k:.2f} {X + k:.2f} {Y + r:.2f} {X:.2f} {Y + r:.2f} c "
             f"{X - k:.2f} {Y + r:.2f} {X - r:.2f} {Y + k:.2f} {X - r:.2f} {Y:.2f} c "
             f"{X - r:.2f} {Y - k:.2f} {X - k:.2f} {Y - r:.2f} {X:.2f} {Y - r:.2f} c "
             f"{X + k:.2f} {Y - r:.2f} {X + r:.2f} {Y - k:.2f} {X + r:.2f} {Y:.2f} c h")
        self._paint(p, fill, stroke, width)

    def star(self, cx, cy, r, fill, stroke=None):
        import math
        pts = []
        for i in range(10):
            rr = r if i % 2 == 0 else r * 0.45
            a = -math.pi / 2 + i * math.pi / 5
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        self.polygon(pts, fill, stroke, 0.6)

    # ------------------------------------------------------------------ output
    def _font_objects(self, add):
        refs = {}
        for key, f in self.fonts.items():
            data = zlib.compress(f.data, 9)
            ff = add(f"<< /Length {len(data)} /Length1 {len(f.data)} /Filter /FlateDecode >>", data)
            s = 1000.0 / f.upm
            bbox = " ".join(str(int(v * s)) for v in f.bbox)
            desc = add(f"<< /Type /FontDescriptor /FontName /{f.name} /Flags 32 /FontBBox [{bbox}] /ItalicAngle 0 "
                       f"/Ascent {int(f.ascent * s)} /Descent {int(f.descent * s)} /CapHeight {int(f.cap * s)} "
                       f"/StemV 80 /FontFile2 {ff} 0 R >>")
            widths = " ".join(str(f.widths[c]) for c in range(32, 256))
            refs[key] = add(f"<< /Type /Font /Subtype /TrueType /BaseFont /{f.name} /FirstChar 32 /LastChar 255 "
                            f"/Widths [{widths}] /Encoding /WinAnsiEncoding /FontDescriptor {desc} 0 R >>")
        return refs

    def output(self):
        objs = []

        def add(dict_text, stream=None):
            objs.append((dict_text, stream))
            return len(objs)

        def esc(s):
            return _clean(s).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

        catalog = add(None)
        pages_obj = add(None)
        frefs = self._font_objects(add)
        res = "<< /Font << " + " ".join(f"/{self._fid[k]} {v} 0 R" for k, v in frefs.items()) + " >> >>"
        kids = []
        for i, ops in enumerate(self.pages):
            if self.footer:
                self.cur = ops
                self.footer(self, i + 1, len(self.pages))
            content = zlib.compress("\n".join(ops).encode("latin1", "replace"), 6)
            cobj = add(f"<< /Length {len(content)} /Filter /FlateDecode >>", content)
            kids.append(add(f"<< /Type /Page /Parent {pages_obj} 0 R /MediaBox [0 0 {self.w:.2f} {self.h:.2f}] "
                            f"/Resources {res} /Contents {cobj} 0 R >>"))
        objs[pages_obj - 1] = (f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>", None)
        objs[catalog - 1] = (f"<< /Type /Catalog /Pages {pages_obj} 0 R >>", None)
        info = add(f"<< /Title ({esc(self.title)}) /Author ({esc(self.author)}) /Creator (Cognitive Adventure) >>")
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for i, (d, stream) in enumerate(objs):
            offsets.append(len(out))
            out += f"{i + 1} 0 obj\n{d}\n".encode("cp1252", "replace")
            if stream is not None:
                out += b"stream\n" + stream + b"\nendstream\n"
            out += b"endobj\n"
        xref = len(out)
        out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("latin1")
        for o in offsets:
            out += f"{o:010d} 00000 n \n".encode("latin1")
        out += (f"trailer\n<< /Size {len(objs) + 1} /Root {catalog} 0 R /Info {info} 0 R >>\n"
                f"startxref\n{xref}\n%%EOF\n").encode("latin1")
        return bytes(out)
