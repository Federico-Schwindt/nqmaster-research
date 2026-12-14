# Extrae el texto de las páginas de ayuda de NT8 bajadas (datos no confiables: solo se leen).
import html, re, sys
for p in sys.argv[1:]:
    raw = open(p, encoding="utf-8", errors="replace").read()
    raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
    txt = html.unescape(re.sub(r"(?s)<[^>]+>", " ", raw))
    txt = re.sub(r"[ \t\r\xa0]+", " ", txt)
    txt = re.sub(r"\n\s*\n+", "\n", txt)
    print("=" * 20, p.split("/")[-1], len(txt))
    print(txt.strip()[:6000])
