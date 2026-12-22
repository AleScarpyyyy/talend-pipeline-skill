#!/usr/bin/env python3
"""Tidies the drawing of a Talend Job and adds zone notes ("CONNECTION ZONE", ...).

Only component coordinates and notes change: logic, schemas and links stay identical.
Always writes a new file; the original is never touched.
"""
import argparse, os, re, sys, zipfile
from xml.sax.saxutils import escape, quoteattr
import talend_item as T

GRID = 32
COL, ROW = 6 * GRID, 4 * GRID      # distance between columns and rows
LEFT, TOP = 4 * GRID, GRID         # canvas margins
HEAD_H, HEAD_GAP = 2 * GRID, 2 * GRID
BAND_GAP = 2 * GRID
PER_ROW = 6                        # isolated components per row
ISOLATED = "ISOLATED"
ITALIAN = dict(CONNECTION="CONNESSIONE", INPUT="INPUT", TRANSFORM="TRASFORMAZIONE", FILTER="FILTRO",
               OUTPUT="OUTPUT", CONTROL="CONTROLLO", CLOSING="CHIUSURA", ISOLATED="COMPONENTI ISOLATI")


def title(zone, lang="en"):
    if lang == "it":
        return "ZONA " + ITALIAN[zone]
    return "ISOLATED COMPONENTS" if zone == ISOLATED else zone + " ZONE"


TITLES = {title(z, lang): z for z in ITALIAN for lang in ("en", "it")}
ZONE_NOTE = re.compile('text="(' + "|".join(TITLES) + ')("|&#)')


def _bands(job):
    """Groups subjobs into horizontal bands. A single-component subjob triggered by another
    subjob sits on the same band, to the right; the others get a band of their own."""
    groups = T.subjobs(job)
    owner = {n.id: i for i, g in enumerate(groups) for n in g}
    trig = [l for l in job.links if l.kind in T.TRIGGERS and l.source in owner and l.target in owner
            and owner[l.source] != owner[l.target]]
    host = {}
    for l in trig:
        s, t = owner[l.source], owner[l.target]
        if len(groups[t]) == 1 and t not in host:
            r = s
            while r in host and r != t:
                r = host[r]
            if r != t:
                host[t] = s

    def root(i):
        while i in host:
            i = host[i]
        return i
    bands = {}
    for i in range(len(groups)):
        bands.setdefault(root(i), []).append(i)

    # Order: tPrejob, then subjobs following their triggers, finally tPostjob.
    def rank(r):
        types = {n.type for i in bands[r] for n in groups[i]}
        return 0 if "tPrejob" in types else 2 if "tPostjob" in types else 1
    pending = sorted(bands, key=lambda r: (rank(r), min(n.y for n in groups[r]), min(n.x for n in groups[r])))
    before = {r: {root(owner[l.source]) for l in trig if root(owner[l.target]) == r} - {r} for r in bands}
    order = []
    while pending:
        r = next((p for p in pending if rank(p) == rank(pending[0]) and before[p] <= set(order)), pending[0])
        pending.remove(r)
        order.append(r)
    return [(r, bands[r]) for r in order], groups, host, trig, owner


def _depths(nodes, links):
    """Logical column = longest path from the source (bounded in case of cycles)."""
    d = {n.id: 0 for n in nodes}
    for _ in nodes:
        moved = False
        for l in links:
            if d[l.target] < d[l.source] + 1 <= len(nodes):
                d[l.target], moved = d[l.source] + 1, True
        if not moved:
            break
    return d


