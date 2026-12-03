#!/usr/bin/env python3
"""Render cv.yaml into a single self-contained HTML file.

    python3 build.py            -> cv.html
    python3 build.py --out dir  -> dir/index.html

The page carries its own print stylesheet, so "Save as PDF" in any browser
produces the PDF — there is no separate PDF toolchain to keep alive.
"""
from __future__ import annotations

import argparse
import base64
import html
import pathlib
import sys

try:
    import yaml
except ImportError:
    sys.exit("needs PyYAML:  pip install pyyaml")

CSS = """
:root{--ink:#1f2328;--muted:#59636e;--line:#d1d9e0;--accent:#424a53;--sub:#424a53;
  --side:#f6f8fa;--bg:#fff;--desk:#eaeef2;--chip:#f6f8fa;--chip-ink:#59636e;
  --core:#eaeef2;--core-ink:#1f2328;--track:#d8dee4;--land:#d0d7de;--plate:transparent}
/* Dark follows the reader's system unless they have said otherwise on this
   page; print always goes back to light, because a dark CV on paper is a
   cartridge of toner and an unreadable sheet. */
@media (prefers-color-scheme:dark){
  :root:not([data-theme="light"]){--ink:#e6edf3;--muted:#9198a1;--line:#30363d;
    --accent:#adbac7;--sub:#adbac7;--side:#161b22;--bg:#0d1117;--desk:#010409;
    --chip:#21262d;--chip-ink:#9198a1;--core:#30363d;--core-ink:#e6edf3;
    --track:#30363d;--land:#21262d;--plate:#f4f5f8;--plate-pad:.5rem;--note:#59636e}
}
:root[data-theme="dark"]{--ink:#e6edf3;--muted:#9198a1;--line:#30363d;
  --accent:#adbac7;--sub:#adbac7;--side:#161b22;--bg:#0d1117;--desk:#010409;
  --chip:#21262d;--chip-ink:#9198a1;--core:#30363d;--core-ink:#e6edf3;
  --track:#30363d;--land:#21262d;--plate:#f4f5f8;--plate-pad:.5rem;--note:#59636e}
*{box-sizing:border-box}
body{margin:0;background:var(--desk);color:var(--ink);
  font:15px/1.5 CVSans,-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
  -webkit-font-smoothing:antialiased}
.sheet{width:210mm;min-height:297mm;margin:2.5rem auto;background:var(--bg);
  border:1px solid var(--line);display:grid;grid-template-columns:62mm 1fr;
  grid-template-rows:1fr auto}
.sheet + .sheet{margin-top:1.5rem}
/* Die Spalte nimmt den Verlauf des Portraets leise auf: ein Hauch
   Schwarz nach unten, als Lage ueber --side, damit es in beiden
   Themes traegt und die Schrift lesbar bleibt. */
.side{background:linear-gradient(180deg,rgba(13,17,23,0) 0%,rgba(13,17,23,.045) 55%,rgba(13,17,23,.10) 100%),var(--side);
  padding:2rem 1.15rem 2rem 1.05rem;
  border-right:1px solid var(--line);
  -webkit-print-color-adjust:exact;print-color-adjust:exact}
.main{padding:2.2rem 2.4rem}

/* Left, not centred. A centred portrait over left-aligned contact lines
   gives the column two edges, and the eye follows the weaker one. */
.avatar{width:92px;height:92px;border-radius:50%;object-fit:cover;display:block;
  margin:0 0 1rem;
  /* Dunkler Verlauf als Maske hinter dem freigestellten Portraet —
     die PNG ist transparent, der Verlauf traegt sie. */
  background:linear-gradient(165deg,#3d444d 0%,#1b1f24 55%,#0d1117 100%);
  box-shadow:0 0 0 1.5px var(--line);
  -webkit-print-color-adjust:exact;print-color-adjust:exact}
/* .side ul below sets a bullet indent and outranks a bare .contact,
   so this one is scoped too — otherwise the links sit a step to the
   right of the portrait and the headings, which is exactly the
   second edge the column was supposed to lose. */
.side .contact{list-style:none;margin:0 0 1.5rem;padding-left:0}
.contact li{display:flex;gap:.5rem;align-items:flex-start;margin:.42rem 0;
  font-size:.8rem;color:var(--muted);word-break:break-word}
.contact svg{width:13px;height:13px;flex:0 0 auto;margin-top:.17rem;color:var(--accent)}
.contact a{color:var(--muted);text-decoration:none}
.contact a:hover{color:var(--accent)}

h2{display:flex;align-items:center;gap:.38rem;
  margin:.92rem 0 .42rem;font-size:.82rem;font-weight:700;letter-spacing:.09em;
  text-transform:uppercase;color:var(--accent)}
h2 svg{width:13px;height:13px;flex:0 0 auto;stroke-width:2.1}
/* Two of these are small marks beside a short word and were disappearing
   next to the logos underneath them. */
h2.lg svg{width:18px;height:18px;stroke-width:1.9}
h3.lbl{margin:.75rem 0 .25rem;font-size:.78rem;letter-spacing:.06em;color:var(--sub)}
/* One step quieter than the label above it: these sort the marks, they do not
   announce a new section. */
.sub{margin:.5rem 0 .1rem;font-size:.68rem;letter-spacing:.05em;
  text-transform:uppercase;color:var(--muted)}
.sub:first-of-type{margin-top:.3rem}
h3.lbl:first-of-type{margin-top:.35rem}
.side h2:first-of-type{margin-top:0}
h3{margin:.7rem 0 .26rem;font-size:.7rem;font-weight:700;letter-spacing:.07em;
  text-transform:uppercase;color:var(--sub)}
.side ul{margin:0;padding-left:.85rem}
.side li{font-size:.79rem;color:var(--ink);margin:.16rem 0}
/* Skills as chips, not bullets. Nine one-line bullets per group is a column
   of ragged ends; the same nine set as chips fill their width and read as
   one field of competence rather than a ranked list, which they never were. */
.chips{display:flex;flex-wrap:wrap;gap:.17rem .2rem;margin:.1rem 0 .08rem}

/* Strengths as a ranked list. A bar on a self-assessment says "90 %" of
   nothing measurable and invites an argument about whether it should be 85;
   worse, it claims a precision nobody audited. The order carries the same
   information honestly, and the line underneath names where the claim can be
   checked — which a bar could never do. */
.rank{margin:.42rem 0;padding-left:.72rem;position:relative}
.rank::before{content:"";position:absolute;left:0;top:.42em;width:3px;height:3px;
  border-radius:50%;background:var(--accent);
  -webkit-print-color-adjust:exact;print-color-adjust:exact}
.rank-n{font-size:.78rem;color:var(--ink);line-height:1.3;font-weight:600}
.rank-p{font-size:.67rem;color:var(--muted);line-height:1.35;margin-top:.04rem}
.note-sm{margin:.4rem 0 0;font-size:.67rem;color:var(--muted);line-height:1.35}
/* The same device one level down: a cluster of chips, then the place it comes
   from. Without it the chips are a word cloud anybody could type. */
.proof{margin:.12rem 0 .1rem;font-size:.66rem;color:var(--muted);line-height:1.35}
.lang{display:flex;justify-content:space-between;align-items:baseline;gap:.5rem;
  font-size:.78rem;color:var(--ink);line-height:1.4;margin:.2rem 0}
.lang span{font-size:.69rem;color:var(--muted);white-space:nowrap}

.world{display:block;width:100%;height:auto;margin:.1rem 0 .35rem;
  -webkit-print-color-adjust:exact;print-color-adjust:exact}
.world .land{fill:var(--land)}
.world .halo{fill:var(--accent);opacity:.2}
.world .pin{fill:var(--accent)}
.map-note{margin:0;font-size:.73rem;color:var(--muted);line-height:1.35}
/* A seal says "certified"; it does not say by whom, under what, or when. The
   line under it does, and it is the part a reader can check. */
.mark-note{margin:.3rem 0 0;font-size:.68rem;color:var(--note,var(--muted));line-height:1.4}
.avail{margin:.1rem 0 0;font-size:.79rem;color:var(--ink);line-height:1.45}

h1{margin:0;font-size:2.25rem;line-height:1.08;letter-spacing:-.02em;
  font-weight:750;color:var(--ink)}
.headline{margin:.28rem 0 .9rem;color:var(--muted);font-weight:600;font-size:.95rem;
  letter-spacing:.01em}
/* The profile is the one block long enough to be a rectangle, and it sits
   directly above the ruled figure band — flush on both edges, the two read as
   one object. Hyphenation is not optional with justification at this measure:
   without it the lines open up into rivers. */
.summary{margin:0;font-size:.92rem;color:var(--ink);
  text-align:justify;hyphens:auto;-webkit-hyphens:auto}
.kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:.75rem 0;margin:1.15rem 0 0;
  border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:.7rem 0}
/* Hairlines rather than gaps: six figures floating in white read as six
   unrelated facts, the same six in a ruled band read as one. */
.kpi{padding:0 .9rem}
.kpi:not(:nth-child(3n+1)){border-left:1px solid var(--line)}
.kpi:nth-child(3n+1){padding-left:0}
.kpi .fig{font-size:1.05rem;font-weight:700;color:var(--accent)}
.kpi .lab{font-size:.74rem;color:var(--muted);line-height:1.3}

/* A spine for the experience. Five equally heavy blocks read as a list;
   a rail with a dot per station reads as a course of events. It sits inside
   the indent it creates, so it costs width, never height. */
.tl{position:relative;padding-left:.95rem}
.tl:before{content:"";position:absolute;left:3px;top:.5rem;bottom:.35rem;
  width:1px;background:var(--line)}
.tl .role:before{content:"";position:absolute;left:calc(-.95rem - .5px);top:.3rem;
  width:7px;height:7px;border-radius:50%;background:var(--bg);
  border:1.5px solid var(--accent);box-sizing:border-box;
  -webkit-print-color-adjust:exact;print-color-adjust:exact}

.role{position:relative;margin:0 0 .88rem;page-break-inside:avoid}
.role:last-child{margin-bottom:0}
.role-head{display:flex;justify-content:space-between;gap:1.2rem;align-items:baseline}
.role-title{font-weight:700;font-size:.9rem;letter-spacing:.02em;
  text-transform:uppercase;color:var(--sub)}
.role-period{color:var(--muted);font-size:.78rem;white-space:nowrap}
.role-meta{font-size:.86rem;font-weight:600;margin-top:.12rem}
.role-loc{color:var(--muted);font-size:.78rem;margin-top:.08rem}
.role-sum{margin:.34rem 0 0;font-size:.86rem;line-height:1.43;color:var(--ink)}
.role.flat{margin-bottom:.46rem}
.role.flat .role-sum{margin-top:.1rem;font-size:.8rem;color:var(--muted)}
.role.flat .role-title a{color:inherit;text-decoration:none;border-bottom:1px solid var(--track)}
.main ul{margin:.34rem 0 0;padding-left:1.05rem}
.main li{margin:.14rem 0;font-size:.845rem;line-height:1.43;color:var(--ink)}

.proj{margin:0 0 .66rem;page-break-inside:avoid}
.proj-title{font-weight:700;font-size:.97rem;letter-spacing:-.005em}
.proj-period{color:var(--muted);font-size:.76rem;margin-top:.08rem}
/* The tech list was the weakest information on the page wearing the strongest
   colour, written as one long chain of middle dots that nobody reads. Grey,
   and in pieces you can scan. */
.proj-tech{display:flex;flex-wrap:wrap;gap:.2rem .22rem;margin-top:.26rem}
.chip{font-size:.7rem;line-height:1.42;color:var(--chip-ink);background:var(--chip);
  border-radius:3px;padding:0 .3rem;
  -webkit-print-color-adjust:exact;print-color-adjust:exact}
/* The two or three that carry each group. Tinted rather than bolder: weight
   alone disappears at this size, and a reader scanning only these should come
   away with the right twelve words. */
.chip.core{background:var(--core);color:var(--core-ink);font-weight:600}
.proj-sum{margin:.28rem 0 0;font-size:.855rem;line-height:1.42;color:var(--ink)}
.note{font-size:.84rem;color:var(--ink);margin:0}
.marks{display:flex;flex-direction:column;align-items:flex-start;gap:.85rem;margin:.15rem 0 0}
.marks.row{flex-direction:row;align-items:center;gap:.7rem;flex-wrap:wrap}
/* The seal is round and small, the note beside it is three lines: side by side
   they make a block, stacked they make a white plate with a hole in it. */
.marks.pair{flex-direction:row;align-items:center;gap:.55rem;flex-wrap:nowrap}
/* A wide wordmark beside a sentence leaves the sentence no room, and nowrap
   pushes it out of the column instead of breaking the line. Nothing in the
   sidebar may be wider than the sidebar. */
.marks,.marks *{max-width:100%}
.mark{max-width:100%;height:auto}
.marks.pair .mark-note{flex:1 1 0;margin:0}
/* The marks are dark ink on transparency. On a dark sheet they disappear, and
   inverting them would wreck the seal's colours — so in dark mode they sit on
   a light plate instead. */
.marks{background:var(--plate);border-radius:5px;padding:var(--plate-pad,0)}
.mark{display:block;width:auto;max-width:100%;object-fit:contain}
.marks .txt{font-size:.78rem;color:var(--muted);font-weight:600}
.pub{margin:0 0 .34rem}
.pub-t{font-size:.85rem;font-weight:650}
.pub-m{font-size:.76rem;color:var(--muted)}
.inline-note{color:var(--muted);font-weight:400;font-size:.8rem;text-transform:none}
footer{grid-column:1/-1;padding:.7rem 14mm;border-top:1px solid var(--line);
  color:var(--muted);font-size:.73rem;display:flex;justify-content:space-between;gap:1rem}
.pg{white-space:nowrap}
footer a{color:var(--muted)}

/* Screen furniture. It is not part of the document — print drops it, and the
   sheets below are untouched by it. */
.topbar{position:sticky;top:0;z-index:5;background:var(--desk);
  border-bottom:1px solid var(--line)}
.tb{max-width:210mm;margin:0 auto;padding:.55rem .4rem;display:flex;
  align-items:center;justify-content:space-between;gap:1rem}
.tb-name{font-size:.82rem;font-weight:600;color:var(--muted);text-decoration:none}
.tb-right{display:flex;align-items:center;gap:.35rem}
.tb a.flag,.tb button{display:inline-flex;align-items:center;gap:.35rem;
  font:inherit;font-size:.78rem;font-weight:600;color:var(--muted);
  background:transparent;border:1px solid var(--line);border-radius:6px;
  padding:.22rem .5rem;cursor:pointer;text-decoration:none}
.tb a.flag.on{color:var(--ink);border-color:var(--accent);background:var(--core)}
.tb a.flag:hover,.tb button:hover{color:var(--ink);border-color:var(--accent)}
.tb svg{width:15px;height:11px;display:block;border-radius:1px}
.tb button svg{width:15px;height:15px;stroke:currentColor;fill:none;stroke-width:2}
.tb .moon{display:none}
:root[data-theme="dark"] .tb .moon{display:block}
:root[data-theme="dark"] .tb .sun{display:none}
@media(prefers-color-scheme:dark){
  :root:not([data-theme="light"]) .tb .moon{display:block}
  :root:not([data-theme="light"]) .tb .sun{display:none}
}

@media(max-width:720px){
  .sheet{width:auto;min-height:0;grid-template-columns:1fr;margin:0;border:0}
  .sheet + .sheet{margin-top:0;border-top:1px solid var(--line)}
  .side{border-right:0;border-bottom:1px solid var(--line)}
  .main{padding:1.6rem 1.25rem}
  .kpis{grid-template-columns:repeat(2,1fr)}
  .role-head{flex-direction:column;gap:.05rem}
  footer{padding:.9rem 1.25rem;flex-direction:column;gap:.3rem}
}
@media print{
  .topbar{display:none}
  /* Paper is light, whatever the screen was. A dark CV on paper is a wasted
     cartridge and an unreadable sheet. */
  :root,:root[data-theme="dark"]{--ink:#1f2328;--muted:#59636e;--line:#d1d9e0;
    --accent:#424a53;--sub:#424a53;--side:#f6f8fa;--bg:#fff;--desk:#fff;
    --chip:#f6f8fa;--chip-ink:#59636e;--core:#eaeef2;--core-ink:#1f2328;
    --track:#d8dee4;--land:#d0d7de;--plate:transparent;--plate-pad:0}
  /* The page is 210 mm wide, not a browser window. Everything is sized in rem
     off the root, so one declaration scales the whole document down to a size
     that reads properly on paper. */
  html{font-size:12px}
  body{background:#fff;font-size:12px}
  /* One sheet per page, and the second one starts a page rather than
     continuing the first. A grid column does not repeat its background
     across a page break, which is why each sheet carries its own sidebar. */
  /* Exactly one page tall, so the sidebar's grey reaches the bottom edge
     instead of stopping where the text happens to end. A hair under 297 mm:
     a box that measures the full page height rounds up on some printers and
     pushes out a blank sheet. */
  .sheet{width:auto;height:296.4mm;min-height:296.4mm;margin:0;border:0;
    grid-template-columns:54mm 1fr;overflow:hidden;
    break-inside:avoid;page-break-inside:avoid}
  .side,.main{min-height:100%}
  .sheet + .sheet{break-before:page;page-break-before:always;margin-top:0}
  .role,.proj{break-inside:avoid;page-break-inside:avoid}
  h2,h3{break-after:avoid;page-break-after:avoid}
  a{text-decoration:none;color:inherit}
  @page{size:A4;margin:0}
  .side{padding:11mm 5mm 11mm 4.5mm}.main{padding:11mm 10mm}
  .avatar{width:82px;height:82px;margin-bottom:1rem}
}
"""


