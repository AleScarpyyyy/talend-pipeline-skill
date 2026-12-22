#!/usr/bin/env python3
"""Writes the Markdown document of a Job: structure, components, zones, mappings and functions used.

Passwords and sensitive variables are never written to the document.
"""
import argparse, os, re, sys
import talend_item as T

# Parameters that explain what a component does; the rest stays in the Studio.
SHOW = [("FILENAME", "File"), ("DIRECTORY", "Folder"), ("FIELDSEPARATOR", "Separator"), ("HEADER", "Header rows"),
        ("ENCODING", "Encoding"), ("APPEND", "Append"), ("DBNAME", "Database"), ("TABLE", "Table"),
        ("TABLE_ACTION", "Table action"), ("DATA_ACTION", "Data action"), ("QUERY", "Query"),
        ("CONNECTION", "Connection"), ("LOGICAL_OP", "Logical operator"), ("ADVANCED_COND", "Advanced condition"),
        ("CODE", "Code"), ("MESSAGE", "Message"), ("PROCESS", "Called Job"), ("DIE_ON_ERROR", "Die on error")]
TABLES = {"CONDITIONS": "Conditions", "GROUPBYS": "Group by", "OPERATIONS": "Operations",
          "CRITERIA": "Sort criteria", "UNIQUE_KEY": "Unique keys"}
CONNECTION_ONLY = {"CONNECTION": "USE_EXISTING_CONNECTION", "ADVANCED_COND": "USE_ADVANCED"}
JAVA = re.compile(r"(?<![\w.])(?:routines\.)?([A-Z]\w*)\.(\w+)\s*\(")
METHOD = re.compile(r"[\w)\]]\.([a-z]\w*)\s*\(")
SQL = re.compile(r"\b(COUNT|SUM|AVG|MIN|MAX|COALESCE|IFNULL|NVL|CONCAT|SUBSTR(?:ING)?|TRIM|UPPER|LOWER|CAST|CONVERT|"
                 r"DATE_FORMAT|STR_TO_DATE|NOW|ROUND|REPLACE|ROW_NUMBER|RANK)\s*\(", re.I)
SYSTEM = {"DataOperation", "Mathematical", "Numeric", "Relational", "StringHandling", "TalendDataGenerator",
          "TalendDate", "TalendString", "TalendStringUtil"}


def cell(v):
    v = re.sub(r"\s+", " ", v or "").strip().replace("|", "\\|")
    v = re.sub(r"(?i)\b(password|passwd|pwd|token|secret)(\s*=\s*)[^\s;&\"']+", r"\1\2***", v)
    return f"`{v}`" if v else "–"


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows] + [""]


def mapper(node):
    """Contents of a tMap: (inputs, variables, outputs)."""
    data = next((c for c in node.el if T.local(c.tag) == "nodeData"), None)
    res = {"inputTables": [], "varTables": [], "outputTables": []}
    for t in data if data is not None else []:
        if T.local(t.tag) in res:
            res[T.local(t.tag)].append((t, [e for e in t if T.local(e.tag) == "mapperTableEntries"]))
    return res["inputTables"], res["varTables"], res["outputTables"]


def code_of(node):
    """Texts that may contain functions: (java, sql)."""
    java, sql = [], []
    for e in node.el.iter():
        for k, v in e.attrib.items():
            if k in ("expression", "expressionFilter") and v:
                java.append(v)
    for p, v in node.params.items():
        if node.is_secret(p):
            continue
        if p == "QUERY":
            sql.append(v)
        elif node.fields.get(p) in ("MEMO_JAVA", "MEMO_IMPORT") or p in ("CODE", "ADVANCED_COND", "FILENAME"):
            java.append(v)
    for rows in node.tables.values():
        java += [v for r in rows for v in r.values()]
    return java, sql


def functions(job):
    """{(category, function): [components]}"""
    found = {}
    for n in job.nodes:
        java, sql = code_of(n)
        for t in java:
            t = re.sub(r'"(?:\\.|[^"\\])*"', '""', t)
            for cls, fn in JAVA.findall(t):
                kind = "Talend routine" if cls in SYSTEM else "Custom routine" if f"routines.{cls}." in t else "Java class"
                found.setdefault((kind, f"{cls}.{fn}()"), []).append(n.id)
            static = {f for _, f in JAVA.findall(t)}
            for fn in METHOD.findall(t):
                if fn not in static:
                    found.setdefault(("Java method", f".{fn}()"), []).append(n.id)
        for t in sql:
            for fn in SQL.findall(t):
                found.setdefault(("SQL function", f"{fn.upper()}()"), []).append(n.id)
        if n.type in ("tAggregateRow", "tAggregateSortedRow"):
            for r in n.tables.get("OPERATIONS", []):
                if r.get("FUNCTION"):
                    found.setdefault(("Aggregation", r["FUNCTION"]), []).append(n.id)
    return found


def diagram(job):
    ref = {n.id: f"n{i}" for i, n in enumerate(job.nodes)}
    safe = lambda s: re.sub(r'["<>\[\]{}|]', " ", s)
    out = ["```mermaid", "flowchart LR"]
    for zone in T.ZONE_ORDER:
        nodes = [n for n in job.nodes if n.zone == zone]
        if nodes:
            out.append(f'  subgraph {zone}["{zone} ZONE"]')
            out += [f'    {ref[n.id]}["{safe(n.label or n.id)}"]' for n in nodes]
            out.append("  end")
    for l in job.links:
        if l.source in ref and l.target in ref:
            arrow = "-.->" if l.kind in T.TRIGGERS else "-->"
            out.append(f'  {ref[l.source]} {arrow}|"{safe(l.label or l.kind)}"| {ref[l.target]}')
    return out + ["```", ""]


