#!/usr/bin/env python3
"""Static review of Talend Jobs: drawing, connections, credentials, unused components, folders.

Accepts an .item file, an Export Items ZIP or a project folder. Never changes anything.
"""
import argparse, collections, re, sys
import talend_item as T
from layout_job import TITLES

LEVELS = ("ERROR", "WARNING", "NOTE")
HOSTS = ("HOST", "SERVER", "URL")
PATH_FIELDS = ("FILENAME", "FILELIST", "DIRECTORY", "LOCALDIR", "REMOTEDIR")


def literal(v):
    """True if the value is hardcoded (not empty and not read from the context)."""
    return v.strip().strip('"') != "" and "context." not in v and "globalMap" not in v and "((String)" not in v


def review(job):
    out = []
    add = lambda lvl, code, who, msg: out.append((lvl, code, who, msg))
    ids = {n.id: n for n in job.nodes}
    linked = {i for l in job.links for i in (l.source, l.target)}
    if not job.nodes:
        add("NOTE", "EMPTY_JOB", "-", "the Job has no components")
        return out

    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*(_[A-Za-z0-9]+)+", job.name):
        add("NOTE", "JOB_NAME", "-", f"'{job.name}' does not follow AREA_ACTION_OBJECT (see naming rules)")

    # Structure
    for n in job.nodes:
        if len(job.nodes) > 1 and n.id not in linked:
            add("WARNING", "ISOLATED", n.id, "no links: connect it or remove it")
        if not n.active:
            add("NOTE", "DISABLED", n.id, "disabled component: remove it if not needed")
        if not n.label and n.zone in ("CONNECTION", "INPUT", "OUTPUT") and n.type not in ("tPrejob", "tPostjob"):
            add("NOTE", "LABEL", n.id, f"{n.type} without a meaningful label")
    logs = [n.id for n in job.nodes if n.type == "tLogRow" and n.active]
    if logs:
        add("NOTE", "DEBUG_LOG", ", ".join(logs), "active tLogRow: remove before production")

    # Credentials, hosts and paths
    for n in job.nodes:
        shared = n.params.get("USE_EXISTING_CONNECTION") == "true"
        repo = n.params.get("PROPERTY:PROPERTY_TYPE") == "REPOSITORY"
        for p, v in n.params.items():
            if p in n.hidden:   # not visible in the Studio with the current options
                continue
            if n.fields.get(p) == "PASSWORD" and literal(v) and not shared and not repo:
                add("ERROR", "PASSWORD", f"{n.id}.{p}", "password stored in the component: use context or Metadata")
            elif p in HOSTS and literal(v) and not shared and not repo:
                add("WARNING", "HARDCODED_HOST", f"{n.id}.{p}", "hardcoded address: use context or Metadata")
            elif p in PATH_FIELDS and literal(v) and re.search(r"[A-Za-z]:[\\/]|\"/", v):
                add("WARNING", "HARDCODED_PATH", f"{n.id}.{p}", "hardcoded absolute path: use the context")
    for c in job.contexts:
        for v in c:
            name, val = v.get("name") or "", v.get("value") or ""
            if T.SECRET.search(name) and v.get("type") != "id_Password":
                add("ERROR", "CONTEXT_SECRET", name, "sensitive variable: set its type to Password")

    # Connections
    conns = [n for n in job.nodes if n.type.endswith("Connection")]
    prejob = {l.target for l in job.links if ids.get(l.source) and ids[l.source].type == "tPrejob"}
    for _ in conns:
        prejob |= {l.target for l in job.links if l.source in prejob and l.kind in T.TRIGGERS}
    for n in conns:
        fam = n.type[:-len("Connection")]
        same = [m for m in job.nodes if m.type.startswith(fam) and m is not n]
        uses = [m for m in same if n.id in (m.params.get("CONNECTION"), *(
            v for k, v in m.params.items() if k.endswith("referencedComponent.componentInstanceId")))]
        if n.id not in prejob:
            add("NOTE", "OUTSIDE_PREJOB", n.id, "open the connection under tPrejob")
        if fam + "Close" in KNOWN_CLOSE and not any(m.type == fam + "Close" for m in same) \
                and not any(m.type == fam + "Commit" for m in same):
            add("WARNING", "NOT_CLOSED", n.id, f"{fam}Close is missing (under tPostjob)")
        if not uses and "GoogleDrive" not in fam:
            add("WARNING", "UNUSED", n.id, "no component uses this connection")
        if fam + "Commit" in KNOWN_COMMIT and any(m.type.endswith("Output") for m in uses) \
                and n.params.get("AUTO_COMMIT") != "true" and not any(m.type == fam + "Commit" for m in same):
            add("ERROR", "NO_COMMIT", n.id, "writes without commit: data may be lost")
    for fam in {c.type[:-len("Connection")] for c in conns}:
        loose = [m.id for m in job.nodes if m.type.startswith(fam) and m.params.get("USE_EXISTING_CONNECTION") == "false"]
        if loose:
            add("WARNING", "OWN_CONNECTION", ", ".join(loose), "not using the shared connection of the Job")

    # Errors and rejects
    if not any(n.type == "tLogCatcher" or n.type == "tDie" for n in job.nodes) and not any(
            l.kind in ("COMPONENT_ERROR", "SUBJOB_ERROR") for l in job.links) and any(n.zone == "OUTPUT" for n in job.nodes):
        add("NOTE", "ERROR_HANDLING", "-", "no error handling (tLogCatcher, tDie, OnSubjobError)")
    generic = [l.label for l in job.links if l.kind not in T.TRIGGERS and re.fullmatch(r"row\d+|out\d*|copyOf\w+", l.label)]
    if len(generic) > 2:
        add("NOTE", "FLOW_NAMES", ", ".join(generic[:8]), "name flows after the data they carry")

    # Drawing
    for i, a in enumerate(job.nodes):
        for b in job.nodes[i + 1:]:
            if abs(a.x - b.x) < 64 and abs(a.y - b.y) < 64:
                add("WARNING", "OVERLAP", f"{a.id}, {b.id}", "overlapping components: run layout_job.py")
    back = [l.label for l in job.links if l.kind not in T.TRIGGERS and l.source in ids and l.target in ids
            and ids[l.source].x >= ids[l.target].x]
    if back:
        add("NOTE", "BACKWARD_FLOW", ", ".join(back), "the flow does not run left to right")
    if not any((n.get("text") or "").splitlines()[:1] and n.get("text").splitlines()[0] in TITLES for n in job.notes) and len(job.nodes) > 3:
        add("NOTE", "NO_ZONES", "-", "zone notes are missing: run layout_job.py")
    return out