def _rows(nodes, links, depth, lookup_ids):
    """The main flow stays on the first row; lookups, rejects and branches go below."""
    by_id = {n.id: n for n in nodes}
    out = {n.id: [] for n in nodes}
    for l in links:
        out[l.source].append(l)
    reach = {}

    def length(i, seen=()):
        if i not in reach:
            reach[i] = 1 + max([length(l.target, seen + (i,)) for l in out[i]
                                if l.target not in seen + (i,)] or [0])
        return reach[i]

    def key(l):
        minor = l.kind in T.REJECTS or bool(re.search("rej|scart|err|dup", l.label, re.I))
        return (minor, by_id[l.target].zone == "CONTROL", -length(l.target), by_id[l.target].y)
    row, last = {}, [-1]

    def walk(i, r):
        row[i] = r
        for l in sorted(out[i], key=key):
            if l.target not in row:
                same = r not in {row[k] for k in row if depth[k] > depth[i]}
                if not same:
                    last[0] += 1
                walk(l.target, r if same else last[0])
    has_in = {l.target for l in links}
    # Among several sources, lookups come last; the main one is the topmost in the original drawing.
    starts = sorted((n for n in nodes if n.id not in has_in),
                    key=lambda n: (n.id in lookup_ids, n.y, n.x))
    for n in starts + nodes:
        if n.id not in row:
            last[0] += 1
            walk(n.id, last[0])
    return row


