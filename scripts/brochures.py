#!/usr/bin/env python3
"""Render a trip's brochures into one shareable page.

    brochures.py <trip-dir> [--order id,id,...] [--title "Page name"] [--out <file>]

Reads trips/<slug>/brochures/<id>/content.json (format: docs/brochure.md) and writes
trips/<slug>/brochures/site/index.html, with every photo copied to site/img/<id>/.
Each brochure is a view of the page, addressed by its id as the link's #hash.
Standard library only.
"""
import argparse
import html
import json
import shutil
import sys
import urllib.parse
from pathlib import Path

import routemap

ACCENTS = {  # light, dark
    "tandil": ("#4f6b3a", "#9cc47f"),
    "iguazu": ("#1d6b52", "#6cc8a4"),
    "areco": ("#8a4b23", "#e0a070"),
    "montevideo": ("#2e5a8c", "#8db7e6"),
    "rocha": ("#1f6f7a", "#7cc9d2"),
}
DEFAULT_ACCENT = ("#3d4f8f", "#a3b3f0")
STATUS = {"verified": "Checked", "partial": "Partly confirmed", "unverified": "Not yet checked"}


def e(text):
    return html.escape(str(text or ""), quote=True)


def maps(query):
    return "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote_plus(query)


def safe_url(url):
    url = str(url or "").strip()
    return url if url.startswith(("https://", "http://")) else ""