KNOWN_CLOSE = {"tMysqlClose", "tPostgresqlClose", "tPostgresPlusClose", "tOracleClose", "tMSSqlClose", "tFTPClose",
               "tHiveClose", "tHBaseClose", "tMongoDBClose", "tGSClose", "tS3Close", "tAzureSynapseClose"}
KNOWN_COMMIT = {"tMysqlCommit", "tPostgresqlCommit", "tPostgresPlusCommit", "tOracleCommit", "tMSSqlCommit",
                "tAzureSynapseCommit"}


def project(paths):
    out = []
    names = collections.defaultdict(list)
    for p in paths:
        names[T.job_name(p).lower()].append(p)
        folder = re.split(r"(?:^|/)process/", p, maxsplit=1)[-1]
        if "/" not in folder and "/" in p:
            out.append(("NOTE", "FOLDER", p, "Job in the root: move it to a folder from the Repository"))
        if re.match(r"(test|prova|copy|copia|copyof|new|tmp)\w*$", T.job_name(p), re.I):
            out.append(("NOTE", "TEMPORARY_NAME", p, "test name: rename or move to 99_ARCHIVE"))
    for ps in names.values():
        if len(ps) > 1:
            out.append(("WARNING", "DUPLICATE_NAME", ", ".join(ps), "several Jobs (or versions) with the same name"))
    return out


def main():
    T.utf8_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help=".item file, ZIP or project folder")
    ap.add_argument("--out", help="save the report as Markdown")
    a = ap.parse_args()
    jobs = T.load(a.source)
    if not jobs:
        sys.exit("no Job found")
    sections, total = [], collections.Counter()
    for path, data in jobs:
        try:
            found = review(T.parse(data, T.job_name(path)))
        except (T.ET.ParseError, ValueError) as e:
            found = [("ERROR", "FILE", path, str(e))]
        sections.append((path, found))
    if len(jobs) > 1:
        sections.insert(0, ("Project", project([p for p, _ in jobs])))
    lines = ["# Review report", ""]
    for title, found in sections:
        lines += [f"## {title}", ""]
        if not found:
            lines += ["No findings.", ""]
            continue
        lines += ["| Level | Code | Where | What to do |", "|---|---|---|---|"]
        for f in sorted(found, key=lambda f: LEVELS.index(f[0])):
            total[f[0]] += 1
            lines.append("| " + " | ".join(str(x).replace("|", "\\|") for x in f) + " |")
        lines.append("")
    lines[1:1] = ["", f"Jobs reviewed: {len(jobs)}. " + ", ".join(f"{k}: {total[k]}" for k in LEVELS) + "."]
    text = "\n".join(lines)
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as h:
            h.write(text)
        print(lines[2])
    else:
        print(text)
    sys.exit(1 if total["ERROR"] else 0)


if __name__ == "__main__":
    main()