def details(n):
    out = [f"### {n.id}" + (f" – {n.label}" if n.label else ""), "",
           f"Type `{n.type}`, {n.zone} zone" + ("" if n.active else ", **disabled**") + ".", ""]
    rows = []
    for p, title in SHOW:
        gate = CONNECTION_ONLY.get(p)
        v = n.params.get(p, "")
        if v and v != '""' and not n.is_secret(p) and (not gate or n.params.get(gate) == "true"):
            rows.append((title, cell(v)))
    if rows:
        out += table(("Setting", "Value"), rows)
    for t, title in TABLES.items():
        data = [r for r in n.tables.get(t, []) if any(r.values())]
        if t == "UNIQUE_KEY":
            data = [r for r in data if r.get("KEY_ATTRIBUTE") == "true"]
        if data:
            keys = list(data[0])
            out += [f"**{title}**", ""] + table(keys, [[cell(r.get(k)) for k in keys] for r in data])
    if n.type == "tMap":
        ins, var, outs = mapper(n)
        joins = [(cell(t.get("name")), "main" if i == 0 else ("inner join" if t.get("innerJoin") == "true" else "left join"),
                  ", ".join(f"{cell(e.get('name'))} = {cell(e.get('expression'))}" for e in es if e.get("expression")) or "–")
                 for i, (t, es) in enumerate(ins)]
        if joins:
            out += ["**Inputs**", ""] + table(("Flow", "Role", "Join keys"), joins)
        v = [(cell(e.get("name")), cell(e.get("expression"))) for _, es in var for e in es]
        if v:
            out += ["**Variables**", ""] + table(("Variable", "Expression"), v)
        for t, es in outs:
            out += [f"**Output `{t.get('name')}`**", ""]
            if t.get("expressionFilter") and t.get("activateExpressionFilter") == "true":
                out += [f"Filter: {cell(t.get('expressionFilter'))}", ""]
            if t.get("reject") == "true" or t.get("rejectInnerJoin") == "true":
                out += ["Collects rejects.", ""]
            out += table(("Column", "Expression"), [(cell(e.get("name")), cell(e.get("expression"))) for e in es])
    elif n.zone in ("INPUT", "OUTPUT") and n.schema():
        out += ["**Schema**", ""] + table(("Column", "Type", "Key", "Nullable"), [
            (cell(c.get("name")), (c.get("type") or "").replace("id_", ""), "yes" if c.get("key") == "true" else "no",
             "no" if c.get("nullable") == "false" else "yes") for c in n.schema()])
    return out


def document(job):
    zones = [z for z in T.ZONE_ORDER if any(n.zone == z for n in job.nodes)]
    src = [n for n in job.nodes if n.zone == "INPUT"]
    dst = [n for n in job.nodes if n.zone == "OUTPUT"]
    who = lambda ns: ", ".join(dict.fromkeys(f"{n.label or n.id} ({T.family_of(n.type) or n.type})" for n in ns)) or "none"
    out = [f"# {job.name}", "", "## 1. Summary", "",
           "**Purpose:** _to be completed: what the Job is for and who uses the result._", "",
           f"- Components: {len(job.nodes)}, links: {len(job.links)}, subjobs: {len(T.subjobs(job))}",
           f"- Sources: {who(src)}", f"- Targets: {who(dst)}", "",
           "## 2. Structure", ""] + diagram(job)
    out += ["## 3. Zones", ""] + table(("Zone", "Content", "Components"), [
        (z, T.ZONES[z], ", ".join(n.id for n in job.nodes if n.zone == z)) for z in zones])
    out += ["## 4. Links", ""] + table(("From", "Type", "Name", "To"), [
        (l.source, l.kind, l.label or "–", l.target) for l in job.links])
    ctx = []
    for c in job.contexts:
        for v in c:
            name = v.get("name") or ""
            secret = v.get("type") == "id_Password" or T.SECRET.search(name)
            ctx.append((c.get("name") or "", cell(name), (v.get("type") or "").replace("id_", ""),
                        "_hidden_" if secret else cell(v.get("value"))))
    out += ["## 5. Context variables", ""] + (table(("Environment", "Variable", "Type", "Value"), ctx) if ctx else ["None.", ""])
    out += ["## 6. Components", ""]
    for n in job.nodes:
        out += details(n)
    fn = functions(job)
    out += ["## 7. Functions used", ""] + (table(("Category", "Function", "Where"), [
        (k, f"`{f}`", ", ".join(dict.fromkeys(w))) for (k, f), w in sorted(fn.items())]) if fn else ["No functions found.", ""])
    out += ["## 8. Operation and notes", "", "- **Schedule:** _to be completed_", "- **What to do on failure:** _to be completed_",
            "- **Can be rerun without duplicates:** _to be completed_", ""]
    return "\n".join(out)


def main():
    T.utf8_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help=".item file, ZIP or project folder")
    ap.add_argument("--out", required=True, help="folder that receives one document per Job")
    ap.add_argument("--job", help="only document the Job with this name")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    written = set()
    for path, data in T.load(a.source):
        name = T.job_name(path)
        if a.job and name != a.job:
            continue
        dest, k = os.path.join(a.out, name + ".md"), 2
        while dest in written:
            dest, k = os.path.join(a.out, f"{name}_{k}.md"), k + 1
        with open(dest, "w", encoding="utf-8", newline="\n") as h:
            h.write(document(T.parse(data, name)))
        written.add(dest)
        print(dest)
    if not written:
        sys.exit("no Job found")


if __name__ == "__main__":
    main()