def compute(job, lookup_ids=(), lang="en"):
    """Returns ({id: (x, y)}, [(x, y, w, h, text)])."""
    order, groups, host, trig, owner = _bands(job)
    pos, notes, top = {}, [], TOP
    linked = {i for l in job.links for i in (l.source, l.target)}
    alone = [r for r, m in order if len(m) == 1 and len(groups[r]) == 1 and groups[r][0].id not in linked]
    if len(alone) < 2:
        alone = []
    for r, members in order:
        if r in alone:
            continue
        main = groups[r]
        ids = {n.id for n in main}
        links = [l for l in job.links if l.kind not in T.TRIGGERS and l.source in ids and l.target in ids]
        depth = _depths(main, links)
        row = _rows(main, links, depth, lookup_ids)
        # A column holds a single zone: components at the same depth are split into sub-columns.
        cells = {n.id: (depth[n.id], T.ZONE_ORDER.index(n.zone)) for n in main}
        level = {r: 0}
        todo = [i for i in members if i != r]
        while todo:
            i = next(i for i in todo if host[i] in level)
            todo.remove(i)
            level[i] = level[host[i]] + 1
            n = groups[i][0]
            cells[n.id] = (len(job.nodes) + level[i], T.ZONE_ORDER.index(n.zone))
            src = next(l.source for l in trig if owner[l.target] == i and owner[l.source] == host[i])
            taken = {row[k] for k in row if cells[k][0] >= len(job.nodes) + level[i] and k != n.id}
            want = row[src] if host[i] != r else 0
            while want in taken:
                want += 1
            row[n.id] = want
        cols = {c: k for k, c in enumerate(sorted(set(cells.values())))}
        base = top + HEAD_H + HEAD_GAP
        for i, c in cells.items():
            pos[i] = (LEFT + cols[c] * COL, base + row[i] * ROW)
        # One note for each run of adjacent columns in the same zone.
        runs = []
        for c, k in cols.items():
            zone = T.ZONE_ORDER[c[1]]
            if runs and runs[-1][0] == zone:
                runs[-1][2] = k
            else:
                runs.append([zone, k, k])
        by_col = {}
        for n in job.nodes:
            if n.id in cells:
                by_col.setdefault(cols[cells[n.id]], []).append(n)
        for zone, a, b in runs:
            fam = []
            for k in range(a, b + 1):
                for n in by_col[k]:
                    f = T.family_of(n.type)
                    if f and f not in fam:
                        fam.append(f)
            text = title(zone, lang) + ("\r\n" + ", ".join(fam) if fam else "")
            notes.append((LEFT + a * COL - 2 * GRID, top, (b - a + 1) * COL - GRID, HEAD_H, text))
        top = base + (max(row.values()) + 1) * ROW + BAND_GAP - GRID
        top -= top % GRID
    if alone:
        base = top + HEAD_H + HEAD_GAP
        for k, r in enumerate(alone):
            pos[groups[r][0].id] = (LEFT + k % PER_ROW * COL, base + k // PER_ROW * ROW)
        notes.append((LEFT - 2 * GRID, top, min(len(alone), PER_ROW) * COL - GRID, HEAD_H,
                      title(ISOLATED, lang) + ("\r\nda collegare o eliminare" if lang == "it" else "\r\nconnect or remove")))
    return pos, notes


def lookups(data):
    """Sources linked as lookups: lineStyle 8 on the FLOW link."""
    root = T.ET.fromstring(data)
    return {c.get("source") for c in root if T.local(c.tag) == "connection" and c.get("lineStyle") == "8"}


def apply(data, name="job", lang="en"):
    """Returns (new bytes, job, positions, notes)."""
    job = T.parse(data, name)
    if not job.nodes:
        return data, job, {}, []
    pos, notes = compute(job, lookups(data), lang)
    text = data.decode("utf-8")
    nl = "\r\n" if "\r\n" in text else "\n"
    it = iter(job.nodes)

    def move(m):
        x, y = pos[next(it).id]
        tag = re.sub(r'\bposX="-?\d+"', f'posX="{x}"', m.group(0))
        return re.sub(r'\bposY="-?\d+"', f'posY="{y}"', tag)
    text = re.sub(r"<node\s[^>]*>", move, text)

    # Zone notes from a previous run are regenerated; user notes are kept at the bottom.
    bottom = max(y for _, y in pos.values()) + ROW + GRID
    shift = [bottom]

    def note(m):
        head = re.match(r"<note\s[^>]*>", m.group(1)).group(0)
        if ZONE_NOTE.search(head):
            return ""
        h = re.search(r'sizeHeight="(\d+)"', head)
        new = re.sub(r'\bposX="-?\d+"', f'posX="{LEFT - 2 * GRID}"', head)
        new = re.sub(r'\bposY="-?\d+"', f'posY="{shift[0]}"', new)
        shift[0] += (int(h.group(1)) if h else 64) + GRID
        shift[0] += -shift[0] % GRID
        return m.group(0).replace(head, new)
    text = re.sub(r"[ \t]*(<note\s[^>]*/>|<note\s[^>]*[^/]>.*?</note>)\r?\n?", note, text, flags=re.S)

    # Same line-break encoding the Studio uses.
    attr = lambda t: quoteattr(t).replace("&#13;", "&#xD;").replace("&#10;", "&#xA;")
    block = "".join(f'  <note opaque="true" posX="{x}" posY="{y}" sizeHeight="{h}" sizeWidth="{w}" '
                    f'text={attr(t)}/>{nl}' for x, y, w, h, t in notes)
    # Element order in the file: node, connection, note, subjob.
    at = re.search(r"[ \t]*<(note|subjob)[\s>]", text) or re.search(r"[ \t]*</\w+:ProcessType>", text)
    text = text[:at.start()] + block + text[at.start():]
    out = text.encode("utf-8")
    verify(data, out)
    return out, job, pos, notes


def verify(old, new):
    """Refuses to save if anything other than coordinates and notes changed."""
    def core(b):
        root = T.ET.fromstring(b)
        for c in list(root):
            if T.local(c.tag) == "note":
                root.remove(c)
            elif T.local(c.tag) == "node":
                c.attrib.pop("posX", None)
                c.attrib.pop("posY", None)
        for e in root.iter():
            e.tail = None
            e.text = (e.text or "").strip()
        return T.ET.tostring(root)
    if core(old) != core(new):
        raise RuntimeError("the layout would have changed the Job logic: operation cancelled")


COLORS = {"CONNECTION": "#d6e4f0", "INPUT": "#d9ead3", "TRANSFORM": "#fff2cc", "FILTER": "#fce5cd",
          "OUTPUT": "#d9d2e9", "CONTROL": "#eeeeee", "CLOSING": "#f4cccc"}


def svg(job, pos, notes):
    w = max([x + 200 for x, _ in pos.values()] + [x + w for x, _, w, _, _ in notes])
    h = max(y for _, y in pos.values()) + 90
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" font-family="Segoe UI,Arial,sans-serif">',
         '<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">'
         '<path d="M0,0L8,4L0,8z" fill="#555"/></marker></defs><rect width="100%" height="100%" fill="#fff"/>']
    for x, y, nw, nh, t in notes:
        a, _, b = t.partition("\r\n")
        color = COLORS.get(TITLES[a], "#fff")
        o.append(f'<rect x="{x}" y="{y}" width="{nw}" height="{nh}" fill="{color}" stroke="#999"/>'
                 f'<text x="{x + nw / 2}" y="{y + 27}" text-anchor="middle" font-size="12" font-weight="bold">{escape(a)}</text>'
                 f'<text x="{x + nw / 2}" y="{y + 46}" text-anchor="middle" font-size="11">{escape(b)}</text>')
    for l in job.links:
        if l.source in pos and l.target in pos:
            (x1, y1), (x2, y2) = pos[l.source], pos[l.target]
            down = x2 <= x1
            p = (x1 + 16, y1 + 50, x2 + 16, y2 - 4) if down else (x1 + 34, y1 + 16, x2 - 4, y2 + 16)
            dash = ' stroke-dasharray="5 4"' if l.kind in T.TRIGGERS else ""
            o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#555" marker-end="url(#a)"%s/>' % (*p, dash))
            o.append(f'<text x="{(p[0] + p[2]) / 2}" y="{(p[1] + p[3]) / 2 - 5}" text-anchor="middle" font-size="10" '
                     f'fill="#555">{escape(l.label)}</text>')
    for n in job.nodes:
        x, y = pos[n.id]
        o.append(f'<rect x="{x}" y="{y}" width="32" height="32" rx="5" fill="{COLORS[n.zone]}" stroke="#333"/>'
                 f'<text x="{x + 16}" y="{y + 46}" text-anchor="middle" font-size="10">{escape(n.label or n.id)}</text>')
    return "\n".join(o + ["</svg>"])


