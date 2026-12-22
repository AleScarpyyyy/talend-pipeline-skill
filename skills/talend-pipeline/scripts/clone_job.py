#!/usr/bin/env python3
"""Clona un Job Talend da uno ZIP di Export Items: rinomina e rigenera gli id.

ASSUNZIONI (da confermare sul primo export reale):
- file del Job: <path>/<NOME>_<versione>.item e .properties
- id interni: stringhe '_' + 22 caratteri [A-Za-z0-9_-] tra virgolette (xmi:id, id)
"""
import argparse, base64, re, secrets, sys, zipfile

ID_RE = re.compile(r'(?<=["#])_[A-Za-z0-9_-]{22}(?=["\s/>])')
TEXT_EXT = (".item", ".properties", ".project", ".xml")


def new_id():
    return "_" + base64.urlsafe_b64encode(secrets.token_bytes(17)).decode()[:22]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("zip_in")
    ap.add_argument("--old", required=True, help="nome Job di riferimento")
    ap.add_argument("--new", required=True, help="nome nuovo Job")
    ap.add_argument("--out", required=True)
    ap.add_argument("--version", default=None, help="nuova versione (default: invariata)")
    a = ap.parse_args()
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", a.new):
        sys.exit("nome Job non valido (usare lettere, cifre, underscore)")

    zin = zipfile.ZipFile(a.zip_in)
    job_files = [n for n in zin.namelist()
                 if re.search(rf"/{re.escape(a.old)}_[0-9.]+\.(item|properties)$", n)]
    if len(job_files) < 2:
        sys.exit(f"Job '{a.old}' non trovato nello ZIP (.item/.properties)")

    # mappa id: solo quelli presenti nei file del Job (non tocca altri item del progetto)
    idmap = {}
    for n in job_files:
        for m in ID_RE.findall(zin.read(n).decode("utf-8")):
            idmap.setdefault(m, new_id())

    with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            name = info.filename
            if info.filename in job_files:
                text = data.decode("utf-8")
                text = ID_RE.sub(lambda m: idmap.get(m.group(0), m.group(0)), text)
                text = re.sub(rf"(?<![A-Za-z0-9]){re.escape(a.old)}(?![A-Za-z0-9])", a.new, text)
                if a.version:
                    text = re.sub(r'version="[0-9.]+"', f'version="{a.version}"', text, count=1)
                data = text.encode("utf-8")
                ver = a.version or re.search(r"_([0-9.]+)\.(item|properties)$", name).group(1)
                name = re.sub(rf"{re.escape(a.old)}_[0-9.]+(\.(item|properties))$",
                              rf"{a.new}_{ver}\1", name)
            zout.writestr(name, data)
    print(f"ok: {len(idmap)} id rigenerati, {len(job_files)} file riscritti -> {a.out}")


if __name__ == "__main__":
    main()