HERE = pathlib.Path(__file__).resolve().parent


def typeface() -> str:
    """The page's own typeface, embedded like everything else it needs.

    assets/ui.woff2 is a variable font covering the weights the page uses, so
    one file replaces four. If it is missing the page falls back to the system
    sans and still renders — the stack below it is not decoration.
    """
    f = HERE / "assets" / "ui.woff2"
    if not f.exists():
        return ""
    data = base64.b64encode(f.read_bytes()).decode()
    return ("@font-face{font-family:'CVSans';font-style:normal;font-weight:300 800;"
            "font-display:block;"
            f"src:url(data:font/woff2;base64,{data}) format('woff2-variations')}}")


def photo() -> str:
    """The portrait, embedded rather than linked.

    A CV that fetches its own photo from somewhere else is one deploy away from
    showing a broken image to a recruiter, and the page is built to be a single
    self-contained file. So it travels inside the HTML or not at all: if
    photo.png is missing the header simply renders without it.
    """
    f = HERE / "photo.png"
    if not f.exists():
        return ""
    data = base64.b64encode(f.read_bytes()).decode()
    return (f'<img class="avatar" alt="" src="data:image/png;base64,{data}">')


def _i(d):
    """One line icon, drawn on the 24-grid everything else here uses."""
    return ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{d}</svg>')


