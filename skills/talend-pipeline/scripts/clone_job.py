#!/usr/bin/env python3
"""Clones a Talend Job from an Export Items ZIP: renames it and regenerates its ids.

Format verified on Jobs saved with Studio 8.0.1:
- Job files: <path>/<NAME>_<version>.item, .properties and .screenshot
- internal ids: '_' + 22 characters [A-Za-z0-9_-] in quotes (xmi:id, id, item, property, state)
"""
import argparse, base64, re, secrets, sys, zipfile

ID_RE = re.compile(r'(?<=["#])_[A-Za-z0-9_-]{22}(?=["\s/>])')
TEXT_EXT = (".item", ".properties", ".project", ".xml")


def new_id():
    return "_" + base64.urlsafe_b64encode(secrets.token_bytes(17)).decode()[:22]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("zip_in")
    ap.add_argument("--old", required=True, help="name of the reference Job")
    ap.add_argument("--new", required=True, help="name of the new Job")
    ap.add_argument("--out", required=True)
    ap.add_argument("--version", default=None, help="new version (default: unchanged)")
    a = ap.parse_args()
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", a.new):
        sys.exit("invalid Job name (use letters, digits, underscore)")

    zin = zipfile.ZipFile(a.zip_in)
    job_files = [n for n in zin.namelist()
                 if re.search(rf"/{re.escape(a.old)}_[0-9.]+\.(item|properties)$", n)
                 and not re.search(r"(^|/)(poms|temp|\.metadata)/", n)]
    if len(job_files) < 2:
        sys.exit(f"Job '{a.old}' not found in the ZIP (.item/.properties)")
    if len(job_files) > 2:
        sys.exit("several Jobs or versions share this name, export only one:\n  " + "\n  ".join(job_files))
    shots = {n[:-len("item")] + "screenshot" for n in job_files if n.endswith(".item")}

    # id map: only ids found in the Job files (other project items are untouched)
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
                ver = a.version or re.search(r"_([0-9.]+)\.(item|properties)$", name).group(1)
                # Only the Job name and file references: labels and fields with the same text are left alone.
                text = re.sub(rf"(?<![A-Za-z0-9_]){re.escape(a.old)}_[0-9.]+(\.(?:item|properties))",
                              rf"{a.new}_{ver}\1", text)
                if name.endswith(".properties"):
                    def header(m):
                        tag = re.sub(rf'\b(label|displayName)="{re.escape(a.old)}"', rf'\1="{a.new}"', m.group(0))
                        return re.sub(r'(?<![:\w])version="[0-9.]+"', f'version="{ver}"', tag)
                    text = re.sub(r"<(?:\w+:)?Property\b[^>]*>", header, text, count=1)
                data = text.encode("utf-8")
            if name in job_files or name in shots:
                ver = a.version or re.search(r"_([0-9.]+)\.\w+$", name).group(1)
                name = re.sub(rf"{re.escape(a.old)}_[0-9.]+(\.\w+)$", rf"{a.new}_{ver}\1", name)
            zout.writestr(name, data)
    print(f"ok: {len(idmap)} ids regenerated, {len(job_files)} files rewritten -> {a.out}")


if __name__ == "__main__":
    main()