class Page:
    def __init__(self, trip_dir, names, home=None):
        self.trip = Path(trip_dir)
        self.names = names            # party id -> display name
        self.home_base = home         # {name, lat, lng} or None
        self.kicker = ""

    def where(self, c):
        r = c.get("route")
        if not (self.home_base and r and r.get("stops")):
            return ""
        svg, f = routemap.route_map(self.home_base, r)
        dest = r["stops"][-1]["name"]
        legs = "".join(f'<li><span class="rm-key m-{e(l["mode"])}"></span><span><strong>{e(routemap.MODES.get(l["mode"], l["mode"].title()))}</strong>'
                       f' {e(l["from"])} to {e(l["to"])}{": " + e(l["label"]) if l["label"] else ""}</span></li>' for l in f["legs"])
        return (f'<section class="sec"><h3 class="sec-h">Where it is</h3><figure class="rm-wrap" style="margin:0">{svg}'
                f'<figcaption class="rm-facts"><span class="rm-big">{f["km"]} km {e(f["dir"])} of the apartment</span>'
                f'<span class="muted">{e(dest)}, measured in a straight line from {e(self.home_base["name"])}.</span>'
                f'<ul class="rm-legs">{legs}</ul>'
                f'{"<span class=rm-note>" + e(r["note"]) + "</span>" if r.get("note") else ""}'
                f'<span class="rm-note">Lines are straight, not the road or flight path. Map data: Natural Earth.</span>'
                f'</figcaption></figure></section>')

    # ---------- small parts ----------
    def who(self, ids):
        ids = [i for i in (ids or []) if i in self.names]
        if not ids:
            return ""
        if len(ids) == len(self.names) and len(ids) > 1:
            return '<span class="who both">Both</span>'
        return "".join(f'<span class="who w-{e(i)}">{e(self.names[i])}</span>' for i in ids)

    def status(self, s):
        s = s if s in STATUS else "unverified"
        return f'<span class="st st-{s}" title="{STATUS[s]}"><i></i>{STATUS[s]}</span>'

    def links(self, item):
        out = []
        if safe_url(item.get("url")):
            out.append(f'<a href="{e(safe_url(item["url"]))}" target="_blank" rel="noopener">Website</a>')
        if item.get("map"):
            m = item["map"]
            href = m if safe_url(m) else maps(m)
            out.append(f'<a href="{e(href)}" target="_blank" rel="noopener">Map</a>')
        return f'<span class="links">{"".join(out)}</span>' if out else ""

    def place(self, p, imgs):
        img = imgs.get(p.get("image")) if p.get("image") else None
        pic = (f'<img class="pl-img" src="{e(img["src"])}" alt="{e(img.get("alt"))}" loading="lazy">' if img else "")
        meta = " · ".join(x for x in (e(p.get("area")), e(p.get("hours"))) if x)
        return (f'<li class="place">{pic}<div class="pl-body">'
                f'<div class="pl-top"><h4>{e(p.get("name"))}</h4>{self.who(p.get("for"))}</div>'
                f'{f"<p class=meta>{meta}</p>" if meta else ""}'
                f'<p>{e(p.get("text"))}</p>'
                f'<div class="pl-foot">{self.status(p.get("status"))}{self.links(p)}</div></div></li>')

    def place_list(self, title, items, imgs, note=""):
        if not items:
            return ""
        return (f'<div class="sub"><h3>{e(title)}</h3>{f"<p class=subnote>{e(note)}</p>" if note else ""}'
                f'<ul class="places">{"".join(self.place(p, imgs) for p in items)}</ul></div>')

    # ---------- one brochure ----------
    def brochure(self, c, prev_next):
        bid = c["id"]
        imgs = {i["id"]: dict(i, src=f'img/{bid}/{Path(i["file"]).name}') for i in c.get("images", []) if i.get("id") and i.get("file")}
        hero = imgs.get(c.get("hero")) or next(iter(imgs.values()), None)
        parts = [f'<article class="bro" id="v-{e(bid)}" data-view="{e(bid)}" hidden>']

        hero_img = (f'<img src="{e(hero["src"])}" alt="{e(hero.get("alt"))}">' if hero else "")
        parts.append(f'<header class="hero">{hero_img}<div class="hero-text">'
                     f'<p class="kicker">{e(c.get("kicker"))}</p><h2>{e(c.get("title"))}</h2>'
                     f'<p class="dates">{e(c.get("dates"))}{f" · {int(c["nights"])} night" + ("s" if c["nights"] != 1 else "") if c.get("nights") else ""}</p>'
                     f'</div></header>')
        if hero and hero.get("credit"):
            parts.append(f'<p class="credit hero-credit">Photo: {e(hero.get("credit"))}, {e(hero.get("license"))}</p>')

        parts.append('<div class="col">')
        parts.append(f'<p class="lede">{e(c.get("lede"))}</p>')
        if c.get("plan_status"):
            parts.append(f'<p class="planstatus"><strong>Where the plan stands.</strong> {e(c["plan_status"])}</p>')
        if c.get("glance"):
            rows = "".join(f'<div><dt>{e(g.get("label"))}</dt><dd>{e(g.get("value"))}</dd></div>' for g in c["glance"])
            parts.append(f'<dl class="glance">{rows}</dl>')
        parts.append(self.where(c))

        # days
        if c.get("days"):
            parts.append('<section class="sec"><h3 class="sec-h">Your days</h3>')
            for d in c["days"]:
                items = []
                for it in d.get("items", []):
                    items.append(
                        f'<li><span class="t">{e(it.get("time"))}</span><div class="it">'
                        f'<div class="pl-top"><h4>{e(it.get("title"))}</h4>{self.who(it.get("for"))}</div>'
                        f'<p>{e(it.get("text"))}</p>'
                        f'<div class="pl-foot">{self.status(it.get("status"))}{self.links(it)}</div></div></li>')
                parts.append(f'<div class="day"><h4 class="day-h">{e(d.get("label"))}</h4>'
                             f'{f"<p class=daysum>{e(d.get("summary"))}</p>" if d.get("summary") else ""}'
                             f'<ol class="timeline">{"".join(items)}</ol></div>')
            parts.append('</section>')

        # MJ
        mj = c.get("mj") or {}
        if mj:
            mjname = self.names.get("margaret", "MJ")
            parts.append(f'<section class="sec person p-mj"><h3 class="sec-h">For {e(mjname)}</h3>'
                         f'{f"<p class=intro>{e(mj.get("intro"))}</p>" if mj.get("intro") else ""}')
            parts.append(self.place_list("Eat", mj.get("food"), imgs))
            parts.append(self.place_list("Clothes", mj.get("shopping"), imgs))
            parts.append(self.place_list("Crafts, markets and gifts", mj.get("gifts"), imgs))
            if mj.get("runs"):
                runs = []
                for r in mj["runs"]:
                    km = r.get("distance_km")
                    kmtxt = f'{km:g}' if isinstance(km, (int, float)) else e(km)
                    rows = "".join(f'<div><dt>{lab}</dt><dd>{e(r.get(key))}</dd></div>'
                                   for lab, key in (("Start", "start"), ("Route", "route"), ("Surface", "surface"),
                                                    ("When", "best_time"), ("Safety", "safety")) if r.get(key))
                    runs.append(f'<li class="run"><div class="run-km"><b>{kmtxt}</b><span>km</span></div>'
                                f'<div class="run-body"><h4>{e(r.get("title"))}</h4><dl>{rows}</dl>'
                                f'<div class="pl-foot">{self.status(r.get("status"))}{self.links({"map": r.get("map")})}</div></div></li>')
                parts.append(f'<div class="sub"><h3>Where to run</h3><p class=subnote>Options, not plans: the days above leave running to you.</p><ul class="runs">{"".join(runs)}</ul></div>')
            parts.append('</section>')

        st = c.get("steven") or {}
        if st.get("picks"):
            parts.append(f'<section class="sec person p-steven"><h3 class="sec-h">For {e(self.names.get("steven", "Steven"))}</h3>'
                         f'{f"<p class=intro>{e(st.get("intro"))}</p>" if st.get("intro") else ""}'
                         f'<ul class="places">{"".join(self.place(p, imgs) for p in st["picks"])}</ul></section>')
        if c.get("together"):
            parts.append(f'<section class="sec"><h3 class="sec-h">Together</h3>'
                         f'<ul class="places">{"".join(self.place(p, imgs) for p in c["together"])}</ul></section>')

        # gallery: images not used as hero or inline
        used = {c.get("hero")} | {p.get("image") for lst in (mj.get("food"), mj.get("shopping"), mj.get("gifts"), st.get("picks"), c.get("together")) for p in (lst or [])}
        gal = [i for k, i in imgs.items() if k not in used]
        if gal:
            figs = "".join(f'<figure><img src="{e(i["src"])}" alt="{e(i.get("alt"))}" loading="lazy">'
                           f'<figcaption>{e(i.get("caption"))}<span class="credit"> {e(i.get("credit"))}, {e(i.get("license"))}</span></figcaption></figure>'
                           for i in gal)
            parts.append(f'<section class="sec"><h3 class="sec-h">Picture it</h3><div class="gallery">{figs}</div></section>')

        if c.get("choices"):
            cards = []
            for ch in c["choices"]:
                opts = "".join(f'<li><b>{e(o.get("label"))}</b> {e(o.get("detail"))}</li>' for o in ch.get("options", []))
                rec = f'<p class="rec"><strong>Suggested:</strong> {e(ch.get("recommendation"))}</p>' if ch.get("recommendation") else ""
                cards.append(f'<div class="choice"><h4>{e(ch.get("question"))}</h4><ul>{opts}</ul>{rec}</div>')
            parts.append(f'<section class="sec"><h3 class="sec-h">Still to decide</h3>'
                         f'<p class="subnote">Answer these on the trip decisions page, or tell Claude.</p>{"".join(cards)}</section>')

        if c.get("book"):
            rows = "".join(f'<li><span class="by">{e(b.get("by"))}</span><div><b>{e(b.get("what"))}</b>'
                           f'{f" <span class=muted>{e(b.get("note"))}</span>" if b.get("note") else ""}'
                           f'{self.links({"url": b.get("url")})}</div></li>' for b in c["book"])
            parts.append(f'<section class="sec"><h3 class="sec-h">To book</h3><ul class="book">{rows}</ul></section>')

        if c.get("know"):
            parts.append(f'<section class="sec"><h3 class="sec-h">Good to know</h3>'
                         f'<ul class="know">{"".join(f"<li>{e(k)}</li>" for k in c["know"])}</ul></section>')

        credits = "".join(f'<li><a href="{e(safe_url(i.get("source")))}" target="_blank" rel="noopener">{e(i.get("caption") or i.get("alt"))}</a>: '
                          f'{e(i.get("credit"))}, {e(i.get("license"))}, via Wikimedia Commons</li>' for i in imgs.values() if safe_url(i.get("source")))
        sources = "".join(f'<li><a href="{e(safe_url(s.get("url")))}" target="_blank" rel="noopener">{e(s.get("title"))}</a>'
                          f'{f" (checked {e(s.get("checked"))})" if s.get("checked") else ""}</li>' for s in c.get("sources", []) if safe_url(s.get("url")))
        if credits or sources:
            parts.append('<details class="fine"><summary>Photo credits and sources</summary>'
                         f'{f"<h4>Photos</h4><ul>{credits}</ul>" if credits else ""}{f"<h4>Sources</h4><ul>{sources}</ul>" if sources else ""}</details>')

        prev_c, next_c = prev_next
        nav = ['<nav class="pn">']
        nav.append(f'<a href="#{e(prev_c["id"])}">← {e(prev_c["title"])}</a>' if prev_c else '<a href="#all">← All brochures</a>')
        nav.append(f'<a href="#{e(next_c["id"])}">{e(next_c["title"])} →</a>' if next_c else '<a href="#all">All brochures →</a>')
        nav.append('</nav>')
        parts.append("".join(nav))
        parts.append('</div></article>')
        return "\n".join(parts)

    # ---------- home ----------
    def overview(self, cs):
        dests = []
        for c in cs:
            r = c.get("route") or {}
            if r.get("stops"):
                s = r["stops"][-1]
                mode = (r.get("legs") or [{}])[-1].get("mode", "road") if len(r["stops"]) == 1 else "road"
                dests.append({"n": len(dests) + 1, "id": c["id"], "name": c.get("title"), "lat": s["lat"], "lng": s["lng"], "mode": mode})
        if not (self.home_base and dests):
            return ""
        rows = "".join(f'<li><a href="#{e(d["id"])}" class="acc-{e(d["id"])}"><b>{d["n"]}</b>{e(d["name"])}</a>'
                       f'<span>{round(routemap.km((self.home_base["lng"], self.home_base["lat"]), (d["lng"], d["lat"])))} km {e(routemap.compass(routemap.bearing((self.home_base["lng"], self.home_base["lat"]), (d["lng"], d["lat"]))))}</span></li>'
                       for d in dests)
        return (f'<figure class="rm-wrap ov" style="margin:0">{routemap.overview_map(self.home_base, dests)}'
                f'<figcaption class="rm-facts"><ul class="ov-list">{rows}</ul>'
                f'<span class="rm-note">Straight-line distance and direction from the apartment. Tap a number to open its brochure.</span></figcaption></figure>')

    def home(self, cs, title, intro):
        cards = []
        for c in cs:
            imgs = {i["id"]: f'img/{c["id"]}/{Path(i["file"]).name}' for i in c.get("images", []) if i.get("id") and i.get("file")}
            src = imgs.get(c.get("hero")) or next(iter(imgs.values()), "")
            alt = next((i.get("alt") for i in c.get("images", []) if i.get("id") == c.get("hero")), "")
            cards.append(f'<li><a class="card acc-{e(c["id"])}" href="#{e(c["id"])}">'
                         f'{f"<img src={chr(34)}{e(src)}{chr(34)} alt={chr(34)}{e(alt)}{chr(34)}>" if src else ""}'
                         f'<span class="card-body"><span class="card-dates">{e(c.get("dates"))}</span>'
                         f'<span class="card-title">{e(c.get("title"))}</span>'
                         f'<span class="card-kicker">{e(c.get("kicker"))}</span></span></a></li>')
        legend = "".join(f'<li>{self.status(k)}</li>' for k in STATUS)
        return (f'<section class="home" id="v-all" data-view="all" hidden><div class="col">'
                f'<header class="home-head"><p class="kicker">{e(self.kicker)}</p>'
                f'<h1>{e(title)}</h1><p class="lede">{e(intro)}</p></header>'
                f'{self.overview(cs)}<ul class="cards">{"".join(cards)}</ul>'
                f'<div class="howto"><h3>How to read these</h3><p>Every place, time and price carries a marker for how well it is confirmed:</p>'
                f'<ul class="legend">{legend}</ul><p>Nothing is booked yet. Choices that are still open are listed at the end of each brochure.</p></div>'
                f'</div></section>')