# Headings carry a mark so the eye can find a section without reading it.
# One family, one weight, one grid — a heading with a logo-ish glyph beside it
# reads as a badge, and a CV has no badges.
SECTION = dict(
    skills_unused=_i('<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>'),
    skills=_i('<path d="M12 3 2 9l10 6 10-6z"/><path d="m2 15 10 6 10-6"/>'),
    map=_i('<circle cx="12" cy="12" r="9"/><path d="M3 12h18"/>'
           '<path d="M12 3a15 15 0 0 1 0 18a15 15 0 0 1 0-18"/>'),
    languages=_i('<path d="M4 5h16v10h-9l-5 4v-4H4z"/>'),
    marks=_i('<circle cx="12" cy="8" r="5"/><path d="M8.5 12.5 7 22l5-3 5 3-1.5-9.5"/>'),
    experience=_i('<rect x="2" y="7" width="20" height="13" rx="2"/>'
                  '<path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>'),
    education=_i('<path d="m2 9 10-5 10 5-10 5z"/>'
                 '<path d="M6 11v5c0 1.1 2.7 2 6 2s6-.9 6-2v-5"/>'),
    projects=_i('<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5'
                'a2 2 0 0 1-2-2z"/>'),
    availability=_i('<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>'),
    online=_i('<circle cx="12" cy="12" r="9"/><path d="M3 12h18"/>'
              '<path d="M12 3a15 15 0 0 1 0 18a15 15 0 0 1 0-18"/>'),
    publications=_i('<path d="M6 2h8l4 4v16H6z"/><path d="M14 2v5h4"/>'
                    '<path d="M9 13h6M9 17h6"/>'),
    engagement=_i('<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/>'
                  '<path d="M16 5.2a3.5 3.5 0 0 1 0 5.6"/><path d="M18 14.6a6.5 6.5 0 0 1 3.5 5.4"/>'),
)