def main():
    T.utf8_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help=".item file or ZIP exported from the Studio")
    ap.add_argument("--out", required=True, help="file to create (same type as the source)")
    ap.add_argument("--job", help="only process the Job with this name")
    ap.add_argument("--svg", metavar="FOLDER", help="also save an SVG preview of each Job")
    ap.add_argument("--lang", choices=("en", "it"), default="en", help="language of the zone notes (default: en)")
    a = ap.parse_args()
    if os.path.isdir(a.source):
        sys.exit("pass an .item file or a ZIP: workspace folders must not be edited directly")
    if os.path.abspath(a.source) == os.path.abspath(a.out):
        sys.exit("--out must differ from the source")
    done, previews = {}, set()
    for path, data in T.load(a.source):
        name = T.job_name(path)
        if a.job and name != a.job:
            continue
        new, job, pos, notes = apply(data, name, a.lang)
        if not pos:
            continue
        done[path] = new
        print(f"{path}: {len(pos)} components, {len(notes)} zones")
        if a.svg:
            os.makedirs(a.svg, exist_ok=True)
            dest, k = os.path.join(a.svg, name + ".svg"), 2
            while dest in previews:
                dest, k = os.path.join(a.svg, f"{name}_{k}.svg"), k + 1
            previews.add(dest)
            with open(dest, "w", encoding="utf-8") as h:
                h.write(svg(job, pos, notes))
    if not done:
        sys.exit("no Job with components found")
    if zipfile.is_zipfile(a.source):
        with zipfile.ZipFile(a.source) as zi, zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as zo:
            for i in zi.infolist():
                zo.writestr(i, done.get(i.filename, zi.read(i.filename)))
    else:
        with open(a.out, "wb") as h:
            h.write(next(iter(done.values())))


if __name__ == "__main__":
    main()
