"""satoru_theme.py - shared look for the admin pages (Excel exports, forms panel).

Same colours as the visual form builder (form-builder/src/styles/satoru-brand.css),
taken from satorufoundation.org: olive #5e6f47, golden yellow #ecc750, sage
neutrals in light mode and olive charcoal (#1e2b26) in dark mode. All text
pairs meet WCAG AA.

    page_head(title)            -> <head> contents (meta + <style>)
    header(active, root)        -> top bar with logo and Exports / Forms / Form builder tabs
"""
import html

STYLE = """<style>
:root{
 --bg:#f4f6f0;--card:#fff;--soft:#f9faf6;--text:#1e2b26;--muted:#5b6552;--border:#d5dbc9;
 --olive:#5e6f47;--olive-hover:#4a5838;--on-olive:#fff;--gold:#ecc750;
 --ok:#2f6b2f;--ok-bg:#e6f0dc;--bad:#a8432f;--bad-bg:#f8e3dd;--warn:#7a5814;--warn-bg:#fbf1d3;
 --code-bg:#eef1e8;--shadow:0 1px 2px rgba(30,43,38,.06),0 1px 8px rgba(30,43,38,.04);
 color-scheme:light;
}
@media (prefers-color-scheme:dark){:root{
 --bg:#141e1a;--card:#1e2b26;--soft:#29342d;--text:#f4f6f0;--muted:#a9b39b;--border:#434b3c;
 --olive:#a9bb8c;--olive-hover:#bccb9f;--on-olive:#141e1a;--gold:#ecc750;
 --ok:#a6d38a;--ok-bg:rgba(143,170,110,.18);--bad:#f0a593;--bad-bg:rgba(168,67,47,.25);
 --warn:#ecc750;--warn-bg:rgba(236,199,80,.15);--code-bg:#29342d;--shadow:none;
 color-scheme:dark;
}}
*{box-sizing:border-box}
body{font:15px/1.55 Roboto,system-ui,-apple-system,"Segoe UI",sans-serif;margin:0;background:var(--bg);color:var(--text)}
a{color:var(--olive);text-underline-offset:2px}
a:hover{color:var(--olive-hover)}
.topbar{background:var(--card);border-bottom:1px solid var(--border);position:sticky;top:0;z-index:1}
.topbar-in{max-width:960px;margin:0 auto;padding:10px 20px;display:flex;align-items:center;gap:20px;flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:10px;text-decoration:none;color:var(--text)}
.brand img{width:34px;height:34px;object-fit:contain}
.brand b{font-size:18px;color:var(--olive);display:block;line-height:1.1}
.brand b::after{content:"";display:block;width:32px;height:3px;border-radius:2px;background:var(--gold);margin-top:3px}
.brand span{font-size:12px;color:var(--muted)}
.tabs{display:flex;gap:4px;margin-left:auto;flex-wrap:wrap}
.tabs a{padding:7px 14px;border-radius:999px;text-decoration:none;color:var(--muted);font-weight:500;font-size:14px}
.tabs a:hover{background:var(--soft);color:var(--text)}
.tabs a.active{background:var(--olive);color:var(--on-olive)}
.wrap{max-width:960px;margin:0 auto;padding:28px 20px 64px}
h1{font-size:24px;margin:0 0 4px;font-weight:600}
h2{font-size:16px;margin:0 0 10px;font-weight:600}
.sub{color:var(--muted);font-size:13px;margin-bottom:22px}
.card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:20px 22px;margin-bottom:16px;
 overflow-x:auto;box-shadow:var(--shadow)}
.card p{margin:0 0 12px}
.card.feature{border-left:4px solid var(--gold)}
hr{border:0;border-top:1px solid var(--border);margin:18px 0}
table{border-collapse:collapse;width:100%;font-size:14px}
th{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);font-weight:600}
td,th{padding:9px 10px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}
tr:last-child td{border-bottom:0}
button,a.button{font:inherit;font-weight:600;font-size:14px;padding:9px 18px;border:0;border-radius:8px;
 background:var(--olive);color:var(--on-olive);cursor:pointer;text-decoration:none;display:inline-block}
button:hover,a.button:hover{background:var(--olive-hover);color:var(--on-olive)}
button[disabled]{opacity:.5;cursor:not-allowed}
button.danger{background:var(--bad);color:#fff}
td form{display:inline-block;margin:2px 4px 2px 0}
td button{padding:5px 12px;font-size:13px;background:transparent;color:var(--olive);border:1px solid var(--border)}
td button:hover{background:var(--soft);color:var(--text)}
label{display:block;font-weight:600;font-size:14px;margin-top:10px}
input,select{font:inherit;font-size:14px;padding:8px 10px;margin:6px 0 8px;max-width:100%;width:440px;
 border:1px solid var(--border);border-radius:8px;background:var(--card);color:var(--text)}
input[type=file]{padding:6px;background:var(--soft)}
input:focus,select:focus{outline:2px solid var(--olive);outline-offset:1px}
input[type=hidden]{display:none}
.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.row select{margin:0}
span.ok,span.bad,span.warn{display:inline-block;font-weight:600;font-size:12px;padding:2px 9px;border-radius:999px}
.ok{color:var(--ok)} span.ok{background:var(--ok-bg)}
.bad{color:var(--bad)} span.bad{background:var(--bad-bg)}
.warn{color:var(--warn)} span.warn{background:var(--warn-bg)}
.banner{padding:12px 16px;border-radius:10px;margin-bottom:16px;font-weight:400}
.banner.ok{background:var(--ok-bg);color:var(--text)} .banner.bad{background:var(--bad-bg);color:var(--text)}
.banner.warn{background:var(--warn-bg);color:var(--text)}
.banner.ok{border-left:4px solid var(--ok)} .banner.bad{border-left:4px solid var(--bad)} .banner.warn{border-left:4px solid var(--gold)}
pre{white-space:pre-wrap;background:var(--code-bg);padding:10px 12px;border-radius:8px;font-size:12px;max-height:320px;overflow:auto;margin:6px 0 0}
code{background:var(--code-bg);padding:1px 6px;border-radius:5px;font-size:12px;word-break:break-all}
.empty{color:var(--muted);font-style:italic}
.date-group{display:flex;gap:12px;align-items:center;margin:10px 0 14px;font-size:13px;color:var(--text);flex-wrap:wrap}
.date-group input[type=date]{width:auto;margin:0}
</style>"""

TABS = (('exports', 'Excel exports', ''), ('forms', 'Forms', 'forms/'), ('builder', 'Form builder', 'builder/'))


def page_head(title):
    return (f'<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="theme-color" content="#5e6f47">'
            f'<title>{html.escape(title)}</title>{STYLE}')


def header(active, root):
    """Top bar. `root` is the relative path to /exports/ from the current page
    ('' on /exports/, '../' on /exports/forms/...)."""
    tabs = ''.join(f'<a href="{root}{href}"{" class=active" if key == active else ""}>{label}</a>'
                   for key, label, href in TABS)
    return (f'<div class="topbar"><div class="topbar-in">'
            f'<a class="brand" href="{root}"><img src="{root}builder/satoru-mark.png" alt="">'
            f'<div><b>Satoru</b><span>EMR admin</span></div></a>'
            f'<nav class="tabs">{tabs}</nav></div></div>')