ICONS = dict(
    pin='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>',
    mail='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-9 5.7a2 2 0 0 1-2 0L2 7"/></svg>',
    link='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1"/><path d="M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1"/></svg>',
)

def logo(name: str, alt: str, h: int = 30) -> str:
    """A membership mark, embedded like the portrait.

    Same reason: the page is one file, and an image fetched from a server is
    one deploy away from a hole in a recruiter's PDF.
    """
    f = HERE / "logos" / f"{name}.png"
    if not f.exists():
        return ""
    data = base64.b64encode(f.read_bytes()).decode()
    return (f'<img class="mark" style="height:{h}px" alt="{e(alt)}" '
            f'src="data:image/png;base64,{data}">')


LABELS = dict(
    cv="CV", strengths="Strengths", skills="Skills",
    order_note="Ordered by strength. Each line names where it is evidenced.",
    proof="Evidenced in",
    map="Where the work was", languages="Languages", credentials="Credentials",
    online="This CV, online", always="Always the current version.",
    availability="Availability",
    experience="Experience", education="Education & certificates",
    projects="Selected projects",
    engagement="Engagement",
    rest="The rest, with code and findings:", publications="Publications",
    role="Technical Product Owner",
    generated="Generated from <code>cv.yaml</code>. Clients are described rather "
              "than named.", source="source",
    theme="Light or dark", other="Deutsch", other_file="cv.de.html",
)