CSS = r"""
:root{
  --paper:#f4f6f7; --card:#ffffff; --ink:#18212b; --muted:#5b6672; --rule:#d9dfe4; --sunk:#e8edf0;
  --acc:#3d4f8f; --acc-soft:color-mix(in srgb, var(--acc) 12%, var(--card));
  --ok:#21704a; --part:#a45c12; --none:#7b8691;
  --mj:#8a3f6b; --steven:#2f5d8a; ROUTE_LIGHT
  --display:"Bricolage Grotesque","Inter",system-ui,sans-serif;
  --text:"Source Serif 4",Georgia,serif;
  --ui:"Inter",system-ui,-apple-system,"Segoe UI",sans-serif;
  --mono:"IBM Plex Mono",ui-monospace,Menlo,monospace;
}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){
  --paper:#0f1418; --card:#171e24; --ink:#e7ecef; --muted:#9aa6b0; --rule:#2a343c; --sunk:#1d262d;
  --ok:#6fcf9c; --part:#f0a868; --none:#8d99a3; --mj:#e59ac4; --steven:#8db7e6; ROUTE_DARK color-scheme:dark}}
:root[data-theme="dark"]{
  --paper:#0f1418; --card:#171e24; --ink:#e7ecef; --muted:#9aa6b0; --rule:#2a343c; --sunk:#1d262d;
  --ok:#6fcf9c; --part:#f0a868; --none:#8d99a3; --mj:#e59ac4; --steven:#8db7e6; ROUTE_DARK color-scheme:dark}
ACCENTS_CSS
*{box-sizing:border-box}
body{background:var(--paper);color:var(--ink);font-family:var(--text);font-size:17px;line-height:1.6}
a{color:var(--acc)}
a:focus-visible,summary:focus-visible{outline:2px solid var(--acc);outline-offset:2px;border-radius:3px}
h1,h2,h3,h4{font-family:var(--display);margin:0;text-wrap:balance;letter-spacing:-.01em;line-height:1.15}
p{margin:0}
.col{max-width:780px;margin:0 auto;padding-block:24px 56px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));display:flex;flex-direction:column;gap:28px}
.kicker{font-family:var(--ui);font-size:12.5px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--acc)}
.lede{font-size:20px;line-height:1.5}
.muted{color:var(--muted)}
.credit{font-family:var(--ui);font-size:11.5px;color:var(--muted)}

/* home */
.home-head{display:flex;flex-direction:column;gap:10px;padding-top:12px}
.home-head h1{font-size:clamp(34px,7vw,54px);font-weight:700}
.cards{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,330px),1fr));gap:16px}
.card{display:flex;flex-direction:column;background:var(--card);border-radius:14px;overflow:hidden;text-decoration:none;color:var(--ink);border:1px solid var(--rule);height:100%}
.card img{width:100%;aspect-ratio:16/10;object-fit:cover;display:block}
.card-body{display:flex;flex-direction:column;gap:4px;padding:14px 16px 16px;border-top:4px solid var(--acc)}
.card-dates{font-family:var(--mono);font-size:12.5px;color:var(--muted)}
.card-title{font-family:var(--display);font-size:25px;font-weight:700;color:var(--acc)}
.card-kicker{font-size:15px;line-height:1.45}
.card:hover .card-title{text-decoration:underline;text-underline-offset:4px}
.card:focus-visible{outline:3px solid var(--acc);outline-offset:3px}
.howto{background:var(--card);border:1px solid var(--rule);border-radius:12px;padding:16px;display:flex;flex-direction:column;gap:8px;font-size:15px}
.howto h3{font-size:18px}
.legend{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:6px 16px}

/* hero */
.hero{position:relative;background:var(--sunk);min-height:300px;max-height:560px;aspect-ratio:16/8;width:100%;overflow:hidden;display:flex;align-items:flex-end}
.hero img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.hero::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(8,12,16,0) 15%,rgba(8,12,16,.55) 50%,rgba(8,12,16,.85) 100%)}
.hero-text{position:relative;z-index:1;width:100%;max-width:780px;margin:0 auto;padding-block:24px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));color:#fff;display:flex;flex-direction:column;gap:6px}
.hero-text .kicker{color:#fff;opacity:.92}
.hero-text h2{font-size:clamp(38px,9vw,72px);font-weight:700;letter-spacing:-.02em}
.hero-text .dates{font-family:var(--mono);font-size:14px}
.hero-credit{max-width:780px;margin:6px auto 0;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
.planstatus{font-family:var(--ui);font-size:15px;background:var(--acc-soft);border-radius:10px;padding:12px 14px}
.glance{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr));gap:0;background:var(--card);border:1px solid var(--rule);border-radius:12px;overflow:hidden;margin:0}
.glance>div{background:var(--card);padding:12px 14px;min-width:0;box-shadow:0 0 0 .5px var(--rule)}
.glance dt{font-family:var(--ui);font-size:11.5px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.glance dd{margin:2px 0 0;font-family:var(--ui);font-size:15px;line-height:1.4}

/* sections */
.sec{display:flex;flex-direction:column;gap:16px}
.sec-h{font-size:28px;font-weight:700;padding-bottom:8px;border-bottom:2px solid var(--acc)}
.sub{display:flex;flex-direction:column;gap:10px}
.sub h3{font-size:19px;font-family:var(--ui);font-weight:600}
.subnote,.intro{color:var(--muted);font-size:16px}
.person.p-mj .sec-h{border-color:var(--mj)}
.person.p-steven .sec-h{border-color:var(--steven)}

/* days */
.day{display:flex;flex-direction:column;gap:8px}
.day-h{font-size:20px;font-family:var(--ui);font-weight:600}
.daysum{color:var(--muted);font-size:16px}
.timeline{list-style:none;margin:0;padding:0;display:flex;flex-direction:column}
.timeline li{display:grid;grid-template-columns:64px 1fr;gap:14px;padding:12px 0;border-top:1px solid var(--rule)}
.timeline .t{font-family:var(--mono);font-size:14px;color:var(--acc);font-weight:600;padding-top:2px}
.it{display:flex;flex-direction:column;gap:6px;min-width:0}

/* places */
.places{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:10px}
.place{display:grid;grid-template-columns:1fr;background:var(--card);border:1px solid var(--rule);border-radius:12px;overflow:hidden}
.place:has(.pl-img){grid-template-columns:150px 1fr}
.pl-img{width:100%;height:100%;object-fit:cover;min-height:120px}
.pl-body{padding:12px 14px;display:flex;flex-direction:column;gap:6px;min-width:0}
.pl-top{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:baseline}
.pl-top h4{font-size:18px;font-weight:600;margin-right:auto}
.meta{font-family:var(--ui);font-size:13px;color:var(--muted)}
.place p:not(.meta),.it p{font-size:16px}
.pl-foot{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;font-family:var(--ui);font-size:13px}
.links{display:inline-flex;gap:12px}
.links a{font-weight:500}
.who{font-family:var(--ui);font-size:11.5px;font-weight:600;padding:1px 8px;border-radius:99px;background:var(--sunk);color:var(--ink);white-space:nowrap}
.who.w-margaret{background:color-mix(in srgb,var(--mj) 16%,var(--card));color:var(--mj)}
.who.w-steven{background:color-mix(in srgb,var(--steven) 16%,var(--card));color:var(--steven)}
.who.both{background:var(--acc-soft);color:var(--acc)}
.st{display:inline-flex;align-items:center;gap:6px;color:var(--muted);font-family:var(--ui);font-size:12.5px}
.st i{width:10px;height:10px;border-radius:50%;border:2px solid var(--none);display:inline-block}
.st-verified i{background:var(--ok);border-color:var(--ok)}
.st-partial i{border-color:var(--part);background:linear-gradient(90deg,var(--part) 50%,transparent 50%)}

/* runs */
.runs{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:10px}
.run{display:grid;grid-template-columns:84px 1fr;gap:0;background:var(--card);border:1px solid var(--rule);border-radius:12px;overflow:hidden}
.run-km{background:color-mix(in srgb,var(--mj) 14%,var(--card));color:var(--mj);display:flex;flex-direction:column;align-items:center;justify-content:center;padding:10px}
.run-km b{font-family:var(--display);font-size:30px;line-height:1}
.run-km span{font-family:var(--ui);font-size:12px}
.run-body{padding:12px 14px;display:flex;flex-direction:column;gap:8px;min-width:0}
.run-body h4{font-size:18px}
.run-body dl{margin:0;display:flex;flex-direction:column;gap:4px;font-size:15px}
.run-body dl div{display:grid;grid-template-columns:72px 1fr;gap:10px}
.run-body dt{font-family:var(--ui);font-size:12px;font-weight:600;color:var(--muted);padding-top:3px}
.run-body dd{margin:0;min-width:0}

/* gallery */
.gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,220px),1fr));gap:12px}
.gallery figure{margin:0;display:flex;flex-direction:column;gap:6px}
.gallery img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:10px;display:block}
.gallery figcaption{font-family:var(--ui);font-size:13px;line-height:1.4}

/* choices, booking, notes */
.choice{background:var(--card);border:1px solid var(--rule);border-left:4px solid var(--acc);border-radius:10px;padding:14px;display:flex;flex-direction:column;gap:8px}
.choice h4{font-size:18px}
.choice ul{margin:0;padding-left:18px;font-size:15.5px;display:flex;flex-direction:column;gap:4px}
.rec{font-size:15.5px}
.book{list-style:none;margin:0;padding:0;display:flex;flex-direction:column}
.book li{display:grid;grid-template-columns:130px 1fr;gap:12px;padding:10px 0;border-top:1px solid var(--rule);font-size:15.5px}
.book .by{font-family:var(--mono);font-size:13px;color:var(--part);font-weight:600;padding-top:2px}
.book li>div{min-width:0}
.book .links{margin-left:8px;font-family:var(--ui);font-size:13px}
.know{margin:0;padding-left:20px;display:flex;flex-direction:column;gap:6px;font-size:16px}
.fine{font-family:var(--ui);font-size:13px;color:var(--muted);border-top:1px solid var(--rule);padding-top:12px}
.fine summary{cursor:pointer;font-weight:600}
.fine h4{font-family:var(--ui);font-size:13px;margin:10px 0 4px}
.fine ul{margin:0;padding-left:18px;display:flex;flex-direction:column;gap:3px;overflow-wrap:anywhere}
.pn{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;font-family:var(--ui);font-weight:600;border-top:1px solid var(--rule);padding-top:16px}
.pn a{text-decoration:none}
.topbar{position:sticky;top:env(safe-area-inset-top,0px);z-index:5;background:var(--paper);border-bottom:1px solid var(--rule)}
body::before{content:"";position:fixed;inset:0 0 auto;height:env(safe-area-inset-top,0px);z-index:10;background:var(--paper)}
.topbar-in{max-width:780px;margin:0 auto;padding-block:8px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));display:flex;gap:6px;overflow-x:auto;font-family:var(--ui);font-size:13.5px}
.topbar a{white-space:nowrap;text-decoration:none;color:var(--ink);padding:5px 10px;border-radius:99px;border:1px solid var(--rule);background:var(--card)}
.topbar a[aria-current="true"]{background:var(--acc);border-color:var(--acc);color:var(--card)}
@media (max-width:560px){
  .lede{font-size:18px}
  .place:has(.pl-img){grid-template-columns:1fr}
  .pl-img{aspect-ratio:16/9;min-height:0}
  .timeline li{grid-template-columns:1fr;gap:4px}
  .book li{grid-template-columns:1fr;gap:2px}
  .run{grid-template-columns:1fr}
  .run-km{flex-direction:row;justify-content:flex-start;align-items:baseline;gap:6px;padding:8px 14px}
  .run-body dl div{grid-template-columns:1fr;gap:0}
}
"""

