"""Build presentation/sunum.html from presentation/sunum.md (reveal.js, works offline).

The output is ONE self-contained file: the Markdown, reveal.js, its CSS and every image
(as base64) are embedded, so sunum.html can be copied anywhere and opened by double-click.
Usage:  python presentation/build.py
"""
import base64
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent

TEMPLATE = """<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Öğrenilmiş Kural Seçici, İş Yükü Değişiminde Yardımcı Olur mu?</title>
<style>__CSS__</style>
<style>
  :root {
    --r-main-font: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    --r-heading-font: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    --r-main-font-size: 30px;
    --r-heading-color: #1f3b63;
    --r-link-color: #1f6fb2;
  }
  .reveal h1 { font-size: 1.9em; text-transform: none; }
  .reveal h2 { font-size: 1.35em; text-transform: none; border-bottom: 3px solid #1f6fb2;
               padding-bottom: .2em; margin-bottom: .6em; }
  .reveal h3 { font-size: 1.0em; text-transform: none; font-weight: 400; color: #555; }
  .reveal .slides section { text-align: left; }
  .reveal .slides section.title-slide { text-align: center; }
  .reveal .slides section.title-slide h1 { margin-top: 1.2em; }
  .reveal ul { display: block; margin-left: 1em; }
  .reveal li { margin: .25em 0; line-height: 1.3; }
  .reveal ul ul { font-size: .85em; }
  .reveal table { font-size: .68em; margin: .4em auto; }
  .reveal table th { background: #eef3f9; }
  .reveal table th, .reveal table td { padding: .3em .6em; }
  .reveal blockquote { width: 92%; font-size: .8em; background: #f4f7fb; border-left: 6px solid #1f6fb2;
                       box-shadow: none; font-style: normal; padding: .5em 1em; }
  .reveal img.fig { display: block; margin: .2em auto .4em; max-height: 56vh; max-width: 100%; }
  .reveal img.fig.small { max-height: 50vh; }
  .reveal .formula { text-align: center; font-size: 1.15em; margin: .5em 0; font-family: "Cambria Math", Cambria, serif; }
  .reveal pre { width: 100%; font-size: .5em; box-shadow: none; }
  .reveal pre code { background: #1e2430; color: #e6edf3; padding: .8em 1em; max-height: none; }
  .reveal .slide-number { font-size: 14px; }
</style>
</head>
<body>
<div class="reveal"><div class="slides">
<section data-markdown data-separator="^\\r?\\n---\\r?\\n$" data-separator-notes="^Note:">
<textarea data-template>
__MARKDOWN__
</textarea>
</section>
</div></div>
<script>__JS__</script>
<script>
  Reveal.initialize({
    hash: true, slideNumber: "c/t", transition: "fade", center: false,
    width: 1280, height: 800, margin: 0.06,
    plugins: [RevealMarkdown, RevealNotes]
  });
</script>
</body>
</html>
"""


def main():
    md = (HERE / "sunum.md").read_text(encoding="utf-8")
    if "</textarea>" in md:
        raise SystemExit("sunum.md must not contain </textarea>")
    def img(m):
        f = HERE / m.group(1)
        b64 = base64.b64encode(f.read_bytes()).decode()
        return f'src="data:image/png;base64,{b64}"'
    md = re.sub(r'src="(img/[^"]+\.png)"', img, md)
    v = HERE / "vendor"
    css = "\n".join((v / f).read_text(encoding="utf-8")
                    for f in ("reset.css", "reveal.css", "theme/white.css"))
    js = "\n;\n".join((v / f).read_text(encoding="utf-8").replace("</script", "<\\/script")
                      for f in ("reveal.js", "plugin/markdown.js", "plugin/notes.js"))
    html = TEMPLATE.replace("__CSS__", css).replace("__JS__", js).replace("__MARKDOWN__", md)
    (HERE / "sunum.html").write_text(html, encoding="utf-8")
    print("wrote", HERE / "sunum.html")


if __name__ == "__main__":
    main()