FLAGS = dict(
    # Emoji flags do not render on Windows, and a CV is read on whatever the
    # recruiter has. Drawn instead.
    en='<svg viewBox="0 0 60 30" aria-hidden="true">'
       '<rect width="60" height="30" fill="#012169"/>'
       '<path d="M0 0 60 30M60 0 0 30" stroke="#fff" stroke-width="6"/>'
       '<path d="M0 0 60 30M60 0 0 30" stroke="#C8102E" stroke-width="4"/>'
       '<path d="M30 0v30M0 15h60" stroke="#fff" stroke-width="10"/>'
       '<path d="M30 0v30M0 15h60" stroke="#C8102E" stroke-width="6"/></svg>',
    de='<svg viewBox="0 0 60 30" aria-hidden="true"><rect width="60" height="10" y="0"/>'
       '<rect width="60" height="10" y="10" fill="#DD0000"/>'
       '<rect width="60" height="10" y="20" fill="#FFCE00"/></svg>',
)

SUN = ('<svg class="sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/>'
       '<path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4'
       'M19.1 4.9l-1.4 1.4M6.3 17.7l-1.4 1.4" stroke-linecap="round"/></svg>')
MOON = ('<svg class="moon" viewBox="0 0 24 24" aria-hidden="true">'
        '<path d="M20 14.5A8.5 8.5 0 1 1 9.5 4a7 7 0 0 0 10.5 10.5Z" stroke-linejoin="round"/></svg>')

# Reads the saved choice before the page paints, so a dark reader never gets a
# white flash. Four lines, inline, because an external file would be a second
# request for a page whose whole point is to be one file.
THEME_JS = ("<script>(function(){try{var t=localStorage.getItem('cv-theme');"
            "if(t)document.documentElement.dataset.theme=t;}catch(e){}})()</script>")

