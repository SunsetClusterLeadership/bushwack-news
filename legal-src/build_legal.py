"""Render legal-src/privacy-policy.md and terms.md to privacy/index.html and terms/index.html.
Plain static HTML: no script, no cookies, no external fonts or requests. Run from the repo root:
python build_legal.py"""
import html, re, sys, pathlib

PAGES = [("privacy-policy.md", "privacy", "Privacy Policy"), ("terms.md", "terms", "Terms of Service")]

CSS = """
:root{color-scheme:light dark}
body{font-family:system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;line-height:1.6;
margin:0;background:#fff;color:#1d2a1d}
header{background:#2f5d2f;color:#fff;padding:14px 18px}
header span{font-weight:700;font-size:1.1rem}
main{max-width:46rem;margin:0 auto;padding:18px 18px 48px}
h1{font-size:1.6rem;line-height:1.25}h2{font-size:1.25rem;margin-top:2rem}
a{color:#1b5e20}
table{border-collapse:collapse;width:100%;margin:1rem 0}
th,td{border:1px solid #b9c7b9;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#eef4ee}
footer{max-width:46rem;margin:0 auto;padding:0 18px 32px;font-size:.9rem}
@media (prefers-color-scheme:dark){body{background:#121a12;color:#e4ece4}a{color:#8fd18f}
th{background:#1e2c1e}th,td{border-color:#3a4d3a}}
"""

def inline(s):
    s = re.sub(r"\\([\[\]\\`*_{}()#+\-.!|])", lambda m: "\x00%d\x00" % ord(m.group(1)), s)
    s = html.escape(s, quote=False)
    s = s.replace("\x01 ", "<br>").replace("\x01", "<br>")
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: '<a href="%s">%s</a>' % (m.group(2), m.group(1)), s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    return re.sub(r"\x00(\d+)\x00", lambda m: html.escape(chr(int(m.group(1)))), s)

def render(md):
    out, para, lst, tbl = [], [], None, []
    def flush_p():
        if para: out.append("<p>%s</p>" % inline(" ".join(para))); para.clear()
    def flush_l():
        nonlocal lst
        if lst: out.append("</%s>" % lst); lst = None
    def flush_t():
        if not tbl: return
        rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in tbl]
        rows = [r for r in rows if not all(re.fullmatch(r":?-+:?", c) for c in r)]
        h = "".join("<th>%s</th>" % inline(c) for c in rows[0])
        b = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r) for r in rows[1:])
        out.append("<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>" % (h, b)); tbl.clear()
    for raw in md.replace("\r\n", "\n").split("\n"):
        line = raw.rstrip()
        if line.startswith("|"):
            flush_p(); flush_l(); tbl.append(line); continue
        flush_t()
        m = re.match(r"^(#{1,4})\s+(.*)", line)
        b = re.match(r"^\s*[-*]\s+(.*)", line)
        n = re.match(r"^\s*\d+\.\s+(.*)", line)
        if m:
            flush_p(); flush_l(); k = len(m.group(1)); out.append("<h%d>%s</h%d>" % (k, inline(m.group(2)), k))
        elif b or n:
            flush_p(); want = "ul" if b else "ol"
            if lst != want: flush_l(); out.append("<%s>" % want); lst = want
            out.append("<li>%s</li>" % inline((b or n).group(1)))
        elif not line.strip():
            flush_p(); flush_l()
        else:
            flush_l(); t = line.strip(); para.append(t[:-1] + "\x01" if t.endswith("\\") else t)
    flush_p(); flush_l(); flush_t()
    return "\n".join(out)

def page(title, body):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bushwack TD {title} - Hedgerow Games</title>
<meta name="robots" content="index,follow">
<style>{CSS}</style>
</head>
<body>
<header><span>Hedgerow Games</span></header>
<main>
{body}
</main>
<footer><a href="../privacy/">Privacy Policy</a> &middot; <a href="../terms/">Terms of Service</a></footer>
</body>
</html>
"""

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
for src, folder, title in PAGES:
    body = render((root / "legal-src" / src).read_text(encoding="utf-8"))
    d = root / folder; d.mkdir(exist_ok=True)
    (d / "index.html").write_text(page(title, body), encoding="utf-8", newline="\n")
    print("wrote", d / "index.html", len(body))
