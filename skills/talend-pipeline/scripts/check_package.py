#!/usr/bin/env python3
"""Controllo statico di un pacchetto Talend (NON sostituisce import/esecuzione nello Studio)."""
import re, sys, zipfile
import xml.dom.minidom as md

ID_RE = re.compile(r'["#](_[A-Za-z0-9_-]{22})(?=["\s/>])')
SECRET_RE = re.compile(r'(password|passwd|secret|token|api[_-]?key)"?\s*(=|value=)\s*"[^"]{3,}', re.I)


def main(path, ref=None):
    z = zipfile.ZipFile(path)
    names = z.namelist()
    errs, warns = [], []
    stems = {}
    for n in names:
        m = re.match(r"(.*)\.(item|properties)$", n)
        if m:
            stems.setdefault(m.group(1), set()).add(m.group(2))
    for s, ex in stems.items():
        if ex != {"item", "properties"}:
            errs.append(f"coppia incompleta: {s}")
    seen = {}
    for n in names:
        if not n.endswith((".item", ".properties")):
            continue
        t = z.read(n).decode("utf-8", "replace")
        try:
            md.parseString(t.encode("utf-8"))
        except Exception as e:
            errs.append(f"XML non valido {n}: {e}")
        if SECRET_RE.search(t):
            warns.append(f"possibile segreto in {n}")
        if n.endswith(".properties"):
            for i in set(ID_RE.findall(t)):
                if i in seen and seen[i] != n:
                    errs.append(f"id duplicato {i} in {n} e {seen[i]}")
                seen[i] = n
        for href in re.findall(r'href="([^"#]+)#', t):
            if not any(x.endswith(href.split("/")[-1]) for x in names):
                errs.append(f"riferimento non risolto {href} in {n}")
    if ref:
        rz = zipfile.ZipFile(ref)
        rids = set()
        for n in rz.namelist():
            if n.endswith((".item", ".properties")):
                rids |= set(ID_RE.findall(rz.read(n).decode("utf-8", "replace")))
        for n in names:
            if n.endswith((".item", ".properties")):
                common = rids & set(ID_RE.findall(z.read(n).decode("utf-8", "replace")))
                if common:
                    warns.append(f"{n}: {len(common)} id uguali al riferimento")
    for w in warns: print("WARN", w)
    for e in errs: print("ERR ", e)
    print("OK (statico)" if not errs else f"{len(errs)} errori")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("uso: check_package.py nuovo.zip [riferimento.zip]")
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