TOGGLE_JS = ("<script>document.querySelector('.tb-theme').addEventListener('click',function(){"
             "var r=document.documentElement,"
             "d=r.dataset.theme?r.dataset.theme==='dark':matchMedia('(prefers-color-scheme:dark)').matches;"
             "r.dataset.theme=d?'light':'dark';"
             "try{localStorage.setItem('cv-theme',r.dataset.theme);}catch(e){}});</script>")


def topbar(cv, L, links, lang):
    """Language and theme, above the sheets and outside the document.

    The page is a printable A4 document first; anything a reader needs on
    screen lives here, in a bar that print drops entirely.
    """
    tabs = "".join(
        f'<a class="flag{" on" if code == lang else ""}" href="{e(href)}" '
        f'hreflang="{code}" title="{e(title)}">{FLAGS[code]}{code.upper()}</a>'
        for code, href, title in links)
    return (f'<nav class="topbar"><div class="tb">'
            f'<a class="tb-name" href="#">{e(cv["person"]["name"])} — {e(L["cv"])}</a>'
            f'<div class="tb-right">{tabs}'
            f'<button class="tb-theme" type="button" title="{e(L["theme"])}" '
            f'aria-label="{e(L["theme"])}">{SUN}{MOON}</button>'
            f'</div></div></nav>')


def e(x):
    return html.escape(str(x), quote=False)


# A bar without a unit is a decoration: the reader cannot tell whether a full
# one means "expert" or "all of my week". These say which — how much of that
# work I carry myself — and name the step in words, because a printed 85
# invites an argument about whether it should be 90.
def langs(items):
    """Languages as words. The grade is the whole claim; a track filled to 55 %
    adds a decimal to a guess."""
    return "".join(f'<div class="lang">{e(l["name"])}<span>{e(l["level"])}</span></div>'
                   for l in items)


def marks(cv, L):
    """Every credential with the sentence that explains it.

    A ministry logo and a seal tell a reader that something was funded and
    certified, and nothing about what, by whom or when. The note does, and it
    is the part that can be verified — so it comes from the data beside the
    logo, not from a label shared by both editions.
    """
    out = []
    for c in cv.get("credentials", []):
        out.append(f'<h3 class="lbl">{e(c["label"])}</h3>')
        if c.get("marks"):
            imgs = "".join(logo(m["logo"], m["alt"], m.get("height", 24))
                           or (f'<span class="txt">{e(m.get("text", m["alt"]))}</span>')
                           for m in c["marks"])
        else:
            imgs = (logo(c["logo"], c["alt"], c.get("height", 24))
                    or f'<span class="txt">{e(c.get("text", c["alt"]))}</span>')
        cls = "marks" + (f' {c["layout"]}' if c.get("layout") else "")
        note = f'<p class="mark-note">{e(c["note"])}</p>' if c.get("note") else ""
        if c.get("layout") == "row":
            out.append(f'<div class="{cls}">{imgs}</div>{note}')
        else:
            out.append(f'<div class="{cls}">{imgs}{note}</div>')
    return "".join(out)


def qr():
    """The CV's own address, as something a phone can read off paper.

    The matrix is committed (tools/build_qr.py); here it only becomes squares.
    Horizontal runs are merged into one rect each, which roughly halves the
    markup for nothing in return but a smaller file.
    """
    f = HERE / "assets" / "qr-cv.txt"
    if not f.exists():
        return ""
    rows = [l for l in f.read_text().splitlines() if l and not l.startswith("#")]
    n = len(rows)
    rects = []
    for y, row in enumerate(rows):
        x = 0
        while x < n:
            if row[x] == "1":
                run = 1
                while x + run < n and row[x + run] == "1":
                    run += 1
                rects.append(f'<rect x="{x}" y="{y}" width="{run}" height="1"/>')
                x += run
            else:
                x += 1
    return (f'<svg class="qr" viewBox="0 0 {n} {n}" role="img" '
            f'aria-label="QR code for the online CV" shape-rendering="crispEdges">'
            f'{"".join(rects)}</svg>')


def world(cfg):
    """A small world map with the pins on it.

    The outline is one committed path (tools/build_map.py), drawn in plate
    carrée — which is the whole reason for choosing that projection: a pin is
    its longitude and latitude with one subtraction, no projection maths at
    render time and nothing to drift out of step with the map behind it.
    """
    f = HERE / "assets" / "world-path.txt"
    if not f.exists() or not cfg:
        return ""
    pins = "".join(
        f'<circle class="halo" cx="{p["lon"] + 180:.0f}" cy="{84 - p["lat"]:.0f}" r="6"/>'
        f'<circle class="pin" cx="{p["lon"] + 180:.0f}" cy="{84 - p["lat"]:.0f}" r="3.2">'
        f'<title>{e(p["name"])}</title></circle>'
        for p in cfg["pins"])
    note = f'<p class="map-note">{e(cfg["note"])}</p>' if cfg.get("note") else ""
    return (f'<svg class="world" viewBox="0 0 360 142" role="img" '
            f'aria-label="{e(cfg.get("note", "world map"))}">'
            f'<path class="land" d="{f.read_text().strip()}"/>{pins}</svg>{note}')