JS = r"""
(function(){
  const views=[...document.querySelectorAll('[data-view]')], tabs=[...document.querySelectorAll('.topbar a')];
  function show(){
    const id=(location.hash||'#all').slice(1);
    const v=views.find(x=>x.dataset.view===id)||views.find(x=>x.dataset.view==='all');
    views.forEach(x=>{x.hidden=x!==v;});
    document.documentElement.style.setProperty('--acc', getComputedStyle(v).getPropertyValue('--acc'));
    tabs.forEach(t=>t.setAttribute('aria-current', String(t.getAttribute('href')==='#'+v.dataset.view)));
    const cur=tabs.find(t=>t.getAttribute('aria-current')==='true'); if(cur&&cur.scrollIntoView) cur.scrollIntoView({block:'nearest',inline:'center'});
  }
  window.addEventListener('hashchange',()=>{show(); window.scrollTo(0,0);});
  show();
})();
"""


OV_CSS = r"""
.ov-list{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:6px 16px}
.ov-list li{display:flex;flex-direction:column;gap:0}
.ov-list a{color:var(--ink);text-decoration:none;font-weight:600;display:flex;gap:8px;align-items:baseline}
.ov-list b{display:inline-grid;place-items:center;width:22px;height:22px;border-radius:99px;background:var(--acc);color:var(--card);font-size:12px;flex:none}
.ov-list span{color:var(--muted);font-size:14px;padding-left:30px}
"""