def role(r):
    out = [f'<div class="role"><div class="role-head">'
           f'<span class="role-title">{e(r["title"])}</span>'
           f'<span class="role-period">{e(r["period"])}</span></div>',
           f'<div class="role-meta">{e(r["company"])}</div>']
    if r.get("location"):
        out.append(f'<div class="role-loc">{e(r["location"])}</div>')
    if r.get("summary"):
        out.append(f'<p class="role-sum">{e(r["summary"])}</p>')
    if r.get("bullets"):
        out.append("<ul>" + "".join(f"<li>{e(b)}</li>" for b in r["bullets"]) + "</ul>")
    return "".join(out) + "</div>"


def project(p):
    chips = "".join(f'<span class="chip">{e(t.strip())}</span>'
                    for t in p["tech"].split("\u00b7") if t.strip())
    return (f'<div class="proj"><div class="proj-title">{e(p["title"])}</div>'
            f'<div class="proj-period">{e(p["period"])}</div>'
            f'<div class="proj-tech">{chips}</div>'
            f'<p class="proj-sum">{e(p["summary"])}</p></div>')


def listing(x, right_key):
    name = e(x["name"])
    if x.get("url"):
        name = f'<a href="{e(x["url"])}">{name}</a>'
    return (f'<div class="role flat"><div class="role-head">'
            f'<span class="role-title">{name}</span>'
            f'<span class="role-period">{e(x.get(right_key, ""))}</span></div>'
            f'<p class="role-sum">{e(x["note"])}</p></div>')


def edu(x):
    note = f' <span class="inline-note">({e(x["note"])})</span>' if x.get("note") else ""
    return (f'<div class="role"><div class="role-head">'
            f'<span class="role-title">{e(x["title"])}{note}</span>'
            f'<span class="role-period">{e(x["period"])}</span></div>'
            f'<div class="role-meta">{e(x["company"])}</div></div>')