def accent_css(ids):
    light = "".join(f'[data-view="{i}"],.acc-{i}{{--acc:{ACCENTS.get(i, DEFAULT_ACCENT)[0]}}}\n' for i in ids)
    dark = "".join(f'[data-view="{i}"],.acc-{i}{{--acc:{ACCENTS.get(i, DEFAULT_ACCENT)[1]}}}\n' for i in ids)
    return (light +
            "".join(f'@media (prefers-color-scheme: dark){{:root:not([data-theme="light"]) :is([data-view="{i}"],.acc-{i}){{--acc:{ACCENTS.get(i, DEFAULT_ACCENT)[1]}}}}}\n' for i in ids) +
            "".join(f':root[data-theme="dark"] :is([data-view="{i}"],.acc-{i}){{--acc:{ACCENTS.get(i, DEFAULT_ACCENT)[1]}}}\n' for i in ids))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("trip_dir")
    ap.add_argument("--order", help="comma-separated brochure ids; default: by segment start date")
    ap.add_argument("--title", default="Trip Brochures")
    ap.add_argument("--intro", default="One brochure for each trip away from the apartment, written for your dates.")
    ap.add_argument("--home-name", help="label for the stay's base on the maps (default: the segment name)")
    ap.add_argument("--kicker", help="line above the page title (default: the party's names)")
    ap.add_argument("--out")
    a = ap.parse_args()

    trip = Path(a.trip_dir)
    brief = json.loads((trip / "brief.json").read_text(encoding="utf-8"))
    names = {}
    for m in brief.get("party", []):
        nm = m.get("name", m["id"])
        names[m["id"]] = "MJ" if "(MJ)" in nm else nm.split(" (")[0]
    root = trip / "brochures"
    found = {p.parent.name: p for p in root.glob("*/content.json")}
    if not found:
        sys.exit(f"No brochures in {root}")
    starts = {s["id"]: s.get("start", "9999") for s in brief.get("segments", [])}
    starts.setdefault("montevideo", starts.get("uruguay", "9999"))
    order = a.order.split(",") if a.order else sorted(found, key=lambda i: (starts.get(i, "9999"), i))

    cs, problems = [], []
    for bid in order:
        if bid not in found:
            problems.append(f"no content.json for {bid}")
            continue
        c = json.loads(found[bid].read_text(encoding="utf-8"))
        c["id"] = bid
        for i in c.get("images", []):
            if not (found[bid].parent / i.get("file", "")).is_file():
                problems.append(f"{bid}: missing image {i.get('file')}")
        cs.append(c)

    site = root / "site"
    if site.exists():
        shutil.rmtree(site)
    for c in cs:
        dst = site / "img" / c["id"]
        dst.mkdir(parents=True, exist_ok=True)
        for i in c.get("images", []):
            src = found[c["id"]].parent / i.get("file", "")
            if src.is_file():
                shutil.copy2(src, dst / src.name)

    home = None
    for seg in brief.get("segments", []):
        b = seg.get("base") if isinstance(seg.get("base"), dict) else None
        if seg.get("mode") == "stay" and b and b.get("lat") is not None:
            home = {"name": a.home_name or seg.get("name") or seg["id"], "lat": b["lat"], "lng": b["lng"]}
            break
    page = Page(trip, names, home)
    who = list(names.values())
    page.kicker = a.kicker or (" and ".join([", ".join(who[:-1]), who[-1]] if len(who) > 1 else who))
    body = [f'<nav class="topbar" aria-label="Brochures"><div class="topbar-in"><a href="#all">All</a>' +
            "".join(f'<a href="#{e(c["id"])}">{e(c["title"])}</a>' for c in cs) + '</div></nav>',
            page.home(cs, a.title, a.intro)]
    for n, c in enumerate(cs):
        body.append(page.brochure(c, (cs[n - 1] if n else None, cs[n + 1] if n + 1 < len(cs) else None)))

    doc = ("<meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width,initial-scale=1,viewport-fit=cover\">\n"
           "<meta name=\"claude:viewport-fit-sides\" content=\"cover\">\n"
           f"<title>{e(a.title)}</title>\n"
           '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700'
           '&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&family=Inter:wght@400;500;600&family=IBM+Plex+Mono:wght@500;600&display=swap">\n'
           "<style>" + (CSS + routemap.CSS + OV_CSS).replace("ACCENTS_CSS", accent_css([c["id"] for c in cs])).replace("ROUTE_LIGHT", routemap.TOKENS_LIGHT).replace("ROUTE_DARK", routemap.TOKENS_DARK) + "</style>\n" +
           "\n".join(body) + "\n<script>" + JS + "</script>\n")
    out = Path(a.out) if a.out else site / "index.html"
    out.write_text(doc, encoding="utf-8")
    imgs = sum(1 for _ in (site / "img").rglob("*.jpg"))
    print(f"{out}: {len(cs)} brochures, {imgs} photos, {len(doc) // 1024} KB")
    for p in problems:
        print("  problem: " + p)


if __name__ == "__main__":
    main()