def render(cv, nav=(), lang_code="en"):
    L = {**LABELS, **(cv.get('labels') or {})}
    p = cv["person"]
    links = " · ".join(f'<a href="{e(l["url"])}">{e(l["label"])}</a>' for l in p["links"])
    kpis = "".join(f'<div class="kpi"><div class="fig">{e(k["figure"])}</div>'
                   f'<div class="lab">{e(k["label"])}</div></div>' for k in cv["kpis"])
    # A language is the one skill where the unit is not mine to invent: the
    # step is the CEFR grade itself, and native is the top of that scale. The
    # competence words used for the strengths would be nonsense here.
    contact = [f'<li>{ICONS["pin"]}<span>{e(p["location"])}</span></li>',
               f'<li>{ICONS["mail"]}<a href="mailto:{e(p["email"])}">{e(p["email"])}</a></li>']
    contact += [f'<li>{ICONS["link"]}<a href="{e(l["url"])}">{e(l["label"])}</a></li>'
                for l in p["links"]]

    def skill_block(groups):
        out = []
        for g in groups:
            chips = "".join(f'<span class="chip core">{e(i)}</span>'
                            for i in g.get("core", []))
            chips += "".join(f'<span class="chip">{e(i)}</span>' for i in g["items"])
            proof = (f'<p class="proof">{e(L["proof"])}: {e(g["proof"])}</p>'
                     if g.get("proof") else "")
            out.append(f'<h3>{e(g["group"])}</h3><div class="chips">{chips}</div>{proof}')
        return "".join(out)

    # Where the competence clusters sit. Five of them carry the positioning
    # and belong beside the profile; the regulated-environments cluster is
    # marked `late` in the data and goes on the second sheet, next to the
    # ministry mark and the research-allowance seal — which is what evidences
    # it. The split is in the data because it is an editorial decision, not a
    # consequence of how tall the column happened to come out.
    early = [g for g in cv['skills'] if not g.get('late')]
    late = [g for g in cv['skills'] if g.get('late')]

    # Three projects on the page, the rest on GitHub. Seven of them at
    # paragraph length was a third sheet, and a CV that runs to three pages is
    # read as far as the second. Which three is marked in the data: matching on
    # an English title fragment silently showed none at all on the German page.
    shown = [x for x in cv["projects"] if x.get("featured")]

    # Where the split falls. Two roles and the profile fill the first sheet;
    # everything else follows on the second. Both sheets carry a sidebar,
    # because a grid column's background stops at the page break.
    # Two entries with DOIs. A publication a reader can resolve is worth more
    # than a line claiming research, which is why the prose paragraph that used
    # to sit here is gone.
    publications = "".join(
        f'<div class="pub"><div class="pub-t">{e(x["title"])}</div>'
        f'<div class="pub-m">{e(x["note"])} · DOI '
        f'<a href="https://doi.org/{e(x["doi"])}">{e(x["doi"])}</a></div></div>'
        for x in cv.get("publications", []))

    # A column that simply stops is fine; one that stops two thirds of the way
    # up looks unfinished. This is the one thing a reader wants from a sidebar
    # that the page does not say anywhere else in it.
    availability = ("" if not cv.get("availability") else
                    f'<h2 class="lg">{SECTION["availability"]}{e(L["availability"])}</h2>'
                    + "".join(f'<p class="avail">{e(x)}</p>' for x in cv["availability"]))

    def foot(n, left):
        """Printed and dropped on a pile, a loose second sheet belongs to
        nobody. The name and the page number put it back."""
        return (f'<footer><span>{left}</span>'
                f'<span class="pg">{e(p["name"])} · {n} / 2</span></footer>')

    return f"""<!doctype html>
<html lang="{e(lang_code)}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(p['name'])} — {e(L["cv"])}</title>
<meta name="description" content="{e(p['headline'])}">
<style>{typeface()}{CSS}</style>{THEME_JS}</head>
<body>
{topbar(cv, L, nav, lang_code)}

<main class="sheet">
  <aside class="side">
    {photo()}
    <ul class="contact">{''.join(contact)}</ul>
    <h2>{SECTION["skills"]}{e(L["skills"])}</h2>
    <p class="note-sm">{e(L["order_note"])}</p>
    {skill_block(early)}
  </aside>
  <section class="main">
    <h1>{e(p['name'])}</h1>
    <p class="headline">{e(p['headline'])}</p>
    <p class="summary">{e(cv['summary'])}</p>
    <div class="kpis">{kpis}</div>
    <h2>{SECTION["experience"]}{e(L["experience"])}</h2>
    <div class="tl">{''.join(role(r) for r in cv['experience'][:3])}</div>
  </section>
  {foot(1, e(L['role']) + ' · ' + e(p['email']))}
</main>

<main class="sheet">
  <aside class="side">
    <h2>{SECTION["map"]}{e(L["map"])}</h2>
    {world(cv.get('map'))}
    <h2 class="lg">{SECTION["languages"]}{e(L["languages"])}</h2>
    {langs(cv["languages"])}
    {f'<h2>{SECTION["skills"]}{e(L["skills"])}</h2>' + skill_block(late) if late else ""}
    {f'<p class="note-sm">{e(L["skills_note"])}</p>' if L.get("skills_note") else ""}
    <h2 class="lg">{SECTION["marks"]}{e(L["credentials"])}</h2>
    {marks(cv, L)}
    {availability}
    <p class="avail"><a href="https://adminleo.github.io/cv">adminleo.github.io/cv</a></p>
  </aside>
  <section class="main">
    <h2>{SECTION["experience"]}{e(L["experience"])}</h2>
    <div class="tl">{''.join(role(r) for r in cv['experience'][3:])}</div>
    <h2>{SECTION["education"]}{e(L["education"])}</h2>
    {''.join(edu(x) for x in cv['education'])}
    {''.join(listing(x, "body") for x in cv['certificates'])}
    <h2>{SECTION["engagement"]}{e(L["engagement"])}</h2>
    {''.join(listing(x, "role") for x in cv['engagement'])}
    <h2>{SECTION["projects"]}{e(L["projects"])}</h2>
    {''.join(project(x) for x in shown)}
    <p class="note">{e(L['rest'])} <a href="https://github.com/adminleo">github.com/adminleo</a></p>

    <h2>{SECTION["publications"]}{e(L["publications"])}</h2>
    {publications}

  </section>
  {foot(2, L['generated'] + ' <a href="https://github.com/adminleo/cv">' + e(L['source']) + '</a>')}
</main>

{TOGGLE_JS}
</body></html>
"""


# One document, two languages. Deployed, English is the entry point and German
# sits beside it; locally the names stay distinct so neither shadows the other
# in a directory listing.
EDITIONS = [("en", "cv.yaml"), ("de", "cv.de.yaml")]


def pages(out: pathlib.Path, deployed: bool) -> dict:
    names = {"en": "index.html" if deployed else "cv.html",
             "de": "de.html" if deployed else "cv.de.html"}
    return names


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    root = pathlib.Path(__file__).parent
    d = pathlib.Path(a.out); d.mkdir(parents=True, exist_ok=True)
    names = pages(d, a.out != ".")
    titles = {"en": "English", "de": "Deutsch"}
    for lang, data in EDITIONS:
        f = root / data
        if not f.exists():
            continue
        cv = yaml.safe_load(f.read_text(encoding="utf-8"))
        links = [(c, names[c], titles[c]) for c, _ in EDITIONS if (root / dict(EDITIONS)[c]).exists()]
        (d / names[lang]).write_text(render(cv, links, lang), encoding="utf-8")
        print(f"written {d / names[lang]}")
