#!/usr/bin/env python3
"""Build the freegenshincodes.com homepage (index.html) from data/codes.json.

Fresh build script written for THIS site only — no code copied from
matchmastergifts.com / coinmasterfreespinsdaily.com /
traveltownfreeenergylink.com.

Rules implemented (see research_notes/genshin-hub-outline-2026-12-06.md §6):
- codes.json is the single source of truth.
- PRUNE: any code whose expiry has passed by the effective build time
  (--as-of, default: now, UTC) is dropped from the active list and moves
  to the expired list. The prune runs on every rebuild.
- Date-only expiries (e.g. "2026-12-30") are treated as end of that day
  UTC, because no hour was ever published for them.
- expiry_utc is present ONLY when a date/time was actually published.
  Never invent a date to fill the field.
- The 7.3 livestream trio renders as a live block with a countdown only
  while it is still active at the effective build time; afterwards the
  block becomes a slim "expired this morning" notice.

Usage:
    python3 scripts/build.py [--as-of 2026-12-07T04:00:00Z] [--out-dir .]
Go-live was Dec 6, 2026, with the live clock (no --as-of): the trio was
still active, so the shipped page is the trio-live state: 13 active
codes, 670 Primogems. Every trio sentence on the hub, the livestream
page and the how-we-check page is decided from the build clock against
TRIO_EXPIRY (Dec 7, 2026, 04:00 UTC) and flips automatically on rebuild.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone

# Display dates ("Checked Dec 6, 2026", sitemap lastmod) are the owner's
# day in Asia/Karachi (PKT, UTC+5, no DST). The build clock itself stays
# UTC — only the human-facing dates convert. This matters for builds
# between 19:00 and 24:00 UTC, when UTC is still yesterday in PKT.
PKT = timezone(timedelta(hours=5))

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(REPO_ROOT, "data", "codes.json")

DOMAIN = "https://freegenshincodes.com"
# Redeem buttons: plain official gift page. The ?code= pre-fill was NOT
# verifiable from a text fetch (Dec 6, 2026 — the fetched page shows only
# the static rules text, no pre-filled value), so per outline §6.3 we fall
# back to the plain link and never claim "auto-redeem".
REDEEM_URL = "https://genshin.hoyoverse.com/en/gift"
# CONTACT_EMAIL is the PUBLIC address shown on every page. Cloudflare Email
# Routing is LIVE since Dec 6, 2026 (verified end-to-end by test mail):
# contact@freegenshincodes.com forwards to checkersrallysmenu@gmail.com.
CONTACT_EMAIL = "contact@freegenshincodes.com"
# GA4 — property "Free Genshin Codes" (ID 567561450), Measurement ID
# G-6FQND3GT3R, stream 16487731574, account postmatescoupons.com (398636649),
# timezone PKT, USD, Games. The gtag snippet sits in all 8 <head> sections
# (inserted Dec 6, 2026). If the ID ever changes, replace it in all 8.

TRIO_CODES = ["THEWORLDSHELOVES", "CRYOARCHONAFS", "THEHEADMAID"]
TRIO_EXPIRY = datetime(2026, 12, 7, 4, 0, 0, tzinfo=timezone.utc)

# ---------------------------------------------------------------------------
# Page copy — verbatim from the hub outline §2 (do not reword).
# ---------------------------------------------------------------------------
HERO_SUB = (
    "Every code that works right now, checked today. Copy a code, redeem it "
    "on HoYoverse's official page, and your rewards arrive in your in-game mail."
)
# {N} is replaced in render() with the live active-code count (numeral),
# so the intro stays in sync when the list changes.
LIST_INTRO_LIVE = (
    "{N} Genshin codes are working right now. The three livestream codes at "
    "the top expire December 7 at 04:00 UTC — claim them first."
)
LIST_INTRO_POST = (
    "{N} Genshin codes are working right now. The three livestream codes "
    "from December 4 expired on December 7 — the next batch arrives with the "
    "Version 7.4 stream in January."
)
HOWTO_INTRO = (
    "Two ways to redeem: the official website, or in-game. iPhone and iPad "
    "players must use the website — the in-game box does not appear on iOS."
)
TRUST_COPY = (
    "No website can generate Primogems. If a page asks for your HoYoverse "
    "password, your UID, or a verification code, close it — that is a scam. "
    "This site never asks for your login, and every Redeem button on this "
    "page goes to HoYoverse's own redemption page."
)
VERSION_STRIP = (
    "Version 7.3 launched on December 16, 2026 and is live now. Two new "
    "five-star characters arrived with it: Anastasya, the Tsaritsa, and Danica, her head maid — on "
    "banners from December 16 to January 5. Nicole and Varka return in the "
    "second half, January 6 to 26."
)
EXPIRED_TEASER_LIVE = (
    "ARCHONSANSWERS ended November 28, 2026. The Version 7.2 livestream "
    "codes ended October 26, 2026."
)
EXPIRED_TEASER_POST = (
    "The three Version 7.3 livestream codes ended December 7, 2026. "
    "ARCHONSANSWERS ended November 28, 2026. The Version 7.2 livestream "
    "codes ended October 26, 2026."
)

FAQ = [
    (
        "Are these Genshin Impact codes still working?",
        "Yes — every code on this page was checked on {{CHECKED_LONG}}. Codes "
        "that stop working move to the expired list the same day we catch "
        "them. Livestream codes expire fastest, usually within three days of "
        "the stream.",
    ),
    (
        "How do I redeem a Genshin Impact code?",
        "Two ways: on HoYoverse's official redemption page (log in, pick your "
        "server, paste the code), or in-game through the Paimon menu → "
        "Settings → Account → Redeem Code. Rewards arrive in your in-game "
        "mail — claim them within 30 days. iPhone and iPad players must use "
        "the website. Full steps: /how-to-redeem/",
    ),
    (
        "What is the newest Genshin Impact code?",
        "GS73XIABBB, posted by HoYoverse on December 9, 2026. It gives "
        "30,000 Mora, 3 Hero's Wit and 5 Mystic Enhancement Ore — no "
        "Primogems. {{TRIO_LINE}}",
    ),
    (
        "When do new Genshin Impact codes come out?",
        "Three codes arrive with each version's Special Program livestream, "
        "roughly every six weeks. The next stream is expected around January "
        "15, 2027, for Version 7.4 — HoYoverse has not announced it yet. A "
        "few extra codes appear between streams from creators and events.",
    ),
    (
        "Why is my Genshin code not working?",
        "The usual reasons: the code expired, it was already used on this "
        "account (each code works once), the wrong server is selected, or the "
        "account is too new. Copy the code exactly as shown, with no extra "
        "spaces. Full checklist: /how-to-redeem/",
    ),
    (
        "Do I need Adventure Rank 10 to redeem codes?",
        "Most code lists say yes, and that is the practical rule. HoYoverse's "
        "own redemption page does not state an Adventure Rank — it only asks "
        "for a created character and a linked account. If you are below Rank "
        "10 and a code fails, that is the most likely reason.",
    ),
    (
        "Can I get free Primogems without codes?",
        "Yes. Daily commissions, events, the Spiral Abyss, achievements and "
        "exploration all pay Primogems every version. Codes are a small bonus "
        "on top. The full list of ways to earn them: /free-primogems/",
    ),
    (
        "Is this site affiliated with HoYoverse?",
        "No. This is a fan-run site. It is not affiliated with, endorsed "
        "by, or connected to HoYoverse or Genshin Impact. Every Redeem button "
        "goes to HoYoverse's own redemption page, and this site never asks "
        "for your login, UID or password.",
    ),
]


def faq_for(checked_long, trio_active):
    """Hub FAQ with the checked date and the 7.3 trio wording resolved
    from the build clock, so a Dec 6 build never claims the trio expired
    and the checked date never goes stale on later rebuilds."""
    trio_line = (
        "The three Version 7.3 livestream codes expire on December 7, "
        "2026, at 04:00 UTC."
        if trio_active else
        "The three Version 7.3 livestream codes expired on December 7, 2026."
    )
    return [
        (q, a.replace("{{CHECKED_LONG}}", checked_long)
              .replace("{{TRIO_LINE}}", trio_line))
        for q, a in FAQ
    ]


MONTHS = [
    "January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December",
]
MONTHS_SHORT = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul",
    "Aug", "Sep", "Oct", "Nov", "Dec",
]


def parse_expiry(entry):
    """Return the expiry as an aware UTC datetime, or None if unpublished.

    Date-only values (e.g. "2026-12-30") mean end of that day UTC.
    """
    raw = entry.get("expiry_utc")
    if not raw:
        return None
    if len(raw) == 10:  # date only
        y, m, d = (int(x) for x in raw.split("-"))
        return datetime(y, m, d, 23, 59, 59, tzinfo=timezone.utc)
    return datetime.fromisoformat(raw.replace("Z", "+00:00"))


def parse_as_of(value):
    if value is None:
        return datetime.now(timezone.utc)
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def fmt_date_long(dt):
    dt = dt.astimezone(PKT)
    return f"{MONTHS[dt.month - 1]} {dt.day}, {dt.year}"


def fmt_date_short(dt):
    dt = dt.astimezone(PKT)
    return f"{MONTHS_SHORT[dt.month - 1]} {dt.day}, {dt.year}"


def added_label(entry):
    raw = entry.get("added_date", "")
    if raw == "long-running":
        return "Long-running"
    if len(raw) == 10:
        y, m, d = (int(x) for x in raw.split("-"))
        return f"Added {MONTHS_SHORT[m - 1]} {d}"
    return raw


def expiry_chip(entry):
    """3-state expiry chip text (outline §2.9)."""
    state = entry.get("expiry_state")
    exp = parse_expiry(entry)
    if state == "official" and exp is not None:
        return f"Expires {fmt_date_long(exp)}, 04:00 UTC — official deadline"
    if state == "creator-stated" and exp is not None:
        if entry.get("expiry_precision") == "date":
            return f"Expires {fmt_date_long(exp)}"
        return f"Expires {fmt_date_long(exp)}, {exp.strftime('%H:%M')} UTC"
    return "No expiry published"


def load_data():
    with open(DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


def classify(codes, as_of):
    """Split into (active, expired) by clock. Prune runs on every build."""
    active, expired = [], []
    for entry in codes:
        exp = parse_expiry(entry)
        if entry.get("status") == "expired" or (exp is not None and exp <= as_of):
            expired.append(entry)
        else:
            active.append(entry)
    return active, expired

# ---------------------------------------------------------------------------
# HTML template — Direction A "Starry Night". Tokens {{LIKE_THIS}} are
# replaced by render(). No template code from the other 3 sites was reused.
# ---------------------------------------------------------------------------
TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-6FQND3GT3R"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-6FQND3GT3R');
</script>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{TITLE}}</title>
<meta name="description" content="{{META_DESC}}">
<meta name="robots" content="index, follow">
<link rel="icon" type="image/png" href="/assets/favicon.png">
<link rel="apple-touch-icon" href="/assets/favicon.png">
<link rel="canonical" href="https://freegenshincodes.com/">
<meta name="theme-color" content="#0D1226">
<meta property="og:type" content="website">
<meta property="og:title" content="{{TITLE}}">
<meta property="og:description" content="{{META_DESC}}">
<meta property="og:url" content="https://freegenshincodes.com/">
<meta property="og:image" content="https://freegenshincodes.com/assets/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Free Genshin Codes — all active redeem codes">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{{TITLE}}">
<meta name="twitter:description" content="{{META_DESC}}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700&family=Playfair+Display:wght@600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
<script type="application/ld+json">{{FAQ_JSON}}</script>
<script type="application/ld+json">{{ITEMLIST_JSON}}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite","name":"Free Genshin Codes","url":"https://freegenshincodes.com/"}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"Organization","name":"Free Genshin Codes","url":"https://freegenshincodes.com/"}</script>
<style>
:root{--bg:#0D1226;--panel:#141B3D;--gold:#D8B56D;--ink:#F4F1E6;--peri:#8FA3D9;--aqua:#A8D8EA;--line:rgba(216,181,109,.28);--line-soft:rgba(143,163,217,.22)}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--ink);font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.6;font-size:16px}
a{color:var(--aqua);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:1060px;margin:0 auto;padding:0 18px}
header.site{border-bottom:1px solid var(--line)}
.nav{display:flex;align-items:center;gap:10px;padding:16px 0;flex-wrap:wrap}
.brand{font-family:Cinzel,Georgia,serif;font-weight:700;font-size:19px;letter-spacing:.06em;color:var(--gold);white-space:nowrap}
.brand .star{color:var(--aqua)}
nav.links{margin-left:auto;display:flex;gap:18px;flex-wrap:wrap;font-size:14px}
nav.links a{color:var(--peri)}
nav.links a:hover{color:var(--gold)}
.hero{position:relative;text-align:center;padding:52px 18px 10px;overflow:hidden;
background-image:radial-gradient(1.5px 1.5px at 12% 22%,#fff 50%,transparent 51%),radial-gradient(1px 1px at 32% 68%,#fff 50%,transparent 51%),radial-gradient(1.5px 1.5px at 52% 12%,#fff 50%,transparent 51%),radial-gradient(1px 1px at 68% 38%,#fff 50%,transparent 51%),radial-gradient(2px 2px at 84% 62%,#fff 50%,transparent 51%),radial-gradient(1px 1px at 92% 18%,#fff 50%,transparent 51%),radial-gradient(1.5px 1.5px at 6% 78%,#fff 50%,transparent 51%),radial-gradient(1px 1px at 44% 88%,#fff 50%,transparent 51%),radial-gradient(1.5px 1.5px at 76% 88%,#fff 50%,transparent 51%),radial-gradient(1px 1px at 24% 42%,#fff 50%,transparent 51%);
background-color:#0B0F20}
.hero .bigstar{font-size:44px;color:var(--gold);line-height:1;text-shadow:0 0 26px rgba(216,181,109,.65)}
.hero h1{font-family:Cinzel,Georgia,serif;font-size:clamp(28px,4.6vw,44px);line-height:1.15;margin:12px 0 14px}
.pill{display:inline-block;font-size:13px;font-weight:600;color:var(--gold);border:1px solid var(--gold);border-radius:999px;padding:5px 14px;background:rgba(216,181,109,.1)}
.hero .sub{max-width:640px;margin:14px auto 0;color:var(--peri);font-size:16px}
.totals{margin-top:12px;font-size:17px;font-weight:600;color:var(--ink)}
.totals b{color:var(--gold)}
section{padding:26px 0 6px}
h2.sec{font-family:Cinzel,Georgia,serif;font-size:22px;color:var(--gold);margin-bottom:4px}
.sec-sub{color:var(--peri);font-size:14px;margin-bottom:14px}
.trio{border:1px solid var(--gold);border-radius:14px;padding:18px;background:linear-gradient(180deg,rgba(216,181,109,.09),rgba(20,27,61,.6))}
.trio h2{font-family:Cinzel,Georgia,serif;font-size:19px;color:var(--gold)}
.trio .exp{display:inline-block;margin:8px 0 4px;font-size:13px;font-weight:600;color:var(--aqua);border:1px solid rgba(168,216,234,.5);border-radius:999px;padding:4px 12px;background:rgba(168,216,234,.08)}
.trio .count{font-family:"JetBrains Mono",ui-monospace,monospace;font-size:15px;color:var(--ink);margin:6px 0 2px}
.trio .note{color:var(--peri);font-size:14px}
.trio-rows{display:grid;gap:10px;margin-top:12px}
.notice{border:1px solid var(--line);border-radius:14px;padding:18px;background:var(--panel)}
.notice h2{font-family:Cinzel,Georgia,serif;font-size:19px;color:var(--gold)}
.notice p{color:var(--peri);font-size:14px;margin-top:6px}
.cards{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}
@media(max-width:640px){.cards{grid-template-columns:1fr}}
.card{background:var(--panel);border:1px solid var(--line-soft);border-radius:14px;padding:16px}
.card code{font-family:"JetBrains Mono",ui-monospace,monospace;font-size:17px;font-weight:600;color:var(--gold);letter-spacing:.02em;word-break:break-all}
.card .rewards{margin:8px 0 4px;font-size:14px;color:var(--ink)}
.card .meta{font-size:12.5px;color:var(--peri)}
.chip{display:inline-block;font-size:12px;font-weight:600;padding:3px 10px;border-radius:999px;margin-top:10px;border:1px solid rgba(168,216,234,.5);color:var(--aqua);background:rgba(168,216,234,.08)}
.chip.warn{border-color:rgba(216,181,109,.6);color:var(--gold);background:rgba(216,181,109,.1)}
.card .flag{font-size:13px;color:var(--gold);margin-top:8px}
.card .actions{display:flex;gap:8px;margin-top:14px}
.btn{font-family:Inter,system-ui,sans-serif;font-size:13.5px;font-weight:700;padding:9px 16px;border-radius:9px;border:0;cursor:pointer}
.btn-copy{background:var(--gold);color:#0D1226}
.btn-copy:hover{filter:brightness(1.08)}
.btn-redeem{background:transparent;color:var(--aqua);border:1px solid var(--aqua)}
.btn-redeem:hover{background:rgba(168,216,234,.1)}
.steps{counter-reset:step;list-style:none;margin-top:10px}
.steps li{counter-increment:step;padding:10px 0 10px 44px;position:relative;border-top:1px solid var(--line-soft)}
.steps li::before{content:counter(step);position:absolute;left:0;top:10px;width:28px;height:28px;border-radius:50%;background:rgba(216,181,109,.15);border:1px solid var(--gold);color:var(--gold);font-weight:700;font-size:14px;display:flex;align-items:center;justify-content:center}
.trust{border:1px solid var(--gold);border-radius:14px;padding:18px;background:rgba(216,181,109,.07)}
.trust h2{font-family:Cinzel,Georgia,serif;font-size:19px;color:var(--gold)}
.trust p{margin-top:8px;font-size:15px}
.strip{border-left:3px solid var(--gold);padding:4px 0 4px 16px}
.strip h2{font-family:Cinzel,Georgia,serif;font-size:19px;color:var(--gold)}
.strip p{margin-top:6px;color:var(--peri);font-size:14.5px}
.faq-item{border-top:1px solid var(--line-soft);padding:16px 0}
.faq-item h3{font-size:16.5px;margin-bottom:6px}
.faq-item p{color:var(--peri);font-size:14.5px}
footer.site{border-top:1px solid var(--line);margin-top:34px;padding:26px 0 40px;color:var(--peri);font-size:13.5px}
footer.site .flinks{display:flex;gap:18px;flex-wrap:wrap;margin-top:12px}
</style>
</head>
<body>
<!-- Built {{BUILD_AS_OF}} · state: {{BUILD_STATE}} · {{TOTAL_CODES}} active codes · {{TOTAL_PRIMOGEMS}} Primogems -->
<header class="site"><div class="wrap"><div class="nav">
<span class="brand"><span class="star">&#10022;</span> FREE GENSHIN CODES</span>
<nav class="links"><a href="/">Codes</a><a href="/livestream-codes/">Livestream Codes</a><a href="/how-to-redeem/">How to Redeem</a><a href="/free-primogems/">Free Primogems</a><a href="/how-we-check/">How We Check</a></nav>
</div></div></header>

<main>
<div class="hero">
<div class="bigstar">&#10022;</div>
<h1>Genshin Codes — All Active Free Redeem Codes</h1>
<span class="pill">&#10003; Checked {{CHECKED_PILL}}</span>
<p class="totals"><b>{{TOTAL_CODES}} active codes</b> &middot; <b>{{TOTAL_PRIMOGEMS}} Primogems</b> right now</p>
</div>

<div class="wrap">
<section>
<h2 class="sec">Active codes</h2>
<p class="sec-sub">{{LIST_INTRO}}</p>
<h2 class="sec" style="font-size:17px;margin-top:18px">Primogem codes</h2>
<div class="cards">{{PRIMOGEM_CARDS}}</div>
<h2 class="sec" style="font-size:17px;margin-top:22px">Mora &amp; materials codes</h2>
<div class="cards">{{MORA_CARDS}}</div>
</section>

<section>{{LIVESTREAM_BLOCK}}</section>

<section>
<h2 class="sec">How to redeem a code</h2>
<p class="sec-sub">{{HOWTO_INTRO}}</p>
<ol class="steps">
<li>Open HoYoverse's official redemption page and log in.</li>
<li>Pick the server your character is on.</li>
<li>Paste the code and confirm. Your rewards arrive in your in-game mail — claim them within 30 days.</li>
</ol>
<p style="margin-top:12px;font-size:14.5px;color:var(--peri)">In-game: Paimon menu &rarr; Settings &rarr; Account &rarr; Redeem Code &rarr; Exchange.</p>
<p style="margin-top:10px"><a href="/how-to-redeem/">Full steps, screenshots and what to do when a code does not work &rarr;</a></p>
</section>

<section>
<div class="trust">
<h2>A quick warning</h2>
<p>{{TRUST_COPY}}</p>
</div>
</section>

<section>
<div class="strip">
<h2>Version 7.3 &mdash; &ldquo;The World She Loves&rdquo;</h2>
<p>{{VERSION_STRIP}} <a href="/livestream-codes/">Stream recap &rarr;</a></p>
</div>
</section>

<section>
<h2 class="sec">Questions, answered</h2>
{{FAQ_HTML}}
</section>

<section>
<h2 class="sec">Recently expired</h2>
<p class="sec-sub">{{EXPIRED_TEASER}} <a href="/livestream-codes/">Expired trios, with dates &rarr;</a></p>
</section>
</div>
</main>

<footer class="site"><div class="wrap">
<p>Free Genshin Codes is a fan-run site. It is not affiliated with, endorsed by, or connected to HoYoverse or Genshin Impact. Codes belong to HoYoverse.</p>
<p style="margin-top:8px">Contact: <a href="mailto:{{CONTACT_EMAIL}}">{{CONTACT_EMAIL}}</a></p>
<div class="flinks"><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/privacy/">Privacy</a><a href="/how-we-check/">How We Check</a></div>
</div></footer>

<script>
(function(){
  function copyText(text, btn){
    function done(){ var old=btn.textContent; btn.textContent="Copied"; setTimeout(function(){ btn.textContent=old; }, 2000); }
    if(navigator.clipboard && navigator.clipboard.writeText){
      navigator.clipboard.writeText(text).then(done, function(){ fallback(); });
    } else { fallback(); }
    function fallback(){
      var ta=document.createElement("textarea");
      ta.value=text; ta.style.position="fixed"; ta.style.opacity="0";
      document.body.appendChild(ta); ta.select();
      try{ document.execCommand("copy"); done(); }catch(e){}
      document.body.removeChild(ta);
    }
  }
  document.querySelectorAll(".btn-copy").forEach(function(btn){
    btn.addEventListener("click", function(){ copyText(btn.getAttribute("data-code"), btn); });
  });
  var cd=document.getElementById("trio-countdown");
  if(cd){
    var target=new Date("2026-12-07T04:00:00Z").getTime();
    function tick(){
      var diff=target-Date.now();
      if(diff<=0){ cd.textContent="Expired — these codes ended at 04:00 UTC, Dec 7, 2026."; return; }
      var h=Math.floor(diff/3600000), m=Math.floor(diff%3600000/60000), s=Math.floor(diff%60000/1000);
      cd.textContent="Expires in "+h+"h "+m+"m "+s+"s — Dec 7, 04:00 UTC";
    }
    tick(); setInterval(tick, 1000);
  }
})();
</script>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------
def card_html(entry):
    chip = expiry_chip(entry)
    chip_class = "chip" if entry.get("expiry_state") != "not-published" else "chip warn"
    flag = ""
    if entry.get("disputed") and entry.get("dispute_note"):
        flag = f'<p class="flag">{entry["dispute_note"]}</p>'
    elif entry.get("note"):
        flag = f'<p class="flag">{entry["note"]}</p>'
    return (
        f'<article class="card">'
        f'<code>{entry["code"]}</code>'
        f'<p class="rewards">{entry["rewards_text"]}</p>'
        f'<p class="meta">{added_label(entry)}</p>'
        f'<span class="{chip_class}">{chip}</span>'
        f"{flag}"
        f'<div class="actions">'
        f'<button class="btn btn-copy" data-code="{entry["code"]}" type="button">Copy</button>'
        f'<a class="btn btn-redeem" href="{REDEEM_URL}" target="_blank" rel="noopener">Redeem &rarr;</a>'
        f"</div></article>"
    )


def livestream_block(trio_active, trio_entries):
    if trio_active:
        rows = "".join(
            f'<div class="trio-rows"><div class="card" style="background:rgba(13,18,38,.7)">'
            f'<code>{e["code"]}</code>'
            f'<p class="rewards">{e["rewards_text"]}</p>'
            f'<div class="actions"><button class="btn btn-copy" data-code="{e["code"]}" type="button">Copy</button>'
            f'<a class="btn btn-redeem" href="{REDEEM_URL}" target="_blank" rel="noopener">Redeem &rarr;</a></div>'
            f"</div></div>"
            for e in trio_entries
        )
        return (
            '<div class="trio">'
            "<h2>&#10022; Version 7.3 Livestream Codes</h2>"
            '<span class="exp">Expires Dec 7, 2026, 04:00 UTC — official deadline</span>'
            '<p class="count" id="trio-countdown">Expires in … — Dec 7, 04:00 UTC</p>'
            f"{rows}"
            '<p class="note" style="margin-top:10px"><a href="/livestream-codes/">All livestream codes and the next stream &rarr;</a></p>'
            "</div>"
        )
    return (
        '<div class="notice">'
        "<h2>&#10022; Version 7.3 Livestream Codes</h2>"
        "<p>The three Version 7.3 livestream codes expired on "
        "December 7, 2026, at 04:00 UTC. The next Special Program is expected "
        "around January 15, 2027, for Version 7.4 — HoYoverse has not "
        "announced it yet. "
        '<a href="/livestream-codes/">All livestream codes and the next stream &rarr;</a></p>'
        "</div>"
    )


def faq_html(faq=None):
    import html as _html
    parts = []
    for q, a in (faq if faq is not None else FAQ):
        parts.append(
            f'<div class="faq-item"><h3>{_html.escape(q)}</h3>'
            f"<p>{_html.escape(a)}</p></div>"
        )
    return "".join(parts)


def faq_json_ld(faq=None):
    data = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in (faq if faq is not None else FAQ)
        ],
    }
    return json.dumps(data, ensure_ascii=False)


def itemlist_json_ld(active_ordered):
    items = []
    for i, entry in enumerate(active_ordered, start=1):
        items.append(
            {
                "@type": "ListItem",
                "position": i,
                "name": entry["code"],
                "description": f"{entry['rewards_text']}. {expiry_chip(entry)}.",
            }
        )
    data = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Active Genshin Impact redeem codes",
        "itemListElement": items,
    }
    return json.dumps(data, ensure_ascii=False)


def render(as_of):
    data = load_data()
    active, expired = classify(data["codes"], as_of)
    primo = [c for c in active if c["rewards"]["primogems"] > 0]
    mora = [c for c in active if c["rewards"]["primogems"] == 0]
    total_primo = sum(c["rewards"]["primogems"] for c in active)
    trio_entries = [c for c in active if c["code"] in TRIO_CODES]
    trio_active = len(trio_entries) == 3

    checked_short = fmt_date_short(as_of)
    checked_long = fmt_date_long(as_of)
    month_year = f"{MONTHS[as_of.month - 1]} {as_of.year}"
    title = f"Genshin Codes — All Active Redeem Codes ({month_year})"
    meta_desc = (
        f"{len(active)} active Genshin codes — {total_primo} free "
        f"Primogems. Copy a code, redeem it on HoYoverse's official "
        f"page. Checked {checked_long}."
    )
    state = (
        "trio live (expires Dec 7 04:00 UTC)"
        if trio_active
        else "trio expired Dec 7 04:00 UTC"
    )
    list_intro = (LIST_INTRO_LIVE if trio_active else LIST_INTRO_POST).replace("{N}", str(len(active)))
    expired_teaser = EXPIRED_TEASER_LIVE if trio_active else EXPIRED_TEASER_POST
    faq = faq_for(checked_long, trio_active)
    totals_line = f"{len(active)} active codes · {total_primo} Primogems right now"

    html = TEMPLATE
    for token, value in {
        "{{TITLE}}": title,
        "{{META_DESC}}": meta_desc,
        "{{CHECKED_PILL}}": checked_short,
        "{{CHECKED_LONG}}": checked_long,
        "{{TOTAL_CODES}}": str(len(active)),
        "{{TOTAL_PRIMOGEMS}}": str(total_primo),
        "{{TOTALS_LINE}}": totals_line,
        "{{HERO_SUB}}": HERO_SUB,
        "{{LIST_INTRO}}": list_intro,
        "{{LIVESTREAM_BLOCK}}": livestream_block(trio_active, trio_entries),
        "{{PRIMOGEM_CARDS}}": "".join(card_html(c) for c in primo),
        "{{MORA_CARDS}}": "".join(card_html(c) for c in mora),
        "{{HOWTO_INTRO}}": HOWTO_INTRO,
        "{{TRUST_COPY}}": TRUST_COPY,
        "{{VERSION_STRIP}}": VERSION_STRIP,
        "{{EXPIRED_TEASER}}": expired_teaser,
        "{{FAQ_HTML}}": faq_html(faq),
        "{{FAQ_JSON}}": faq_json_ld(faq),
        "{{ITEMLIST_JSON}}": itemlist_json_ld(primo + mora),
        "{{CONTACT_EMAIL}}": CONTACT_EMAIL,
        "{{BUILD_AS_OF}}": as_of.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "{{BUILD_STATE}}": state,
    }.items():
        html = html.replace(token, value)
    return html, {
        "as_of": as_of,
        "state": state,
        "active": active,
        "expired": expired,
        "primo": primo,
        "mora": mora,
        "total_primogems": total_primo,
        "trio_active": trio_active,
    }


def write_sitemap(out_dir, as_of):
    lastmod = as_of.astimezone(PKT).strftime("%Y-%m-%d")
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"  <url><loc>{DOMAIN}/</loc><lastmod>{lastmod}</lastmod>"
        "<changefreq>daily</changefreq><priority>1.0</priority></url>\n"
        f"  <url><loc>{DOMAIN}/how-to-redeem/</loc><lastmod>{lastmod}</lastmod>"
        "<changefreq>monthly</changefreq><priority>0.8</priority></url>\n"
        f"  <url><loc>{DOMAIN}/livestream-codes/</loc><lastmod>{lastmod}</lastmod>"
        "<changefreq>monthly</changefreq><priority>0.8</priority></url>\n"
        f"  <url><loc>{DOMAIN}/free-primogems/</loc><lastmod>{lastmod}</lastmod>"
        "<changefreq>monthly</changefreq><priority>0.8</priority></url>\n"
        f"  <url><loc>{DOMAIN}/how-we-check/</loc><lastmod>{lastmod}</lastmod>"
        "<changefreq>monthly</changefreq><priority>0.8</priority></url>\n"
        f"  <url><loc>{DOMAIN}/about/</loc><lastmod>{lastmod}</lastmod>"
        "<changefreq>monthly</changefreq><priority>0.6</priority></url>\n"
        f"  <url><loc>{DOMAIN}/contact/</loc><lastmod>{lastmod}</lastmod>"
        "<changefreq>monthly</changefreq><priority>0.6</priority></url>\n"
        f"  <url><loc>{DOMAIN}/privacy/</loc><lastmod>{lastmod}</lastmod>"
        "<changefreq>monthly</changefreq><priority>0.6</priority></url>\n"
        "</urlset>\n"
    )
    with open(os.path.join(out_dir, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(xml)


def write_robots(out_dir):
    with open(os.path.join(out_dir, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap.xml\n")


def write_cname(out_dir):
    # GitHub Pages custom domain. Written on every build so the domain
    # binding survives rebuilds (the Pages API refuses to set a custom
    # domain before its certificate exists, so the CNAME file is the route).
    with open(os.path.join(out_dir, "CNAME"), "w", encoding="utf-8") as f:
        f.write("freegenshincodes.com\n")


def main():
    parser = argparse.ArgumentParser(description="Build freegenshincodes.com homepage")
    parser.add_argument("--as-of", default=None,
                        help="Effective build time, ISO UTC (default: now). "
                             "Go-live was Dec 6 with the live clock; --as-of "
                             "is for testing the post-deadline state.")
    parser.add_argument("--out-dir", default=REPO_ROOT)
    args = parser.parse_args()

    as_of = parse_as_of(args.as_of)
    html, info = render(as_of)
    out_path = os.path.join(args.out_dir, "index.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    write_sitemap(args.out_dir, as_of)
    write_robots(args.out_dir)
    write_cname(args.out_dir)

    pruned_now = [
        c["code"] for c in info["expired"]
        if c.get("status") == "active" and parse_expiry(c) is not None
        and parse_expiry(c) <= as_of
    ]
    print(f"as-of (UTC): {as_of.strftime('%Y-%m-%dT%H:%M:%SZ')}")
    print(f"state: {info['state']}")
    print(f"active codes: {len(info['active'])} "
          f"({len(info['primo'])} Primogem + {len(info['mora'])} Mora/materials)")
    print(f"total Primogems: {info['total_primogems']}")
    print(f"pruned by clock at this build: {pruned_now or 'none'}")
    print(f"expired in archive: {[c['code'] for c in info['expired']]}")
    print(f"wrote: {out_path}")

    howto_html, howto_info = render_howto()
    howto_dir = os.path.join(args.out_dir, "how-to-redeem")
    os.makedirs(howto_dir, exist_ok=True)
    howto_path = os.path.join(howto_dir, "index.html")
    with open(howto_path, "w", encoding="utf-8") as f:
        f.write(howto_html)
    print(f"wrote: {howto_path}")
    print(f"how-to-redeem FAQ questions: {howto_info['faq_count']}")

    live_html, live_info = render_livestream(as_of)
    live_dir = os.path.join(args.out_dir, "livestream-codes")
    os.makedirs(live_dir, exist_ok=True)
    live_path = os.path.join(live_dir, "index.html")
    with open(live_path, "w", encoding="utf-8") as f:
        f.write(live_html)
    print(f"wrote: {live_path}")
    print(f"livestream-codes FAQ questions: {live_info['faq_count']}")

    primo_html, primo_info = render_primogems()
    primo_dir = os.path.join(args.out_dir, "free-primogems")
    os.makedirs(primo_dir, exist_ok=True)
    primo_path = os.path.join(primo_dir, "index.html")
    with open(primo_path, "w", encoding="utf-8") as f:
        f.write(primo_html)
    print(f"wrote: {primo_path}")
    print(f"free-primogems FAQ questions: {primo_info['faq_count']}")

    check_html, check_info = render_check(as_of)
    check_dir = os.path.join(args.out_dir, "how-we-check")
    os.makedirs(check_dir, exist_ok=True)
    check_path = os.path.join(check_dir, "index.html")
    with open(check_path, "w", encoding="utf-8") as f:
        f.write(check_html)
    print(f"wrote: {check_path}")
    print(f"how-we-check FAQ questions: {check_info['faq_count']}")

    for slug, renderer in (("about", render_about),
                           ("contact", render_contact),
                           ("privacy", render_privacy)):
        page_html = renderer()
        page_dir = os.path.join(args.out_dir, slug)
        os.makedirs(page_dir, exist_ok=True)
        page_path = os.path.join(page_dir, "index.html")
        with open(page_path, "w", encoding="utf-8") as f:
            f.write(page_html)
        print(f"wrote: {page_path}")


# ---------------------------------------------------------------------------
# /how-to-redeem/ — second page. Step-by-step instruction page with a real
# screenshot (Method 1) + styled step diagrams (Methods 2-3) + error table.
# A DIFFERENT shape from the hub's card list, same Direction A tokens.
# Method 1 uses a real screenshot of HoYoverse's official redemption page,
# captured Dec 6, 2026 in the owner's Chrome (logged-out view) at
# assets/redeem-official-page.png. Methods 2-3 remain CSS diagrams of the
# in-game menu path, labelled as diagrams — never presented as screenshots.
#
# Steps verified Dec 6, 2026 against the official gift page
# (genshin.hoyoverse.com/en/gift — the 6 rules) and Prydwen's how-to
# (website 4 steps, PC 4 steps, Android 4 steps, iOS routed to website).
# Website steps here are 5 (Game8's structure: open page + log in split
# out), content identical to Prydwen's verified steps.
# ---------------------------------------------------------------------------
HOWTO_FAQ = [
    (
        "Where is the official page to redeem a Genshin code?",
        "HoYoverse's official redemption page: genshin.hoyoverse.com/en/gift. "
        "Log in, pick your server, paste the code and select Redeem. Only use "
        "the official page — this site never asks for your login.",
    ),
    (
        "Can I redeem codes in-game on iPhone or iPad?",
        "No. The in-game Redeem Code box does not appear on iOS, so iPhone "
        "and iPad players must use the official website.",
    ),
    (
        "Do I need Adventure Rank 10 to redeem a code?",
        "Most guides say yes, and that is the practical rule to follow. "
        "HoYoverse's own redemption page does not state an Adventure Rank — "
        "it only asks for a created character and a linked account. If you "
        "are below Rank 10 and a code fails, that is the most likely reason. "
        "Read how we check codes.",
    ),
    (
        "Why is my code not working?",
        "The usual reasons: it expired, it was already used on this account, "
        "the wrong server is selected, or there is no character on that "
        "server. Work through the error table above — and copy the code "
        "exactly as shown, with no extra spaces.",
    ),
    (
        "How long do I have to claim my rewards?",
        "Rewards arrive in your in-game mail, and mail is valid for 30 days "
        "by default. Log in and claim them as soon as you can — once mail "
        "expires, the rewards are gone.",
    ),
    (
        "Can I use the same code again on another server?",
        "Treat each code as one use. HoYoverse says each code can only be "
        "used once, and sources disagree about whether it works again on "
        "another server — so don't count on it.",
    ),
]

HOWTO_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-6FQND3GT3R"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-6FQND3GT3R');
</script>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>How to Redeem Genshin Impact Codes (Website &amp; In-Game)</title>
<meta name="description" content="Redeem Genshin Impact codes on HoYoverse's official page or in-game on PC and Android. iPhone and iPad must use the website — steps and fixes inside.">
<meta name="robots" content="index, follow">
<link rel="icon" type="image/png" href="/assets/favicon.png">
<link rel="apple-touch-icon" href="/assets/favicon.png">
<link rel="canonical" href="https://freegenshincodes.com/how-to-redeem/">
<meta name="theme-color" content="#0D1226">
<meta property="og:type" content="website">
<meta property="og:title" content="How to Redeem Genshin Impact Codes (Website &amp; In-Game)">
<meta property="og:description" content="Redeem Genshin Impact codes on HoYoverse's official page or in-game — step by step, with fixes for codes that don't work.">
<meta property="og:url" content="https://freegenshincodes.com/how-to-redeem/">
<meta property="og:image" content="https://freegenshincodes.com/assets/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Free Genshin Codes — all active redeem codes">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="How to Redeem Genshin Impact Codes (Website &amp; In-Game)">
<meta name="twitter:description" content="Redeem Genshin Impact codes on HoYoverse's official page or in-game — step by step, with fixes for codes that don't work.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700&family=Playfair+Display:wght@600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
<script type="application/ld+json">{{FAQ_JSON}}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Home","item":"https://freegenshincodes.com/"},{"@type":"ListItem","position":2,"name":"How to Redeem Genshin Impact Codes","item":"https://freegenshincodes.com/how-to-redeem/"}]}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite","name":"Free Genshin Codes","url":"https://freegenshincodes.com/"}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"Organization","name":"Free Genshin Codes","url":"https://freegenshincodes.com/"}</script>
<style>
:root{--bg:#0D1226;--panel:#141B3D;--gold:#D8B56D;--ink:#F4F1E6;--peri:#8FA3D9;--aqua:#A8D8EA;--line:rgba(216,181,109,.28);--line-soft:rgba(143,163,217,.22)}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--ink);font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.6;font-size:16px}
a{color:var(--aqua);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:860px;margin:0 auto;padding:0 18px}
header.site{border-bottom:1px solid var(--line)}
.nav{display:flex;align-items:center;gap:10px;padding:16px 0;flex-wrap:wrap}
.brand{font-family:Cinzel,Georgia,serif;font-weight:700;font-size:19px;letter-spacing:.06em;color:var(--gold);white-space:nowrap}
.brand .star{color:var(--aqua)}
nav.links{margin-left:auto;display:flex;gap:18px;flex-wrap:wrap;font-size:14px}
nav.links a{color:var(--peri)}
nav.links a:hover{color:var(--gold)}
.crumb{font-size:13px;color:var(--peri);padding:18px 0 0}
.crumb a{color:var(--peri)}
.pagehead{padding:20px 0 8px;border-bottom:1px solid var(--line)}
.pagehead h1{font-family:Cinzel,Georgia,serif;font-size:clamp(26px,4.4vw,38px);line-height:1.18;color:var(--ink)}
.pagehead .sub{color:var(--peri);margin-top:10px;max-width:640px}
.reviewed{font-size:12.5px;color:var(--peri);margin-top:10px}
.chip-link{display:inline-block;margin-top:16px;font-size:14px;font-weight:600;color:var(--aqua);border:1px solid rgba(168,216,234,.5);border-radius:999px;padding:8px 16px;background:rgba(168,216,234,.08)}
.chip-link:hover{background:rgba(168,216,234,.16);text-decoration:none}
section{padding:28px 0 4px}
h2.sec{font-family:Cinzel,Georgia,serif;font-size:22px;color:var(--gold);margin-bottom:4px}
.sec-sub{color:var(--peri);font-size:14.5px;margin-bottom:14px}
.method{border:1px solid var(--line-soft);border-radius:14px;padding:20px;background:var(--panel)}
.method + .method{margin-top:16px}
.method h3{font-family:Cinzel,Georgia,serif;font-size:18px;color:var(--gold)}
.method .lede{color:var(--peri);font-size:14.5px;margin:6px 0 4px}
.steps{counter-reset:step;list-style:none;margin-top:8px}
.steps li{counter-increment:step;padding:12px 0 12px 46px;position:relative;border-top:1px solid var(--line-soft)}
.steps li:first-child{border-top:0}
.steps li::before{content:counter(step);position:absolute;left:0;top:12px;width:28px;height:28px;border-radius:50%;background:rgba(216,181,109,.15);border:1px solid var(--gold);color:var(--gold);font-weight:700;font-size:14px;display:flex;align-items:center;justify-content:center}
.steps li b{display:block;font-size:15.5px}
.steps li span{color:var(--peri);font-size:14px}
.diagram{margin-top:16px;border:1px dashed rgba(216,181,109,.55);border-radius:12px;padding:16px;background:rgba(13,18,38,.7)}
.diagram .cap{font-size:11.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--peri);margin-bottom:12px}
.shot{margin-top:16px}
.shot img{display:block;width:100%;max-width:670px;height:auto;border:1px solid var(--line-soft);border-radius:12px}
.shot .cap{font-size:13px;color:var(--peri);margin-top:10px}
.diagram .field{display:flex;align-items:center;gap:10px;padding:8px 0;border-top:1px solid var(--line-soft);font-size:14px}
.diagram .field:first-of-type{border-top:0}
.diagram .field .lbl{width:150px;flex:none;color:var(--peri);font-size:13px}
.diagram .field .val{font-family:"JetBrains Mono",ui-monospace,monospace;color:var(--ink);background:rgba(143,163,217,.12);border:1px solid var(--line-soft);border-radius:7px;padding:5px 10px;font-size:13px}
.diagram .field .val.gold{color:var(--gold);border-color:rgba(216,181,109,.6)}
.diagram .field .btn-mock{font-family:Inter,system-ui,sans-serif;font-size:13px;font-weight:700;color:#0D1226;background:var(--gold);border-radius:8px;padding:7px 16px}
.path{display:flex;align-items:center;flex-wrap:wrap;gap:8px;margin-top:16px}
.path .node{font-family:"JetBrains Mono",ui-monospace,monospace;font-size:13px;font-weight:600;color:var(--gold);background:rgba(216,181,109,.1);border:1px solid rgba(216,181,109,.5);border-radius:8px;padding:7px 12px}
.path .arr{color:var(--peri);font-size:14px}
.callout{border:1px solid var(--gold);border-radius:14px;padding:18px;background:rgba(216,181,109,.07);margin-top:16px}
.callout h3{font-family:Cinzel,Georgia,serif;font-size:18px;color:var(--gold)}
.callout p{margin-top:8px;font-size:15px}
.check{list-style:none;margin-top:10px}
.check li{padding:9px 0 9px 30px;position:relative;border-top:1px solid var(--line-soft);font-size:15px}
.check li:first-child{border-top:0}
.check li::before{content:"\\2713";position:absolute;left:2px;top:9px;color:var(--aqua);font-weight:700}
.notes{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:14px}
@media(max-width:640px){.notes{grid-template-columns:1fr}}
.note{background:var(--panel);border:1px solid var(--line-soft);border-radius:14px;padding:16px}
.note h3{font-size:15.5px;color:var(--gold);margin-bottom:6px}
.note p{font-size:14px;color:var(--peri)}
table.err{width:100%;border-collapse:collapse;margin-top:14px;font-size:14.5px}
table.err th,table.err td{text-align:left;vertical-align:top;padding:12px 10px;border-top:1px solid var(--line-soft)}
table.err th{font-family:Cinzel,Georgia,serif;color:var(--gold);font-size:14px;letter-spacing:.03em}
table.err td:first-child{font-weight:600;color:var(--ink)}
table.err td:nth-child(2){color:var(--peri)}
@media(max-width:640px){table.err,table.err tbody,table.err tr,table.err td{display:block}table.err thead{display:none}table.err td{border-top:0;padding:4px 0}table.err tr{border-top:1px solid var(--line-soft);padding:10px 0}table.err td:nth-child(2)::before{content:"Likely cause: ";font-weight:600;color:var(--ink)}table.err td:nth-child(3)::before{content:"Fix: ";font-weight:600;color:var(--ink)}}
.ar-note{border:1px solid var(--line);border-radius:14px;padding:18px;background:var(--panel);margin-top:20px}
.ar-note h3{font-family:Cinzel,Georgia,serif;font-size:18px;color:var(--gold)}
.ar-note p{margin-top:8px;font-size:15px;color:var(--peri)}
.ar-note p b{color:var(--ink)}
.faq-item{border-top:1px solid var(--line-soft);padding:16px 0}
.faq-item h3{font-size:16.5px;margin-bottom:6px}
.faq-item p{color:var(--peri);font-size:14.5px}
.btn-official{display:inline-block;margin-top:16px;font-size:14px;font-weight:700;color:#0D1226;background:var(--aqua);border-radius:9px;padding:10px 18px}
.btn-official:hover{text-decoration:none;filter:brightness(1.06)}
footer.site{border-top:1px solid var(--line);margin-top:34px;padding:26px 0 40px;color:var(--peri);font-size:13.5px}
footer.site .flinks{display:flex;gap:18px;flex-wrap:wrap;margin-top:12px}
</style>
</head>
<body>
<header class="site"><div class="wrap"><div class="nav">
<span class="brand"><span class="star">&#10022;</span> FREE GENSHIN CODES</span>
<nav class="links"><a href="/">Codes</a><a href="/livestream-codes/">Livestream Codes</a><a href="/how-to-redeem/">How to Redeem</a><a href="/free-primogems/">Free Primogems</a><a href="/how-we-check/">How We Check</a></nav>
</div></div></header>

<main>
<div class="wrap">
<p class="crumb"><a href="/">Home</a> &nbsp;/&nbsp; How to Redeem</p>

<div class="pagehead">
<h1>How to Redeem Genshin Impact Codes</h1>
<p class="sub">Two ways to redeem: HoYoverse's official redemption page, or in-game on PC and Android. iPhone and iPad players must use the website. Follow the steps, then check the fixes if a code doesn't work.</p>
<p class="reviewed">Last reviewed December 6, 2026. Steps verified against HoYoverse's official redemption page.</p>
<a class="chip-link" href="/">Looking for a code? See all active Genshin Impact codes &rarr;</a>
</div>

<section>
<h2 class="sec">Before you start</h2>
<p class="sec-sub">Three things to have ready — the official page asks for all of them.</p>
<ul class="check">
<li>You are logged in to the same HoYoverse account your character is on.</li>
<li>You have created a character in the game and linked your HoYoverse account.</li>
<li>You know which server your character is on — America, Europe, Asia, TW, HK or MO.</li>
</ul>
</section>

<section>
<h2 class="sec">Method 1 — Redeem on the website</h2>
<p class="sec-sub">The default route. It works on every device, and it is the only route on iPhone and iPad.</p>
<div class="method">
<h3>On HoYoverse's official redemption page</h3>
<ol class="steps">
<li><b>Open the official redemption page</b><span>Go to HoYoverse's redemption page, genshin.hoyoverse.com/en/gift. Only use the official page — never type your login into any other site that promises codes.</span></li>
<li><b>Log in to your HoYoverse account</b><span>Use the same account your character is on. Without a login, the page cannot redeem anything.</span></li>
<li><b>Select your server</b><span>Pick the server your character is on — America, Europe, Asia, TW, HK or MO. The character nickname shown should be yours. If it isn't, you picked the wrong server.</span></li>
<li><b>Paste the code and select Redeem</b><span>Paste the code into the Redemption Code box and select Redeem. Paste it rather than typing it, and check for extra spaces.</span></li>
<li><b>Claim your rewards in-game</b><span>Open your in-game mail and collect the items. Mail is valid for 30 days by default, so claim them as soon as you can.</span></li>
</ol>
<figure class="shot">
<img src="../assets/redeem-official-page.png" width="670" height="500" alt="Screenshot of HoYoverse's official Genshin Impact code redemption page showing the Server, Character Nickname and Redemption Code fields and the Redeem button" loading="lazy">
<figcaption class="cap">HoYoverse's official redemption page (logged-out view — log in to redeem)</figcaption>
</figure>
<a class="btn-official" href="https://genshin.hoyoverse.com/en/gift" target="_blank" rel="noopener">Open the official redemption page &rarr;</a>
</div>
</section>

<section>
<h2 class="sec">Method 2 — Redeem in-game on PC</h2>
<p class="sec-sub">Four steps, all inside the game.</p>
<div class="method">
<h3>On PC</h3>
<ol class="steps">
<li><b>Open the Paimon menu</b><span>Press Esc, then choose Settings.</span></li>
<li><b>Open Account</b><span>Select Account, then Redeem Code.</span></li>
<li><b>Enter your code</b><span>Paste the code and select Exchange.</span></li>
<li><b>Claim your rewards</b><span>Open your in-game mail and collect the items.</span></li>
</ol>
<div class="diagram">
<p class="cap">Diagram — the in-game menu path</p>
<div class="path"><span class="node">Paimon Menu</span><span class="arr">&rarr;</span><span class="node">Settings</span><span class="arr">&rarr;</span><span class="node">Account</span><span class="arr">&rarr;</span><span class="node">Redeem Code</span><span class="arr">&rarr;</span><span class="node">Exchange</span></div>
</div>
</div>
</section>

<section>
<h2 class="sec">Method 3 — Redeem in-game on Android</h2>
<p class="sec-sub">The same path, by touch.</p>
<div class="method">
<h3>On Android</h3>
<ol class="steps">
<li><b>Open the Paimon menu</b><span>Tap the Paimon icon at the top-left, then open Settings.</span></li>
<li><b>Open Account</b><span>Select Account, then Redeem Code.</span></li>
<li><b>Enter your code</b><span>Paste the code and tap Exchange.</span></li>
<li><b>Claim your rewards</b><span>Open your in-game mail and collect the items.</span></li>
</ol>
<div class="diagram">
<p class="cap">Diagram — the in-game menu path</p>
<div class="path"><span class="node">Paimon icon</span><span class="arr">&rarr;</span><span class="node">Settings</span><span class="arr">&rarr;</span><span class="node">Account</span><span class="arr">&rarr;</span><span class="node">Redeem Code</span><span class="arr">&rarr;</span><span class="node">Exchange</span></div>
</div>
</div>

<div class="callout">
<h3>On iPhone or iPad? Use the website.</h3>
<p>The in-game Redeem Code box does not appear on iOS. iPhone and iPad players must redeem through HoYoverse's official redemption page — Method 1 above. There is no in-game route on iOS.</p>
</div>
</section>

<section>
<h2 class="sec">Good to know</h2>
<div class="notes">
<div class="note"><h3>Pick the right server</h3><p>The dropdown lists America, Europe, Asia, TW, HK and MO. The nickname shown after you pick a server should be your character's name — if it isn't, you picked the wrong server.</p></div>
<div class="note"><h3>Rewards arrive by mail</h3><p>Rewards never go straight to your inventory. They arrive in your in-game mail, and mail is valid for 30 days by default.</p></div>
<div class="note"><h3>Copy exactly as shown</h3><p>Sources disagree about whether codes are case-sensitive, and HoYoverse's page does not say. Paste the code rather than typing it, and check for extra spaces before and after it.</p></div>
</div>
</section>

<section>
<h2 class="sec">Why is my code not working?</h2>
<p class="sec-sub">Work through the table. Most failures are one of these six.</p>
<table class="err">
<thead><tr><th>What you see</th><th>Likely cause</th><th>Fix</th></tr></thead>
<tbody>
<tr><td>The page says the code is expired</td><td>The code's validity period has ended.</td><td>Use a code from the active list. Expired codes cannot be revived.</td></tr>
<tr><td>It says the code was already redeemed</td><td>Each code works once per account.</td><td>It cannot be used again. Move on to another code.</td></tr>
<tr><td>The nickname shown is not your character</td><td>The wrong server is selected.</td><td>Pick the server your character is on and check the nickname again.</td></tr>
<tr><td>"No character on this server"</td><td>No character exists on the selected server.</td><td>Create a character on that server first, or switch to the server where your character lives.</td></tr>
<tr><td>The code fails on a new account</td><td>The account may be below Adventure Rank 10.</td><td>Reach Adventure Rank 10, then try again. See the note below.</td></tr>
<tr><td>The code looks right but is rejected</td><td>Extra spaces, or a mistyped character.</td><td>Paste the code instead of typing it. Copy it exactly as shown, with no leading or trailing spaces.</td></tr>
</tbody>
</table>

<div class="ar-note">
<h3>About Adventure Rank 10</h3>
<p><b>Most guides say you must reach Adventure Rank 10 before redeeming.</b> That is the practical rule, and it is the most likely reason a code fails on a new account. But HoYoverse's own redemption page does not state an Adventure Rank — it only asks for a created character and a linked account. We state it this way because that is what the official page actually says. <a href="/how-we-check/">Read how we check codes &rarr;</a></p>
</div>
</section>

<section>
<h2 class="sec">Questions, answered</h2>
{{FAQ_HTML}}
</section>
</div>
</main>

<footer class="site"><div class="wrap">
<p>Free Genshin Codes is a fan-run site. It is not affiliated with, endorsed by, or connected to HoYoverse or Genshin Impact. Codes belong to HoYoverse.</p>
<p style="margin-top:8px">Contact: <a href="mailto:contact@freegenshincodes.com">contact@freegenshincodes.com</a></p>
<div class="flinks"><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/privacy/">Privacy</a><a href="/how-we-check/">How We Check</a></div>
</div></footer>
</body>
</html>
"""


def howto_faq_html():
    import html as _html
    parts = []
    for q, a in HOWTO_FAQ:
        # Answers render as plain text, exactly as in the JSON-LD — no links
        # inside answers, so visible text and JSON-LD match word for word.
        # The /how-we-check/ link for the AR 10 note lives in the note box
        # above the FAQ, not inside the answer.
        parts.append(
            f'<div class="faq-item"><h3>{_html.escape(q)}</h3>'
            f"<p>{_html.escape(a)}</p></div>"
        )
    return "".join(parts)


def howto_faq_json_ld():
    data = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in HOWTO_FAQ
        ],
    }
    return json.dumps(data, ensure_ascii=False)


def render_howto():
    html = HOWTO_TEMPLATE
    html = html.replace("{{FAQ_HTML}}", howto_faq_html())
    html = html.replace("{{FAQ_JSON}}", howto_faq_json_ld())
    return html, {"faq_count": len(HOWTO_FAQ)}


# ---------------------------------------------------------------------------
# /livestream-codes/ — third page. Version dossier / timeline shape: stream
# day → expiry → next stream. Rebuilt per version. A DIFFERENT shape from
# the hub's card list and the how-to's step pages, same Direction A tokens.
#
# Current state is decided by the build clock, not hardcoded: the Version
# 7.3 trio is LIVE until Dec 7, 2026, 04:00 UTC (official deadline) and
# EXPIRED after it. render_livestream(as_of) flips every trio sentence —
# heading, lede, row cells, reviewed line, past-batch note — on rebuild.
# No copy buttons and no Redeem buttons on expired codes. No countdown to
# the next stream: ~Jan 15, 2027 is a projection from the six-week cycle,
# not announced.
#
# Recap facts verified Dec 6, 2026 against two live sources (Insider
# Gaming 7.3 livestream summary + Siliconera). 7.2 trio rewards verified
# against Fanstanza / GenshinPulse / GamesAndChill (all agree).
# ---------------------------------------------------------------------------
LIVESTREAM_FAQ = [
    (
        "When is the next Genshin Impact livestream?",
        "The next Special Program is expected around January 15, 2027, for "
        "Version 7.4 — HoYoverse has not announced it yet. Streams run "
        "roughly every six weeks, about 12 days before a version launches, "
        "usually on a Friday at 12:00 UTC.",
    ),
    (
        "How long do livestream codes last?",
        "About 64 hours. Since Version 7.0, every batch expires at 12:00 "
        "UTC+8 on the third day after the stream — 04:00 UTC. The Version "
        "7.3 codes {{TRIO_FAQ}} December 7, 2026, at 04:00 UTC.",
    ),
    (
        "Do I need to watch the stream to redeem the codes?",
        "No. The three codes are published in full in the official recap "
        "about an hour after the stream starts, and this page lists them "
        "too. You only need to redeem them before they expire.",
    ),
    (
        "Why did the Version 7.3 codes expire so fast?",
        "Livestream codes are the shortest-lived codes in the game — about "
        "three days from the stream. Regular codes last weeks or months. "
        "The codes that still work are on the active list.",
    ),
    (
        "How many Primogems do livestream codes give?",
        "300 Primogems in total — three codes, 100 Primogems each — plus "
        "one bonus item per code: Mystic Enhancement Ore, Hero's Wit, or "
        "Mora.",
    ),
    (
        "Where do I redeem a livestream code?",
        "On HoYoverse's official redemption page, or in-game through the "
        "Paimon menu, Settings, Account, Redeem Code. Rewards arrive in "
        "your in-game mail — claim them within 30 days.",
    ),
]

LIVESTREAM_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-6FQND3GT3R"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-6FQND3GT3R');
</script>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Genshin Impact Livestream Codes — Version 7.3 &amp; Next Stream</title>
<meta name="description" content="Genshin Impact livestream codes for Version 7.3 — the three codes {{TRIO_META}} December 7, 2026. Next stream expected around January 15, 2027.">
<meta name="robots" content="index, follow">
<link rel="icon" type="image/png" href="/assets/favicon.png">
<link rel="apple-touch-icon" href="/assets/favicon.png">
<link rel="canonical" href="https://freegenshincodes.com/livestream-codes/">
<meta name="theme-color" content="#0D1226">
<meta property="og:type" content="website">
<meta property="og:title" content="Genshin Impact Livestream Codes — Version 7.3 &amp; Next Stream">
<meta property="og:description" content="Version 7.3 livestream codes {{TRIO_META}} December 7, 2026. Next stream expected around January 15, 2027. How livestream codes work.">
<meta property="og:url" content="https://freegenshincodes.com/livestream-codes/">
<meta property="og:image" content="https://freegenshincodes.com/assets/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Free Genshin Codes — all active redeem codes">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="Genshin Impact Livestream Codes — Version 7.3 &amp; Next Stream">
<meta name="twitter:description" content="Version 7.3 livestream codes {{TRIO_META}} December 7, 2026. Next stream expected around January 15, 2027. How livestream codes work.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700&family=Playfair+Display:wght@600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
<script type="application/ld+json">{{FAQ_JSON}}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Home","item":"https://freegenshincodes.com/"},{"@type":"ListItem","position":2,"name":"Livestream Codes","item":"https://freegenshincodes.com/livestream-codes/"}]}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite","name":"Free Genshin Codes","url":"https://freegenshincodes.com/"}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"Organization","name":"Free Genshin Codes","url":"https://freegenshincodes.com/"}</script>
<style>
:root{--bg:#0D1226;--panel:#141B3D;--gold:#D8B56D;--ink:#F4F1E6;--peri:#8FA3D9;--aqua:#A8D8EA;--line:rgba(216,181,109,.28);--line-soft:rgba(143,163,217,.22)}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--ink);font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.6;font-size:16px}
a{color:var(--aqua);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:860px;margin:0 auto;padding:0 18px}
header.site{border-bottom:1px solid var(--line)}
.nav{display:flex;align-items:center;gap:10px;padding:16px 0;flex-wrap:wrap}
.brand{font-family:Cinzel,Georgia,serif;font-weight:700;font-size:19px;letter-spacing:.06em;color:var(--gold);white-space:nowrap}
.brand .star{color:var(--aqua)}
nav.links{margin-left:auto;display:flex;gap:18px;flex-wrap:wrap;font-size:14px}
nav.links a{color:var(--peri)}
nav.links a:hover{color:var(--gold)}
.crumb{font-size:13px;color:var(--peri);padding:18px 0 0}
.crumb a{color:var(--peri)}
.pagehead{padding:20px 0 8px;border-bottom:1px solid var(--line)}
.pagehead h1{font-family:Cinzel,Georgia,serif;font-size:clamp(26px,4.4vw,38px);line-height:1.18;color:var(--ink)}
.pagehead .sub{color:var(--peri);margin-top:10px;max-width:640px}
.reviewed{font-size:12.5px;color:var(--peri);margin-top:10px}
.chip-link{display:inline-block;margin-top:16px;font-size:14px;font-weight:600;color:var(--aqua);border:1px solid rgba(168,216,234,.5);border-radius:999px;padding:8px 16px;background:rgba(168,216,234,.08)}
.chip-link:hover{background:rgba(168,216,234,.16);text-decoration:none}
section{padding:28px 0 4px}
h2.sec{font-family:Cinzel,Georgia,serif;font-size:22px;color:var(--gold);margin-bottom:4px}
.sec-sub{color:var(--peri);font-size:14.5px;margin-bottom:14px}
.tl{position:relative;margin:18px 0 0 8px;padding-left:26px;border-left:2px solid rgba(216,181,109,.4)}
.tl-node{position:relative;padding:0 0 20px}
.tl-node:last-child{padding-bottom:0}
.tl-node::before{content:"";position:absolute;left:-33px;top:5px;width:12px;height:12px;border-radius:50%;background:var(--bg);border:2px solid var(--gold)}
.tl-date{font-family:"JetBrains Mono",ui-monospace,monospace;font-size:13px;font-weight:600;color:var(--gold)}
.tl-node h3{font-size:16.5px;margin:4px 0}
.tl-node p{font-size:14.5px;color:var(--peri)}
.tl-node p b{color:var(--ink)}
.batch{border:1px solid var(--line-soft);border-radius:14px;padding:20px;background:var(--panel)}
.batch h3{font-family:Cinzel,Georgia,serif;font-size:18px;color:var(--gold)}
.batch .lede{color:var(--peri);font-size:14.5px;margin:6px 0 4px}
table.ct{width:100%;border-collapse:collapse;margin-top:14px;font-size:14.5px}
table.ct th,table.ct td{text-align:left;vertical-align:top;padding:12px 10px;border-top:1px solid var(--line-soft)}
table.ct th{font-family:Cinzel,Georgia,serif;color:var(--gold);font-size:14px;letter-spacing:.03em}
table.ct td code{font-family:"JetBrains Mono",ui-monospace,monospace;font-weight:600;color:var(--gold);font-size:14px;word-break:break-all}
table.ct td:nth-child(3){color:var(--peri)}
@media(max-width:640px){table.ct,table.ct tbody,table.ct tr,table.ct td{display:block}table.ct thead{display:none}table.ct td{border-top:0;padding:4px 0}table.ct tr{border-top:1px solid var(--line-soft);padding:10px 0}table.ct td:nth-child(2)::before{content:"Rewards: ";font-weight:600;color:var(--ink)}table.ct td:nth-child(3)::before{content:"Status: ";font-weight:600;color:var(--ink)}}
.exp{display:inline-block;font-size:12px;font-weight:600;padding:3px 10px;border-radius:999px;border:1px solid var(--line-soft);color:var(--peri);background:rgba(143,163,217,.08)}
.recap{list-style:none;margin-top:10px}
.recap li{padding:9px 0 9px 26px;position:relative;border-top:1px solid var(--line-soft);font-size:15px}
.recap li:first-child{border-top:0}
.recap li::before{content:"\\2726";position:absolute;left:2px;top:9px;color:var(--gold);font-size:13px}
.recap li b{color:var(--ink)}
.nextbox{border:1px solid var(--gold);border-radius:14px;padding:18px;background:rgba(216,181,109,.07)}
.nextbox h3{font-family:Cinzel,Georgia,serif;font-size:18px;color:var(--gold)}
.nextbox p{margin-top:8px;font-size:15px;color:var(--peri)}
.nextbox p b{color:var(--ink)}
.claim{border:1px solid var(--line);border-radius:14px;padding:18px;background:var(--panel)}
.claim h3{font-family:Cinzel,Georgia,serif;font-size:18px;color:var(--gold)}
.claim p{margin-top:8px;font-size:15px;color:var(--peri)}
.faq-item{border-top:1px solid var(--line-soft);padding:16px 0}
.faq-item h3{font-size:16.5px;margin-bottom:6px}
.faq-item p{color:var(--peri);font-size:14.5px}
footer.site{border-top:1px solid var(--line);margin-top:34px;padding:26px 0 40px;color:var(--peri);font-size:13.5px}
footer.site .flinks{display:flex;gap:18px;flex-wrap:wrap;margin-top:12px}
</style>
</head>
<body>
<header class="site"><div class="wrap"><div class="nav">
<span class="brand"><span class="star">&#10022;</span> FREE GENSHIN CODES</span>
<nav class="links"><a href="/">Codes</a><a href="/livestream-codes/">Livestream Codes</a><a href="/how-to-redeem/">How to Redeem</a><a href="/free-primogems/">Free Primogems</a><a href="/how-we-check/">How We Check</a></nav>
</div></div></header>

<main>
<div class="wrap">
<p class="crumb"><a href="/">Home</a> &nbsp;/&nbsp; Livestream Codes</p>

<div class="pagehead">
<h1>Genshin Impact Livestream Codes</h1>
<p class="sub">Three codes arrive with every version's Special Program livestream — and they expire in about three days. This page tracks the current batch, what the stream announced, and when the next one is expected.</p>
<p class="reviewed">Last reviewed {{CHECKED_LONG}}. {{TRIO_REVIEWED}}</p>
<a class="chip-link" href="/">Looking for a code that works now? See all active Genshin Impact codes &rarr;</a>
</div>

<section>
<h2 class="sec">How a livestream batch works</h2>
<p class="sec-sub">Every version follows the same four steps — about six weeks apart.</p>
<div class="tl">
<div class="tl-node"><span class="tl-date">Dec 4, 2026 &middot; 12:00 UTC</span><h3>The Special Program airs</h3><p>HoYoverse streams on YouTube and Twitch, usually on a Friday. <b>Three codes drop at intervals</b> during the 30–40 minute stream.</p></div>
<div class="tl-node"><span class="tl-date">Dec 4, 2026 &middot; ~13:00 UTC</span><h3>The official recap</h3><p>The codes are published in full on X (@GenshinImpact) and HoYoLAB, about an hour after the stream starts. <b>You do not need to have watched the stream</b> to redeem them.</p></div>
<div class="tl-node"><span class="tl-date">Dec 7, 2026 &middot; 04:00 UTC</span><h3>The codes expire</h3><p>Since Version 7.0, every batch dies at <b>12:00 UTC+8 on the third day after the stream</b> — 04:00 UTC. After that, the codes no longer work.</p></div>
<div class="tl-node"><span class="tl-date">~Jan 15, 2027 &middot; expected</span><h3>The next Special Program</h3><p>For Version 7.4. <b>HoYoverse has not announced it yet</b> — this date is a projection from the six-week cycle, not a confirmed stream.</p></div>
</div>
</section>

<section>
<h2 class="sec">Version 7.3 — &ldquo;The World She Loves&rdquo;</h2>
<p class="sec-sub">The 7.3 Special Program aired Friday, December 4, 2026. Its three codes {{TRIO_VERB}} December 7, 2026, at 04:00 UTC — the official deadline.</p>
<div class="batch">
<h3>The 7.3 codes — {{TRIO_STATE}}</h3>
<p class="lede">300 Primogems in total, plus one bonus item per code. {{TRIO_LEDE}}</p>
<table class="ct">
<thead><tr><th>Code</th><th>Rewards</th><th>Status</th></tr></thead>
<tbody>
<tr><td><code>THEWORLDSHELOVES</code></td><td>100 Primogems + 10 Mystic Enhancement Ore</td><td><span class="exp">{{TRIO_CELL}}</span></td></tr>
<tr><td><code>CRYOARCHONAFS</code></td><td>100 Primogems + 5 Hero&rsquo;s Wit</td><td><span class="exp">{{TRIO_CELL}}</span></td></tr>
<tr><td><code>THEHEADMAID</code></td><td>100 Primogems + 50,000 Mora</td><td><span class="exp">{{TRIO_CELL}}</span></td></tr>
</tbody>
</table>
</div>
</section>

<section>
<h2 class="sec">What else the 7.3 stream announced</h2>
<p class="sec-sub">Version 7.3 launched on December 16, 2026 and is live now. The headlines from the Special Program:</p>
<ul class="recap">
<li><b>Two new five-star characters:</b> Anastasya, the Tsaritsa (Cryo bow), and Danica, her head maid (Electro claymore) — Phase 1 banners, December 16 to January 5.</li>
<li><b>Phase 2 reruns:</b> Nicole and Varka return, January 6 to 26.</li>
<li><b>Archon Quest Chapter VII,</b> Acts VII (&ldquo;To a Dawn Unstained&rdquo;) and VIII (&ldquo;The World She Loves&rdquo;).</li>
<li><b>New weekly boss M.E.T.A.</b> (Matrix of Eternally Transcendent Algorithms) and overworld boss Chimeric Shellspinner.</li>
<li><b>New artifact sets:</b> Epochal Advent and Empyrean Sojourn.</li>
<li><b>No new area</b> in Version 7.3.</li>
<li><b>Main event:</b> &ldquo;The Wind&rsquo;s Refrain, the Flower&rsquo;s Name&rdquo;, with a free four-star claymore, Blazing Lionfang.</li>
</ul>
<p style="margin-top:14px"><a href="/">All active codes &rarr;</a></p>
</section>

<section>
<div class="nextbox">
<h3>The next stream — Version 7.4</h3>
<p><b>Expected around January 15, 2027 — not yet announced by HoYoverse.</b></p>
<p>Version 7.4 is expected to launch around January 27, 2027, on the usual 42-day cycle, with its Special Program about 12 days before. There is no countdown here until HoYoverse announces the stream date — HoYoverse usually announces it on HoYoLAB about two days ahead.</p>
</div>
</section>

<section>
<h2 class="sec">Past batches</h2>
<p class="sec-sub">{{PAST_SUB}}</p>
<div class="batch">
<h3>Version 7.2 — expired</h3>
<p class="lede">The 7.2 Special Program aired October 23, 2026. Its three codes expired October 26, 2026, at 04:00 UTC.</p>
<table class="ct">
<thead><tr><th>Code</th><th>Rewards</th><th>Status</th></tr></thead>
<tbody>
<tr><td><code>HOUROFRUIN</code></td><td>100 Primogems + 10 Mystic Enhancement Ore</td><td><span class="exp">Expired Oct 26, 2026, 04:00 UTC</span></td></tr>
<tr><td><code>EXPERTMITYA</code></td><td>100 Primogems + 5 Hero&rsquo;s Wit</td><td><span class="exp">Expired Oct 26, 2026, 04:00 UTC</span></td></tr>
<tr><td><code>PHOTOTIME</code></td><td>100 Primogems + 50,000 Mora</td><td><span class="exp">Expired Oct 26, 2026, 04:00 UTC</span></td></tr>
</tbody>
</table>
</div>
</section>

<section>
<div class="claim">
<h3>How to claim a livestream code</h3>
<p>When the next batch drops, redeem each code on HoYoverse&rsquo;s official redemption page, or in-game through the Paimon menu &rarr; Settings &rarr; Account &rarr; Redeem Code. Rewards arrive in your in-game mail — claim them within 30 days. <a href="/how-to-redeem/">Full steps, screenshots and fixes &rarr;</a></p>
</div>
</section>

<section>
<h2 class="sec">Questions, answered</h2>
{{FAQ_HTML}}
</section>
</div>
</main>

<footer class="site"><div class="wrap">
<p>Free Genshin Codes is a fan-run site. It is not affiliated with, endorsed by, or connected to HoYoverse or Genshin Impact. Codes belong to HoYoverse.</p>
<p style="margin-top:8px">Contact: <a href="mailto:contact@freegenshincodes.com">contact@freegenshincodes.com</a></p>
<div class="flinks"><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/privacy/">Privacy</a><a href="/how-we-check/">How We Check</a></div>
</div></footer>
</body>
</html>
"""


def livestream_faq_html(faq=None):
    import html as _html
    parts = []
    for q, a in (faq if faq is not None else LIVESTREAM_FAQ):
        # Answers render as plain text, exactly as in the JSON-LD — no links
        # inside answers, so visible text and JSON-LD match word for word.
        parts.append(
            f'<div class="faq-item"><h3>{_html.escape(q)}</h3>'
            f"<p>{_html.escape(a)}</p></div>"
        )
    return "".join(parts)


def livestream_faq_json_ld(faq=None):
    data = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in (faq if faq is not None else LIVESTREAM_FAQ)
        ],
    }
    return json.dumps(data, ensure_ascii=False)


def render_livestream(as_of):
    # Clock-aware trio wording: the 7.3 trio is live until TRIO_EXPIRY
    # (Dec 7, 2026, 04:00 UTC, official deadline) and expired after it.
    # Every trio sentence on the page flips on rebuild — nothing is
    # hardcoded to today's state. The 7.2 archive rows stay "Expired"
    # always, and the 6-Q FAQ is untouched.
    trio_live = as_of < TRIO_EXPIRY
    checked_long = fmt_date_long(as_of)
    if trio_live:
        trio = {
            "{{CHECKED_LONG}}": checked_long,
            "{{TRIO_REVIEWED}}": "The Version 7.3 codes are still live — "
                                 "they expire December 7, 2026, 04:00 UTC.",
            "{{TRIO_VERB}}": "expire",
            "{{TRIO_STATE}}": "live now",
            "{{TRIO_LEDE}}": "These codes still work — redeem them on the "
                             "<a href=\"/\">active list</a> before they expire.",
            "{{TRIO_CELL}}": "Expires Dec 7, 2026, 04:00 UTC — official deadline",
            "{{PAST_SUB}}": "The previous batch, for reference.",
            "{{TRIO_META}}": "expire",
            "{{TRIO_FAQ}}": "expire on",
        }
    else:
        trio = {
            "{{CHECKED_LONG}}": checked_long,
            "{{TRIO_REVIEWED}}": "The Version 7.3 codes expired December 7, "
                                 "2026, 04:00 UTC.",
            "{{TRIO_VERB}}": "expired",
            "{{TRIO_STATE}}": "expired",
            "{{TRIO_LEDE}}": "These codes no longer work — the codes that "
                             "still work are on the <a href=\"/\">active list</a>.",
            "{{TRIO_CELL}}": "Expired Dec 7, 2026, 04:00 UTC",
            "{{PAST_SUB}}": "The previous batch, for reference — the 7.3 "
                            "batch above is the most recent expired one.",
            "{{TRIO_META}}": "expired",
            "{{TRIO_FAQ}}": "expired on",
        }
    faq = [
        (q, a.replace("{{TRIO_FAQ}}", trio["{{TRIO_FAQ}}"]))
        for q, a in LIVESTREAM_FAQ
    ]
    html = LIVESTREAM_TEMPLATE
    for token, value in trio.items():
        html = html.replace(token, value)
    html = html.replace("{{FAQ_HTML}}", livestream_faq_html(faq))
    html = html.replace("{{FAQ_JSON}}", livestream_faq_json_ld(faq))
    return html, {"faq_count": len(LIVESTREAM_FAQ)}


# ---------------------------------------------------------------------------
# /free-primogems/ — fourth page. LEDGER shape: a weekly/monthly income
# table, not a tips listicle (every competitor is a listicle; this page
# wins by being the ledger). Every row: source, cadence, per-month amount,
# notes. Then a monthly rollup with the arithmetic shown, the pity math,
# and a one-off reserves table. A DIFFERENT shape from the hub's card list,
# the how-to's steps, and the livestream dossier — same Direction A tokens.
#
# Numbers verified Dec 6, 2026 against at least two live sources each:
# - Daily Commissions 60/day (4 x 10 + Katheryne 20): Dignitas, Game8,
#   Fandom wiki, GenshinCo.de (1,800/month).
# - Spiral Abyss 800/month, once-monthly reset on the 16th, full 36-star
#   clear: Fandom wiki Primogem page, DailyRespawn (v7.2), LFCarry (7.2),
#   HoYoLAB 4.7 notes. NOTE: pre-4.7 it was 600 per reset twice a month
#   (1,200/month) — older guides still say that; the current figure is
#   800 once a month. This page uses the current figure.
# - Imaginarium Theater up to 1,000/season (800 across ten acts + 200
#   Lunar Arcana): Timesaver (Dec 2026, Season 30), Game8, GameBoost,
#   Fandom wiki. Debut Performance one-off 1,800.
# - Events ~2,200 per 42-day version (flagship ~1,000 + 2-3 smaller
#   events at ~420 each): 7.2 flagship ~910 + 3 x 420 (LFCarry,
#   SimpleGameGuide); 7.3 flagship 920 + 420 + 420 + Stygian 450
#   (FandomWire). Per 30-day month: ~1,550.
# - Maintenance 300 + 300 issue fix = 600 per version (official HoYoverse
#   7.0 / 7.2 Update Details; GamingRoute; AxeeTech). AR 5+.
# - Free Battle Pass (Sojourner) 5 Acquaint Fates per version = 800 Primo
#   equivalent: HoYoLAB version-calc posts, Fanbyte, GamingOnPhone.
# - HoYoLAB check-in 60/month (20 on check-ins 4, 11, 18): Timesaver
#   (Dec 2026 ladder, live endpoint), GameMarket, HoYoLAB. First
#   check-in ever pays 100.
# - Test Runs 20 Primogems per five-star trial, 80 per version (4
#   banners): Fandom wiki 7.2 table, Game8, ProGameGuides. Four-star
#   trials pay materials, not Primogems.
# - Redeem codes ~130-200/month (estimate from the site's own live list
#   — new-code inflow between streams; the live list is on the hub).
# - Achievements 5/10/20 each; 1,800+ achievements, roughly 14,000 total
#   (Version 7.2 estimate, grows every patch): achievement guide,
#   WotPack (1,609 at 6.0).
# - Archon Quest 60 per act + 1 Intertwined Fate (Adventurer's
#   Handbook): DotGG 5.1, GamesLearningSociety. Story Quest ~60 per act,
#   ~31 acts = ~1,860: story-quest guide.
# - Hangouts 60 per hangout (endings) + 30 achievements = 90 total:
#   Game8, ScreenRant.
# - Serenitea Pot Trust Rank 60 per rank x 10 = 600; gift sets 20 per
#   character per set, most characters have two (40 each): Dignitas,
#   ProGameGuides, KQM.
# - Chests Common 0-2 / Exquisite 2-5 / Precious 5-10 / Luxurious 10 /
#   Shrine 40 (80 in regions since 5.0): Fandom wiki Chest page, chest
#   guide. Chests do not respawn.
# - Abyss Floors 1-8 one-off 2,400 (100/star, 300/floor): GamesLearning
#   Society, IGV.
# - Pity: 1 wish = 160 Primogems; soft pity from ~wish 74 (character
#   banner); hard pity 90 (character/standard), 80 (weapon); 50/50 on
#   the featured banner, worst case 180 pulls for the featured
#   character: Dot Esports, GenshinTactics, PlayAware, Genshin Codex.
#
# MONTHLY ROLLUP (derived here, not copied from the outline):
#   1,800 + 800 + 1,000 + 1,550 + 430 + 165 + 570 + 60 + 60 = 6,435
#   → "about 6,400 Primogems a month — about 40 wishes".
# The outline's 5,480/month used the pre-4.7 Abyss (1,200/month) and
# did not count Imaginarium Theater at all; with current mechanics the
# honest total is ~6,400. The arithmetic is printed on the page so the
# reader can check it.
# ---------------------------------------------------------------------------
PRIMOGEMS_FAQ = [
    (
        "How many Primogems can a free player get per month?",
        "About 6,400 Primogems a month — about 40 wishes — from the "
        "recurring sources in the ledger above: daily commissions "
        "(1,800), Spiral Abyss (800), Imaginarium Theater (up to "
        "1,000), events (about 1,550), maintenance (about 430), redeem "
        "codes (about 165), the free Battle Pass (about 570), HoYoLAB "
        "check-in (60) and test runs (about 60). Events and codes vary "
        "month to month, so treat it as a planning figure.",
    ),
    (
        "How long does it take to save for a guaranteed 5-star?",
        "A guaranteed 5-star costs 90 wishes, which is 14,400 Primogems "
        "— about 2¼ months of saving at roughly 6,400 Primogems a "
        "month. A guaranteed featured character in the worst case costs "
        "180 wishes, or 28,800 Primogems — about 4½ months. Most players "
        "get there sooner, because soft pity usually pays out before "
        "wish 90.",
    ),
    (
        "Do redeem codes expire?",
        "Yes. Livestream codes expire about three days after the stream, "
        "and regular codes last weeks or months — some have no published "
        "expiry and simply stop working. Each code works once per "
        "account. The codes that work right now are on the active list.",
    ),
    (
        "Are free-Primogem generators real?",
        "No. No website can generate Primogems, and no code gives free "
        "wishes. A page that promises unlimited Primogems, or asks for "
        "your HoYoverse password, your UID, or a verification code, is a "
        "scam. Only redeem codes on HoYoverse's own redemption page.",
    ),
    (
        "Do chests respawn in Genshin Impact?",
        "No. Once you open a chest it is gone for good, which is why "
        "exploration is a one-time pile of Primogems, not a monthly "
        "income. Common chests pay 0–2 Primogems, Exquisite 2–5, "
        "Precious 5–10, Luxurious 10, and Shrine of Depths chests 40 — "
        "80 in regions released since Version 5.0.",
    ),
    (
        "Does pity carry over between banners?",
        "Yes, between banners of the same type. Pity built on one "
        "character event banner carries to the next character event "
        "banner, and a lost 50/50 keeps your guarantee for the next "
        "banner too. Weapon banner pity is separate, with hard pity at "
        "80 wishes.",
    ),
]

PRIMOGEMS_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-6FQND3GT3R"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-6FQND3GT3R');
</script>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>How to Get Free Primogems in Genshin Impact (No Spending)</title>
<meta name="description" content="Free Primogems in Genshin Impact, counted: about 6,400 a month without spending — commissions, events, Spiral Abyss and more, plus pity math for a 5-star.">
<meta name="robots" content="index, follow">
<link rel="icon" type="image/png" href="/assets/favicon.png">
<link rel="apple-touch-icon" href="/assets/favicon.png">
<link rel="canonical" href="https://freegenshincodes.com/free-primogems/">
<meta name="theme-color" content="#0D1226">
<meta property="og:type" content="website">
<meta property="og:title" content="How to Get Free Primogems in Genshin Impact (No Spending)">
<meta property="og:description" content="About 6,400 free Primogems a month, counted like a ledger — plus the pity math for a guaranteed 5-star.">
<meta property="og:url" content="https://freegenshincodes.com/free-primogems/">
<meta property="og:image" content="https://freegenshincodes.com/assets/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Free Genshin Codes — all active redeem codes">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="How to Get Free Primogems in Genshin Impact (No Spending)">
<meta name="twitter:description" content="About 6,400 free Primogems a month, counted like a ledger — plus the pity math for a guaranteed 5-star.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700&family=Playfair+Display:wght@600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
<script type="application/ld+json">{{FAQ_JSON}}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Home","item":"https://freegenshincodes.com/"},{"@type":"ListItem","position":2,"name":"Free Primogems","item":"https://freegenshincodes.com/free-primogems/"}]}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite","name":"Free Genshin Codes","url":"https://freegenshincodes.com/"}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"Organization","name":"Free Genshin Codes","url":"https://freegenshincodes.com/"}</script>
<style>
:root{--bg:#0D1226;--panel:#141B3D;--gold:#D8B56D;--ink:#F4F1E6;--peri:#8FA3D9;--aqua:#A8D8EA;--line:rgba(216,181,109,.28);--line-soft:rgba(143,163,217,.22)}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--ink);font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.6;font-size:16px}
a{color:var(--aqua);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:860px;margin:0 auto;padding:0 18px}
header.site{border-bottom:1px solid var(--line)}
.nav{display:flex;align-items:center;gap:10px;padding:16px 0;flex-wrap:wrap}
.brand{font-family:Cinzel,Georgia,serif;font-weight:700;font-size:19px;letter-spacing:.06em;color:var(--gold);white-space:nowrap}
.brand .star{color:var(--aqua)}
nav.links{margin-left:auto;display:flex;gap:18px;flex-wrap:wrap;font-size:14px}
nav.links a{color:var(--peri)}
nav.links a:hover{color:var(--gold)}
.crumb{font-size:13px;color:var(--peri);padding:18px 0 0}
.crumb a{color:var(--peri)}
.pagehead{padding:20px 0 8px;border-bottom:1px solid var(--line)}
.pagehead h1{font-family:Cinzel,Georgia,serif;font-size:clamp(26px,4.4vw,38px);line-height:1.18;color:var(--ink)}
.pagehead .sub{color:var(--peri);margin-top:10px;max-width:640px}
.reviewed{font-size:12.5px;color:var(--peri);margin-top:10px}
.chip-link{display:inline-block;margin-top:16px;font-size:14px;font-weight:600;color:var(--aqua);border:1px solid rgba(168,216,234,.5);border-radius:999px;padding:8px 16px;background:rgba(168,216,234,.08)}
.chip-link:hover{background:rgba(168,216,234,.16);text-decoration:none}
section{padding:28px 0 4px}
h2.sec{font-family:Cinzel,Georgia,serif;font-size:22px;color:var(--gold);margin-bottom:4px}
.sec-sub{color:var(--peri);font-size:14.5px;margin-bottom:14px}
table.lt{width:100%;border-collapse:collapse;margin-top:14px;font-size:14.5px}
table.lt th,table.lt td{text-align:left;vertical-align:top;padding:12px 10px;border-top:1px solid var(--line-soft)}
table.lt th{font-family:Cinzel,Georgia,serif;color:var(--gold);font-size:14px;letter-spacing:.03em}
table.lt td.src{font-weight:600;color:var(--ink)}
table.lt td.amt{font-family:"JetBrains Mono",ui-monospace,monospace;font-weight:600;color:var(--gold);white-space:nowrap}
table.lt td:nth-child(2){color:var(--peri);white-space:nowrap}
table.lt td:nth-child(4){color:var(--peri)}
table.lt tr.total td{border-top:2px solid var(--gold);font-weight:700;color:var(--ink)}
table.lt tr.total td.amt{color:var(--gold)}
@media(max-width:640px){table.lt,table.lt tbody,table.lt tr,table.lt td{display:block}table.lt thead{display:none}table.lt td{border-top:0;padding:4px 0}table.lt tr{border-top:1px solid var(--line-soft);padding:10px 0}table.lt td:nth-child(2)::before{content:"How often: ";font-weight:600;color:var(--ink)}table.lt td:nth-child(3)::before{content:"Per month: ";font-weight:600;color:var(--ink)}table.lt td:nth-child(4)::before{content:"Notes: ";font-weight:600;color:var(--ink)}}
table.lt3 td:nth-child(2)::before{content:"Pays: ";font-weight:600;color:var(--ink)}
table.lt3 td:nth-child(3)::before{content:"Notes: ";font-weight:600;color:var(--ink)}
.rollup{border:1px solid var(--gold);border-radius:14px;padding:20px;background:rgba(216,181,109,.07);margin-top:18px}
.rollup h3{font-family:Cinzel,Georgia,serif;font-size:18px;color:var(--gold)}
.rollup .math{font-family:"JetBrains Mono",ui-monospace,monospace;font-size:13.5px;color:var(--ink);margin:10px 0;word-break:break-word}
.rollup .big{font-size:19px;font-weight:700;color:var(--ink)}
.rollup .big span{color:var(--gold)}
.rollup p{margin-top:8px;font-size:14.5px;color:var(--peri)}
.pity{border:1px solid var(--line-soft);border-radius:14px;padding:20px;background:var(--panel);margin-top:14px}
.pity h3{font-family:Cinzel,Georgia,serif;font-size:18px;color:var(--gold)}
.pity table{width:100%;border-collapse:collapse;margin-top:10px;font-size:15px}
.pity td{padding:10px 8px;border-top:1px solid var(--line-soft);vertical-align:top}
.pity td:first-child{color:var(--peri)}
.pity td:last-child{font-family:"JetBrains Mono",ui-monospace,monospace;font-weight:600;color:var(--gold);text-align:right;white-space:nowrap}
.pity p{margin-top:12px;font-size:14.5px;color:var(--peri)}
.pity p b{color:var(--ink)}
.timeline{border:1px solid var(--line);border-radius:14px;padding:20px;background:var(--panel);margin-top:14px}
.timeline h3{font-family:Cinzel,Georgia,serif;font-size:18px;color:var(--gold)}
.timeline p{margin-top:8px;font-size:15px;color:var(--peri)}
.timeline p b{color:var(--ink)}
.warn{border:1px solid var(--gold);border-radius:14px;padding:20px;background:rgba(216,181,109,.07);margin-top:14px}
.warn h3{font-family:Cinzel,Georgia,serif;font-size:18px;color:var(--gold)}
.warn p{margin-top:8px;font-size:15px;color:var(--peri)}
.warn p b{color:var(--ink)}
.faq-item{border-top:1px solid var(--line-soft);padding:16px 0}
.faq-item h3{font-size:16.5px;margin-bottom:6px}
.faq-item p{color:var(--peri);font-size:14.5px}
footer.site{border-top:1px solid var(--line);margin-top:34px;padding:26px 0 40px;color:var(--peri);font-size:13.5px}
footer.site .flinks{display:flex;gap:18px;flex-wrap:wrap;margin-top:12px}
</style>
</head>
<body>
<header class="site"><div class="wrap"><div class="nav">
<span class="brand"><span class="star">&#10022;</span> FREE GENSHIN CODES</span>
<nav class="links"><a href="/">Codes</a><a href="/livestream-codes/">Livestream Codes</a><a href="/how-to-redeem/">How to Redeem</a><a href="/free-primogems/">Free Primogems</a><a href="/how-we-check/">How We Check</a></nav>
</div></div></header>

<main>
<div class="wrap">
<p class="crumb"><a href="/">Home</a> &nbsp;/&nbsp; Free Primogems</p>

<div class="pagehead">
<h1>Free Primogems, without spending a cent</h1>
<p class="sub">Every free Primogem source, counted like a ledger — what it pays, how often, and what it adds up to in a month. No generators, no logins, no spending.</p>
<p class="reviewed">Last reviewed December 6, 2026.</p>
<a class="chip-link" href="/">Looking for a code? See all active Genshin Impact codes &rarr;</a>
</div>

<section>
<h2 class="sec">The ledger — what a free account earns</h2>
<p class="sec-sub">Nine recurring sources. Each row shows how often it pays and what that works out to in a 30-day month, so the rows can be added up. Amounts with a &ldquo;~&rdquo; are estimates — the exact figure varies month to month.</p>
<table class="lt">
<thead><tr><th>Source</th><th>How often</th><th>Per month</th><th>Notes</th></tr></thead>
<tbody>
<tr><td class="src">Daily Commissions</td><td>Daily</td><td class="amt">1,800</td><td>60 a day: four commissions at 10 each, plus 20 from Katheryne when all four are done. Unlocks at AR 12. The backbone — never skip a day.</td></tr>
<tr><td class="src">Spiral Abyss, Floors 9–12</td><td>Monthly</td><td class="amt">800</td><td>Full 36-star clear, up to 800. Resets on the 16th — since Version 4.7 it resets once a month, not twice. Partial clears pay less.</td></tr>
<tr><td class="src">Imaginarium Theater</td><td>Monthly</td><td class="amt">1,000</td><td>Up to 1,000 a season: 800 across the ten acts, plus 200 from the two Lunar Arcana challenges. Needs AR 35. Stop at Visionary and it is 800.</td></tr>
<tr><td class="src">Limited-time events</td><td>Per version</td><td class="amt">~1,550</td><td>About 2,200 per 42-day version: a flagship event (~1,000) plus two or three smaller events (~420 each). The biggest variable in the ledger — see the current events in the <a href="/livestream-codes/">livestream recap</a>.</td></tr>
<tr><td class="src">Version maintenance</td><td>Per version</td><td class="amt">~430</td><td>600 per version by in-game mail: 300 for the maintenance (60 per hour the servers are down) + 300 for issue fixes. Needs AR 5; claim before the version ends.</td></tr>
<tr><td class="src">Redeem codes</td><td>As they drop</td><td class="amt">~165</td><td>New codes pay about 130–200 Primogems a month between streams. The codes that work right now are on the active list.</td></tr>
<tr><td class="src">Free Battle Pass</td><td>Per version</td><td class="amt">~570</td><td>Sojourner&rsquo;s Battle Pass pays 5 Acquaint Fates by level 50 — 800 Primogems&rsquo; worth of wishes per version. Acquaint Fates work on the standard banner only.</td></tr>
<tr><td class="src">HoYoLAB check-in</td><td>Monthly</td><td class="amt">60</td><td>20 Primogems on check-ins 4, 11 and 18 of the monthly calendar. The first check-in ever pays 100.</td></tr>
<tr><td class="src">Character Test Runs</td><td>Per version</td><td class="amt">~60</td><td>20 Primogems per five-star trial; four banners a version is 80. Four-star trials pay materials, not Primogems.</td></tr>
</tbody>
</table>

<div class="rollup">
<h3>Adding it up</h3>
<p class="math">1,800 + 800 + 1,000 + 1,550 + 430 + 165 + 570 + 60 + 60 = 6,435</p>
<p class="big">About <span>6,400 Primogems a month</span> — about 40 wishes.</p>
<p>Averaged over a month, that is about 1,490 Primogems a week — 420 of it from commissions alone. Events and codes vary month to month, so treat this as a planning figure, not a promise. The Theater total is a full Lunar clear — stop at Visionary and the month is about 6,200.</p>
<p>Not counted here: Paimon&rsquo;s Bargains sells up to 5 Intertwined + 5 Acquaint Fates a month for Masterless Stardust (earned from wishing) — up to 10 extra wishes on top of the 6,400.</p>
</div>
</section>

<section>
<h2 class="sec">One-off reserves — the new-player pile</h2>
<p class="sec-sub">Recurring income is only half the story. A new or returning account sits on a pile of one-time Primogems. These do not repeat — claim them once and they are gone.</p>
<table class="lt lt3">
<thead><tr><th>Source</th><th>Pays</th><th>Notes</th></tr></thead>
<tbody>
<tr><td class="src">Achievements</td><td class="amt">5 / 10 / 20 each</td><td>Over 1,800 achievements, worth roughly 14,000 Primogems in total (a Version 7.2 estimate — the pool grows every patch). Staged ones (I / II / III) pay 5, then 10, then 20.</td></tr>
<tr><td class="src">Archon Quests</td><td class="amt">60 per act</td><td>Each completed act pays 60 Primogems, and the Adventurer&rsquo;s Handbook adds 1 Intertwined Fate per act. Recent versions add a time-limited completion bonus (560 for 7.2 Act VI).</td></tr>
<tr><td class="src">Story Quests</td><td class="amt">~60 per act</td><td>About 31 acts across the six main regions — roughly 1,860 Primogems in total. Two acts (Zhongli II, Raiden Shogun II) also unlock weekly bosses.</td></tr>
<tr><td class="src">Hangout Events</td><td class="amt">90 per hangout</td><td>60 from the endings (20 at the 1st, 3rd and 5th) + 30 from the hangout&rsquo;s three achievements.</td></tr>
<tr><td class="src">Serenitea Pot</td><td class="amt">600 + 40 each</td><td>Trust Rank pays 60 per rank (10 ranks). Gift sets pay 20 Primogems per character per set — most characters have two, so 40 each.</td></tr>
<tr><td class="src">Exploration chests</td><td class="amt">0–2 / 2–5 / 5–10 / 10</td><td>Common / Exquisite / Precious / Luxurious per chest. Shrine of Depths chests pay 40 — 80 in regions released since Version 5.0. Chests do not respawn.</td></tr>
<tr><td class="src">Spiral Abyss, Floors 1–8</td><td class="amt">2,400 total</td><td>100 Primogems per star, 300 per floor, one time only.</td></tr>
<tr><td class="src">Imaginarium Theater debut</td><td class="amt">1,800 total</td><td>First-clear Debut Performance bonus, once per act. The monthly 1,000 in the ledger above is the repeatable track.</td></tr>
<tr><td class="src">World quests</td><td class="amt">Varies</td><td>Amounts vary per quest; a new region&rsquo;s batch can add up to around 1,000 Primogems in total.</td></tr>
</tbody>
</table>
</section>

<section>
<h2 class="sec">Pity math — what the month buys</h2>
<p class="sec-sub">Primogems turn into wishes at a fixed rate. The whole system, in one table.</p>
<div class="pity">
<h3>One wish, priced</h3>
<table>
<tbody>
<tr><td>1 wish</td><td>160 Primogems</td></tr>
<tr><td>10 wishes</td><td>1,600 Primogems — a 4-star is guaranteed at least once</td></tr>
<tr><td>90 wishes (hard pity)</td><td>14,400 Primogems — a 5-star is guaranteed</td></tr>
<tr><td>180 wishes (worst case)</td><td>28,800 Primogems — the featured 5-star is guaranteed</td></tr>
</tbody>
</table>
<p><b>Soft pity:</b> from about the 74th wish on a character banner, the 5-star rate climbs sharply — most 5-stars land between wishes 75 and 85, well before hard pity. On the weapon banner, soft pity starts around wish 63 and hard pity is 80.</p>
<p><b>The 50/50:</b> your first 5-star on a character banner is a coin flip — 50% featured, 50% a standard-pool character. Lose it and your next 5-star is guaranteed to be the featured one. Pity carries over between banners of the same type, and a lost 50/50 keeps your guarantee for the next banner. Since Version 5.0, Capturing Radiance raises the odds after repeated 50/50 losses — treat it as a bonus, not a plan.</p>
</div>

<div class="timeline">
<h3>How long to save</h3>
<p>At about 6,400 Primogems a month, a <b>guaranteed 5-star (14,400)</b> takes about <b>2¼ months</b> of saving, and a <b>guaranteed featured character in the worst case (28,800)</b> takes about <b>4½ months</b>. Most players get there sooner — soft pity usually pays out before wish 90, and a won 50/50 halves the cost.</p>
</div>
</section>

<section>
<h2 class="sec">Codes are one row, not the whole page</h2>
<p class="sec-sub">Redeem codes are the smallest row in the ledger — about 130–200 Primogems a month. They are worth claiming (they take a minute), but they will never fund a banner on their own.</p>
<p style="font-size:15px;color:var(--peri)">The codes that work right now are on the <a href="/">active list</a>. How to claim them: <a href="/how-to-redeem/">full steps, screenshots and fixes</a>. Three livestream codes worth 300 Primogems arrive with each version&rsquo;s stream — the current batch and the next stream date are on the <a href="/livestream-codes/">livestream page</a>.</p>
</section>

<section>
<div class="warn">
<h3>What does not work</h3>
<p><b>No website can generate Primogems.</b> A page that promises unlimited Primogems, or asks for your HoYoverse password, your UID, or a verification code, is a scam — close it. No code gives free wishes. The only place to redeem a code is HoYoverse&rsquo;s own redemption page (or in-game), and this site never asks for your login.</p>
</div>
</section>

<section>
<h2 class="sec">Questions, answered</h2>
{{FAQ_HTML}}
</section>
</div>
</main>

<footer class="site"><div class="wrap">
<p>Free Genshin Codes is a fan-run site. It is not affiliated with, endorsed by, or connected to HoYoverse or Genshin Impact. Codes belong to HoYoverse.</p>
<p style="margin-top:8px">Contact: <a href="mailto:contact@freegenshincodes.com">contact@freegenshincodes.com</a></p>
<div class="flinks"><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/privacy/">Privacy</a><a href="/how-we-check/">How We Check</a></div>
</div></footer>
</body>
</html>
"""


def primogems_faq_html():
    import html as _html
    parts = []
    for q, a in PRIMOGEMS_FAQ:
        # Answers render as plain text, exactly as in the JSON-LD — no links
        # inside answers, so visible text and JSON-LD match word for word.
        parts.append(
            f'<div class="faq-item"><h3>{_html.escape(q)}</h3>'
            f"<p>{_html.escape(a)}</p></div>"
        )
    return "".join(parts)


def primogems_faq_json_ld():
    data = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in PRIMOGEMS_FAQ
        ],
    }
    return json.dumps(data, ensure_ascii=False)


def render_primogems():
    html = PRIMOGEMS_TEMPLATE
    html = html.replace("{{FAQ_HTML}}", primogems_faq_html())
    html = html.replace("{{FAQ_JSON}}", primogems_faq_json_ld())
    return html, {"faq_count": len(PRIMOGEMS_FAQ)}


# ---------------------------------------------------------------------------
# /how-we-check/ — fifth page. PROCESS / METHODOLOGY shape: a numbered
# pipeline + rules list, not a guide and not a code list. A DIFFERENT shape
# from the hub's card list, the how-to's steps, the livestream dossier, and
# the free-primogems ledger — same Direction A tokens.
#
# Notes:
# - No code list on this page. Exactly two code strings appear, the two
#   disputed examples the outline requires (PJ2KEBRAYSRM, GENSHINGIFT);
#   no other code string, no Redeem buttons, no expiry chips.
# - /expired-codes/ and /version-7-3/ do NOT exist (owner deferred both
#   Dec 6 — no volume in his keyword list), so no page links to either —
#   not in the nav, not in the body, not in the footer. The nav on every
#   page lists only the five live content pages. Expired livestream codes
#   are pointed at /livestream-codes/ (which carries the expired 7.3 and
#   7.2 trios with dates) and the hub's expired teaser.
# - "tracker"/"corroborated" never appear in public copy; sources are
#   described generically as independent code lists / creator
#   descriptions. "Verified" means: same exact code on at least two
#   independent sources + liveness on the official host where possible.
# - No official active-code list exists — HoYoverse publishes codes
#   through streams, recaps and creator content, not as a maintained
#   list. That is why the check starts at the stream.
# ---------------------------------------------------------------------------
CHECK_FAQ = [
    (
        "How do you check a code?",
        "Every code goes through the same five-step check: it is read from "
        "the livestream or a creator description, confirmed against the "
        "official recap where one exists, and listed only when the same "
        "exact code appears on at least two independent sources. A code "
        "whose deadline has passed, or that a second major source marks "
        "expired, leaves the active list the same day it is caught.",
    ),
    (
        "What does \"verified\" mean on this site?",
        "\"Verified\" means the code exists, the same exact string appears "
        "on at least two independent sources, and nothing credible says it "
        "has expired. It does not mean \"verified working in-game\" — this "
        "site does not play the game. The only sure test is redeeming the "
        "code yourself on HoYoverse's official redemption page.",
    ),
    (
        "Why is a code marked disputed?",
        "Because independent sources disagree about it — most list it as "
        "working and one lists it as expired — or because it works only "
        "sometimes. A disputed code is shown with a flag that says exactly "
        "what the disagreement is, and it is re-checked on every rebuild "
        "until the disagreement is resolved.",
    ),
    (
        "How often is the code list updated?",
        "New livestream codes go live within hours of the stream. The whole "
        "live list is re-verified every week, and every rebuild prunes "
        "codes whose deadline has passed. Between streams the list is "
        "mostly quiet — a few extra codes appear from creators and events.",
    ),
    (
        "Why do livestream codes expire so fast?",
        "HoYoverse sets a short deadline on stream codes — about 64 hours "
        "after the broadcast. The Version 7.3 trio, streamed on December 4, "
        "{{TRIO_ENDED}} Regular codes last longer, "
        "from weeks to months, and some have no published expiry at all.",
    ),
]

CHECK_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-6FQND3GT3R"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-6FQND3GT3R');
</script>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>How We Check Genshin Impact Codes</title>
<meta name="description" content="How every Genshin Impact code on this site is checked: the five-step pipeline, the two-source rule, and what 'verified' does — and does not — mean.">
<meta name="robots" content="index, follow">
<link rel="icon" type="image/png" href="/assets/favicon.png">
<link rel="apple-touch-icon" href="/assets/favicon.png">
<link rel="canonical" href="https://freegenshincodes.com/how-we-check/">
<meta name="theme-color" content="#0D1226">
<meta property="og:type" content="website">
<meta property="og:title" content="How We Check Genshin Impact Codes">
<meta property="og:description" content="The whole checking process, out in the open: five steps, three states, and what 'verified' really means.">
<meta property="og:url" content="https://freegenshincodes.com/how-we-check/">
<meta property="og:image" content="https://freegenshincodes.com/assets/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Free Genshin Codes — all active redeem codes">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="How We Check Genshin Impact Codes">
<meta name="twitter:description" content="The whole checking process, out in the open: five steps, three states, and what 'verified' really means.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700&family=Playfair+Display:wght@600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
<script type="application/ld+json">{{FAQ_JSON}}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Home","item":"https://freegenshincodes.com/"},{"@type":"ListItem","position":2,"name":"How We Check","item":"https://freegenshincodes.com/how-we-check/"}]}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"WebSite","name":"Free Genshin Codes","url":"https://freegenshincodes.com/"}</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"Organization","name":"Free Genshin Codes","url":"https://freegenshincodes.com/"}</script>
<style>
:root{--bg:#0D1226;--panel:#141B3D;--gold:#D8B56D;--ink:#F4F1E6;--peri:#8FA3D9;--aqua:#A8D8EA;--line:rgba(216,181,109,.28);--line-soft:rgba(143,163,217,.22)}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--ink);font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.6;font-size:16px}
a{color:var(--aqua);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:860px;margin:0 auto;padding:0 18px}
header.site{border-bottom:1px solid var(--line)}
.nav{display:flex;align-items:center;gap:10px;padding:16px 0;flex-wrap:wrap}
.brand{font-family:Cinzel,Georgia,serif;font-weight:700;font-size:19px;letter-spacing:.06em;color:var(--gold);white-space:nowrap}
.brand .star{color:var(--aqua)}
nav.links{margin-left:auto;display:flex;gap:18px;flex-wrap:wrap;font-size:14px}
nav.links a{color:var(--peri)}
nav.links a:hover{color:var(--gold)}
.crumb{font-size:13px;color:var(--peri);padding:18px 0 0}
.crumb a{color:var(--peri)}
.pagehead{padding:20px 0 8px;border-bottom:1px solid var(--line)}
.pagehead h1{font-family:Cinzel,Georgia,serif;font-size:clamp(26px,4.4vw,38px);line-height:1.18;color:var(--ink)}
.pagehead .sub{color:var(--peri);margin-top:10px;max-width:640px}
.reviewed{font-size:12.5px;color:var(--peri);margin-top:10px}
.chip-link{display:inline-block;margin-top:16px;font-size:14px;font-weight:600;color:var(--aqua);border:1px solid rgba(168,216,234,.5);border-radius:999px;padding:8px 16px;background:rgba(168,216,234,.08)}
.chip-link:hover{background:rgba(168,216,234,.16);text-decoration:none}
section{padding:28px 0 4px}
h2.sec{font-family:Cinzel,Georgia,serif;font-size:22px;color:var(--gold);margin-bottom:4px}
.sec-sub{color:var(--peri);font-size:14.5px;margin-bottom:14px}
section p.body{font-size:15px;color:var(--peri);margin-top:10px}
section p.body b{color:var(--ink)}
.pipe{counter-reset:step;list-style:none;margin-top:14px}
.pipe li{counter-increment:step;padding:16px 0 16px 58px;position:relative;border-top:1px solid var(--line-soft)}
.pipe li:first-child{border-top:0}
.pipe li::before{content:counter(step);position:absolute;left:0;top:14px;width:36px;height:36px;border-radius:50%;background:rgba(216,181,109,.15);border:1px solid var(--gold);color:var(--gold);font-weight:700;font-size:16px;display:flex;align-items:center;justify-content:center;font-family:Cinzel,Georgia,serif}
.pipe li::after{content:"";position:absolute;left:17px;top:54px;bottom:0;width:1px;background:var(--line-soft)}
.pipe li:last-child::after{display:none}
.pipe li b{display:block;font-size:16.5px;color:var(--ink)}
.pipe li span{display:block;color:var(--peri);font-size:14.5px;margin-top:4px}
.states{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:14px}
@media(max-width:640px){.states{grid-template-columns:1fr}}
.state{border:1px solid var(--line-soft);border-radius:12px;padding:16px;background:var(--panel)}
.state .tag{display:inline-block;font-size:11.5px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;border-radius:999px;padding:4px 10px;margin-bottom:10px}
.state .tag.live{color:var(--aqua);border:1px solid rgba(168,216,234,.6);background:rgba(168,216,234,.08)}
.state .tag.flag{color:var(--gold);border:1px solid rgba(216,181,109,.6);background:rgba(216,181,109,.08)}
.state .tag.gone{color:var(--peri);border:1px solid var(--line-soft);background:rgba(143,163,217,.08)}
.state h3{font-family:Cinzel,Georgia,serif;font-size:17px;color:var(--ink)}
.state p{color:var(--peri);font-size:14px;margin-top:6px}
.example{border:1px solid var(--line-soft);border-radius:12px;padding:16px;background:var(--panel);margin-top:12px}
.example .code{font-family:"JetBrains Mono",ui-monospace,monospace;font-weight:600;font-size:15px;color:var(--gold)}
.example p{color:var(--peri);font-size:14.5px;margin-top:6px}
.rule{border-left:3px solid var(--gold);padding:2px 0 2px 16px;margin-top:16px}
.rule p{font-size:15px;color:var(--peri)}
.rule p b{color:var(--ink)}
.cadence{margin-top:14px}
.cadence .row{display:flex;gap:14px;padding:12px 0;border-top:1px solid var(--line-soft);font-size:15px}
.cadence .row:first-child{border-top:0}
.cadence .when{flex:none;width:150px;font-weight:700;color:var(--gold);font-size:14px}
.cadence .what{color:var(--peri)}
.cadence .what b{color:var(--ink)}
@media(max-width:640px){.cadence .row{flex-direction:column;gap:2px}.cadence .when{width:auto}}
.warn{border:1px solid var(--gold);border-radius:14px;padding:20px;background:rgba(216,181,109,.07);margin-top:14px}
.warn h3{font-family:Cinzel,Georgia,serif;font-size:18px;color:var(--gold)}
.warn p{margin-top:8px;font-size:15px;color:var(--peri)}
.warn p b{color:var(--ink)}
.faq-item{border-top:1px solid var(--line-soft);padding:16px 0}
.faq-item h3{font-size:16.5px;margin-bottom:6px}
.faq-item p{color:var(--peri);font-size:14.5px}
footer.site{border-top:1px solid var(--line);margin-top:34px;padding:26px 0 40px;color:var(--peri);font-size:13.5px}
footer.site .flinks{display:flex;gap:18px;flex-wrap:wrap;margin-top:12px}
</style>
</head>
<body>
<header class="site"><div class="wrap"><div class="nav">
<span class="brand"><span class="star">&#10022;</span> FREE GENSHIN CODES</span>
<nav class="links"><a href="/">Codes</a><a href="/livestream-codes/">Livestream Codes</a><a href="/how-to-redeem/">How to Redeem</a><a href="/free-primogems/">Free Primogems</a><a href="/how-we-check/">How We Check</a></nav>
</div></div></header>

<main>
<div class="wrap">
<p class="crumb"><a href="/">Home</a> &nbsp;/&nbsp; How We Check</p>

<div class="pagehead">
<h1>How we check every code</h1>
<p class="sub">There is no official list of active Genshin Impact codes — HoYoverse publishes codes through streams, recaps and creator content, not as a maintained list. So every code on this site earns its place through the same check, every time. Here is the whole process, nothing hidden.</p>
<p class="reviewed">Last reviewed December 6, 2026.</p>
<a class="chip-link" href="/">See the codes that passed the check &rarr;</a>
</div>

<section>
<h2 class="sec">The pipeline — five steps, every code</h2>
<p class="sec-sub">A code is listed only after it clears all five steps. One source, however big, is never enough.</p>
<ol class="pipe">
<li><b>It starts at the stream</b><span>Three codes drop with each version&rsquo;s Special Program livestream, roughly every six weeks. The stream is the first source — the codes are read from the broadcast itself, not from a repost.</span></li>
<li><b>The official recap confirms it</b><span>HoYoverse&rsquo;s own recap confirms the codes and the deadline. Livestream codes die fast — about 64 hours after the stream. The Version 7.3 trio, streamed on December 4, {{TRIO_BODY}}</span></li>
<li><b>Between streams, creator descriptions</b><span>Extra codes surface between streams in creator video descriptions and event announcements. Each one is checked before it is listed — a single mention is never enough.</span></li>
<li><b>The two-source rule</b><span>A code is listed only when the same exact code appears on at least two independent sources, and where possible it is checked live on the official redemption page. If two sources cannot be found, the code is held — it is not published on a guess.</span></li>
<li><b>The list is pruned on every rebuild</b><span>Every rebuild re-checks the whole list. A code whose deadline has passed, or that a second major source now marks expired, leaves the active list the same day it is caught. Expired livestream codes are kept with their dates on the <a href="/livestream-codes/">livestream page</a>.</span></li>
</ol>
</section>

<section>
<h2 class="sec">What &ldquo;verified&rdquo; means — and what it does not</h2>
<p class="body"><b>&ldquo;Verified&rdquo; means the code exists, the same exact string appears on at least two independent sources, and nothing credible says it has expired.</b> It does not mean &ldquo;verified working in-game&rdquo; — this site does not play the game, and no listing can promise a code will work on your account. Each code works once per account, and a code can fail for reasons that have nothing to do with the list: the wrong server, an account that is too new, or a code that was already used.</p>
<p class="body">The only sure test is redeeming the code yourself on HoYoverse&rsquo;s official redemption page. If it fails there, the <a href="/how-to-redeem/">error checklist on the how-to page</a> covers the usual reasons.</p>
<div class="rule"><p><b>Expiry is counted from the drop date.</b> A livestream code&rsquo;s clock starts at the stream, not at the day you found it — which is why stream codes are already most of the way to expiry by the time a list picks them up.</p></div>
</section>

<section>
<h2 class="sec">The three states</h2>
<p class="sec-sub">Every code on this site is in exactly one of these states. The state is shown on the code itself — never hidden in a footnote.</p>
<div class="states">
<div class="state"><span class="tag live">Active</span><h3>Listed, with its expiry</h3><p>At least two independent sources list it, no published deadline has passed, and no credible source disagrees. Shown on the hub with its rewards and its expiry state.</p></div>
<div class="state"><span class="tag flag">Disputed</span><h3>Sources disagree</h3><p>Most sources list it as working and one lists it as expired — or it works only sometimes. Shown with a flag that says exactly what the disagreement is, and re-checked on every rebuild.</p></div>
<div class="state"><span class="tag gone">Expired</span><h3>Off the active list</h3><p>A published deadline has passed, or a second major source marks it expired. It leaves the active list the same day it is caught. Expired livestream codes are listed with their dates on the livestream page.</p></div>
</div>
</section>

<section>
<h2 class="sec">When sources disagree</h2>
<p class="sec-sub">A disputed code is never hidden and never presented as certain. Two live examples:</p>
<div class="example">
<span class="code">PJ2KEBRAYSRM</span>
<p>Most sources list it as working; one lists it as expired. It is shown on the hub with a disputed flag, and the flag stays until the disagreement is resolved.</p>
</div>
<div class="example">
<span class="code">GENSHINGIFT</span>
<p>A long-running code that works intermittently — it works for some accounts and not others. It is shown with an intermittent note, not as a guaranteed code.</p>
</div>
<div class="rule"><p><b>The rule:</b> a disputed code is re-checked on every rebuild, and it moves off the active list the moment a second major source marks it expired.</p></div>
</section>

<section>
<div class="warn">
<h3>The scam check</h3>
<p><b>No website can generate Primogems.</b> A page that promises unlimited Primogems, or asks for your HoYoverse password, your UID, or a verification code, is a scam — close it. The only place to redeem a code is HoYoverse&rsquo;s own redemption page, or in-game. This site never asks for your login, your password, or your UID.</p>
</div>
</section>

<section>
<h2 class="sec">How often the list moves</h2>
<p class="sec-sub">The list is quiet most days and busy on stream days. The cadence:</p>
<div class="cadence">
<div class="row"><span class="when">Livestream day</span><span class="what">New codes go live <b>within hours of the stream</b>, with the exact UTC deadline printed on each one.</span></div>
<div class="row"><span class="when">Every week</span><span class="what">The whole live list is <b>re-verified, top to bottom</b> — every code, every expiry, every disputed flag.</span></div>
<div class="row"><span class="when">Every rebuild</span><span class="what">The prune runs: <b>expired codes leave the active list the same day</b> they are caught.</span></div>
<div class="row"><span class="when">Between streams</span><span class="what">Mostly quiet. A few extra codes appear from <b>creators and events</b> — each one goes through the same five steps.</span></div>
</div>
</section>

<section>
<h2 class="sec">Questions, answered</h2>
{{FAQ_HTML}}
</section>
</div>
</main>

<footer class="site"><div class="wrap">
<p>Free Genshin Codes is a fan-run site. It is not affiliated with, endorsed by, or connected to HoYoverse or Genshin Impact. Codes belong to HoYoverse.</p>
<p style="margin-top:8px">Contact: <a href="mailto:contact@freegenshincodes.com">contact@freegenshincodes.com</a></p>
<div class="flinks"><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/privacy/">Privacy</a><a href="/how-we-check/">How We Check</a></div>
</div></footer>
</body>
</html>
"""


def check_faq_for(trio_active):
    """How-we-check FAQ with the 7.3 trio wording resolved from the build
    clock — 'ends' while the trio is live, 'ended' after the deadline."""
    trio_ended = (
        "ends December 7, 2026, at 04:00 UTC."
        if trio_active else
        "ended December 7, 2026, at 04:00 UTC."
    )
    return [
        (q, a.replace("{{TRIO_ENDED}}", trio_ended))
        for q, a in CHECK_FAQ
    ]


def check_faq_html(faq=None):
    import html as _html
    parts = []
    for q, a in (faq if faq is not None else CHECK_FAQ):
        # Answers render as plain text, exactly as in the JSON-LD — no links
        # inside answers, so visible text and JSON-LD match word for word.
        parts.append(
            f'<div class="faq-item"><h3>{_html.escape(q)}</h3>'
            f"<p>{_html.escape(a)}</p></div>"
        )
    return "".join(parts)


def check_faq_json_ld(faq=None):
    data = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in (faq if faq is not None else CHECK_FAQ)
        ],
    }
    return json.dumps(data, ensure_ascii=False)


def render_check(as_of):
    trio_active = as_of < TRIO_EXPIRY
    faq = check_faq_for(trio_active)
    trio_body = (
        "ends December 7, 2026, at 04:00 UTC."
        if trio_active else
        "ended December 7, 2026, at 04:00 UTC."
    )
    html = CHECK_TEMPLATE
    html = html.replace("{{TRIO_BODY}}", trio_body)
    html = html.replace("{{FAQ_HTML}}", check_faq_html(faq))
    html = html.replace("{{FAQ_JSON}}", check_faq_json_ld(faq))
    return html, {"faq_count": len(CHECK_FAQ)}


# ---------------------------------------------------------------------------
# Utility pages — sixth, seventh, eighth pages. Short, honest, no FAQPage,
# no sameAs. Each a DIFFERENT simple shape, same Direction A tokens.
# /about/ = statement page with a do / never-do pair.
# /contact/ = one contact card, email only, no form.
# /privacy/ = short numbered policy list, written from what the site
# actually does: Google Analytics counts visits (no personal data), no
# accounts, no ads; static HTML on GitHub Pages; fonts from Google Fonts.
# GA4 added Dec 6, 2026 (G-6FQND3GT3R) — the privacy page was rewritten
# the same day so it stays true. No pixel, no localStorage use.
# ---------------------------------------------------------------------------
UTIL_HEAD = """<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="index, follow">
<link rel="icon" type="image/png" href="/assets/favicon.png">
<link rel="apple-touch-icon" href="/assets/favicon.png">
<meta property="og:image" content="https://freegenshincodes.com/assets/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Free Genshin Codes — all active redeem codes">
<meta name="twitter:card" content="summary_large_image">
"""

UTIL_STYLE = """:root{--bg:#0D1226;--panel:#141B3D;--gold:#D8B56D;--ink:#F4F1E6;--peri:#8FA3D9;--aqua:#A8D8EA;--line:rgba(216,181,109,.28);--line-soft:rgba(143,163,217,.22)}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--ink);font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.6;font-size:16px}
a{color:var(--aqua);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:860px;margin:0 auto;padding:0 18px}
header.site{border-bottom:1px solid var(--line)}
.nav{display:flex;align-items:center;gap:10px;padding:16px 0;flex-wrap:wrap}
.brand{font-family:Cinzel,Georgia,serif;font-weight:700;font-size:19px;letter-spacing:.06em;color:var(--gold);white-space:nowrap}
.brand .star{color:var(--aqua)}
nav.links{margin-left:auto;display:flex;gap:18px;flex-wrap:wrap;font-size:14px}
nav.links a{color:var(--peri)}
nav.links a:hover{color:var(--gold)}
.crumb{font-size:13px;color:var(--peri);padding:18px 0 0}
.crumb a{color:var(--peri)}
.pagehead{padding:20px 0 8px;border-bottom:1px solid var(--line)}
.pagehead h1{font-family:Cinzel,Georgia,serif;font-size:clamp(26px,4.4vw,38px);line-height:1.18;color:var(--ink)}
.pagehead .sub{color:var(--peri);margin-top:10px;max-width:640px}
.reviewed{font-size:12.5px;color:var(--peri);margin-top:10px}
.chip-link{display:inline-block;margin-top:16px;font-size:14px;font-weight:600;color:var(--aqua);border:1px solid rgba(168,216,234,.5);border-radius:999px;padding:8px 16px;background:rgba(168,216,234,.08)}
.chip-link:hover{background:rgba(168,216,234,.16);text-decoration:none}
section{padding:28px 0 4px}
h2.sec{font-family:Cinzel,Georgia,serif;font-size:22px;color:var(--gold);margin-bottom:4px}
.sec-sub{color:var(--peri);font-size:14.5px;margin-bottom:14px}
section p.body{font-size:15px;color:var(--peri);margin-top:10px}
section p.body b{color:var(--ink)}
footer.site{border-top:1px solid var(--line);margin-top:34px;padding:26px 0 40px;color:var(--peri);font-size:13.5px}
footer.site .flinks{display:flex;gap:18px;flex-wrap:wrap;margin-top:12px}"""

UTIL_NAV = """<header class="site"><div class="wrap"><div class="nav">
<span class="brand"><span class="star">&#10022;</span> FREE GENSHIN CODES</span>
<nav class="links"><a href="/">Codes</a><a href="/livestream-codes/">Livestream Codes</a><a href="/how-to-redeem/">How to Redeem</a><a href="/free-primogems/">Free Primogems</a><a href="/how-we-check/">How We Check</a></nav>
</div></div></header>"""

UTIL_FOOTER = """<footer class="site"><div class="wrap">
<p>Free Genshin Codes is a fan-run site. It is not affiliated with, endorsed by, or connected to HoYoverse or Genshin Impact. Codes belong to HoYoverse.</p>
<p style="margin-top:8px">Contact: <a href="mailto:contact@freegenshincodes.com">contact@freegenshincodes.com</a></p>
<div class="flinks"><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/privacy/">Privacy</a><a href="/how-we-check/">How We Check</a></div>
</div></footer>"""


def _util_schema(page_name, page_url):
    site = {"@context": "https://schema.org", "@type": "WebSite",
            "name": "Free Genshin Codes", "url": "https://freegenshincodes.com/"}
    org = {"@context": "https://schema.org", "@type": "Organization",
           "name": "Free Genshin Codes", "url": "https://freegenshincodes.com/"}
    crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList",
             "itemListElement": [
                 {"@type": "ListItem", "position": 1, "name": "Home",
                  "item": "https://freegenshincodes.com/"},
                 {"@type": "ListItem", "position": 2, "name": page_name,
                  "item": page_url}]}
    return "\n".join(
        '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False)
        + "</script>" for d in (crumb, site, org))


ABOUT_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-6FQND3GT3R"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-6FQND3GT3R');
</script>
""" + UTIL_HEAD + """<title>About Free Genshin Codes</title>
<meta name="description" content="Free Genshin Codes is a fan-run list of verified Genshin Impact redeem codes, checked against multiple sources and updated as codes land and expire.">
<link rel="canonical" href="https://freegenshincodes.com/about/">
<meta name="theme-color" content="#0D1226">
<meta property="og:type" content="website">
<meta property="og:title" content="About Free Genshin Codes">
<meta property="og:description" content="A fan-run list of verified Genshin Impact redeem codes. Nothing more, nothing less.">
<meta property="og:url" content="https://freegenshincodes.com/about/">
<meta name="twitter:title" content="About Free Genshin Codes">
<meta name="twitter:description" content="A fan-run list of verified Genshin Impact redeem codes. Nothing more, nothing less.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700&family=Playfair+Display:wght@600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
{{SCHEMA}}
<style>
""" + UTIL_STYLE + """
.duo{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:14px}
@media(max-width:640px){.duo{grid-template-columns:1fr}}
.box{border:1px solid var(--line-soft);border-radius:12px;padding:18px;background:var(--panel)}
.box h3{font-family:Cinzel,Georgia,serif;font-size:17px;color:var(--gold)}
.box ul{margin:10px 0 0 18px;color:var(--peri);font-size:14.5px}
.box ul li{margin-top:6px}
.box ul li b{color:var(--ink)}
</style>
</head>
<body>
""" + UTIL_NAV + """
<main>
<div class="wrap">
<p class="crumb"><a href="/">Home</a> &nbsp;/&nbsp; About</p>

<div class="pagehead">
<h1>About Free Genshin Codes</h1>
<p class="sub">A fan-run list of verified Genshin Impact redeem codes. Nothing more, nothing less.</p>
<p class="reviewed">Last reviewed December 6, 2026.</p>
<a class="chip-link" href="/">See all active Genshin Impact codes &rarr;</a>
</div>

<section>
<p class="body">Free Genshin Codes keeps one list: the Genshin Impact redeem codes that are working right now. Every code on the list is checked against multiple independent sources before it is published, and the list is updated as codes land and expire — livestream codes within hours of the stream, the rest on a weekly re-check.</p>
<p class="body">The site is run by a small team of fans. There are no accounts, no sign-ups, and no ads. The only thing the site asks of a reader is to redeem on HoYoverse&rsquo;s own official page.</p>
<div class="duo">
<div class="box"><h3>What this site does</h3><ul>
<li><b>Lists active codes</b> with their rewards and expiry state.</li>
<li><b>Checks every code</b> against at least two independent sources before publishing it.</li>
<li><b>Flags codes when sources disagree</b>, and re-checks them on every rebuild.</li>
<li><b>Moves expired codes off the active list</b> the same day they are caught.</li>
</ul></div>
<div class="box"><h3>What it never does</h3><ul>
<li><b>Never asks for a login, password, or UID</b> — not on the site, not by email, not anywhere.</li>
<li><b>Never sells, trades, or generates codes.</b></li>
<li><b>Never claims a code is &ldquo;verified working in-game&rdquo;</b> — only that it exists and is listed active.</li>
<li><b>Never pretends to be HoYoverse.</b></li>
</ul></div>
</div>
<p class="body">Free Genshin Codes is <b>not affiliated with, endorsed by, or connected to HoYoverse or Genshin Impact</b>. Genshin Impact and all codes belong to HoYoverse.</p>
<p class="body">How every code is checked, step by step: <a href="/how-we-check/">How We Check</a>. A code that stopped working, or a new one you spotted: <a href="/contact/">tell us</a>.</p>
</section>
</div>
</main>
""" + UTIL_FOOTER + """
</body>
</html>
"""


CONTACT_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-6FQND3GT3R"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-6FQND3GT3R');
</script>
""" + UTIL_HEAD + """<title>Contact Free Genshin Codes</title>
<meta name="description" content="Contact Free Genshin Codes: report a code that stopped working, a new code you spotted, or a correction. Email only — never a password or login.">
<link rel="canonical" href="https://freegenshincodes.com/contact/">
<meta name="theme-color" content="#0D1226">
<meta property="og:type" content="website">
<meta property="og:title" content="Contact Free Genshin Codes">
<meta property="og:description" content="Email is the only way to reach us — there is no form, no account, and no chat.">
<meta property="og:url" content="https://freegenshincodes.com/contact/">
<meta name="twitter:title" content="Contact Free Genshin Codes">
<meta name="twitter:description" content="Email is the only way to reach us — there is no form, no account, and no chat.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700&family=Playfair+Display:wght@600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
{{SCHEMA}}
<style>
""" + UTIL_STYLE + """
.card{border:1px solid var(--line-soft);border-radius:14px;padding:24px;background:var(--panel);margin-top:16px;text-align:center}
.card .mailbtn{display:inline-block;margin-top:14px;font-size:16px;font-weight:700;color:#0D1226;background:var(--gold);border-radius:10px;padding:12px 24px}
.card .mailbtn:hover{text-decoration:none;opacity:.92}
.card p{color:var(--peri);font-size:14.5px;margin-top:10px}
.report{margin-top:16px}
.report li{color:var(--peri);font-size:15px;margin-top:8px;margin-left:18px}
.report li b{color:var(--ink)}
.warn{border:1px solid var(--gold);border-radius:14px;padding:20px;background:rgba(216,181,109,.07);margin-top:16px}
.warn h3{font-family:Cinzel,Georgia,serif;font-size:18px;color:var(--gold)}
.warn p{margin-top:8px;font-size:15px;color:var(--peri)}
.warn p b{color:var(--ink)}
</style>
</head>
<body>
""" + UTIL_NAV + """
<main>
<div class="wrap">
<p class="crumb"><a href="/">Home</a> &nbsp;/&nbsp; Contact</p>

<div class="pagehead">
<h1>Contact</h1>
<p class="sub">Email is the only way to reach us — there is no form, no account, and no chat.</p>
<p class="reviewed">Last reviewed December 6, 2026.</p>
<a class="chip-link" href="/">See all active Genshin Impact codes &rarr;</a>
</div>

<section>
<div class="card">
<h2 class="sec">Email us</h2>
<a class="mailbtn" href="mailto:contact@freegenshincodes.com">contact@freegenshincodes.com</a>
<p>We read every email. Corrections to the code list go live on the next rebuild.</p>
</div>
<h2 class="sec" style="margin-top:24px">What to report</h2>
<ul class="report">
<li><b>A code that stopped working</b> — tell us the code and what happened when you tried it.</li>
<li><b>A new code you spotted</b> — tell us the code and where you saw it.</li>
<li><b>A correction</b> — a wrong reward, a wrong date, or a broken link anywhere on the site.</li>
</ul>
<div class="warn">
<h3>Never send your password, login details, or UID</h3>
<p><b>We will never ask for them — not by email, not anywhere.</b> If someone claiming to be this site asks for them, it is not us.</p>
</div>
</section>
</div>
</main>
""" + UTIL_FOOTER + """
</body>
</html>
"""


PRIVACY_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-6FQND3GT3R"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-6FQND3GT3R');
</script>
""" + UTIL_HEAD + """<title>Privacy Policy — Free Genshin Codes</title>
<meta name="description" content="Privacy policy for Free Genshin Codes: Google Analytics counts visits — no personal data, no accounts, no ads.">
<link rel="canonical" href="https://freegenshincodes.com/privacy/">
<meta name="theme-color" content="#0D1226">
<meta property="og:type" content="website">
<meta property="og:title" content="Privacy Policy — Free Genshin Codes">
<meta property="og:description" content="Short version: only Google Analytics counts visits — nothing personal.">
<meta property="og:url" content="https://freegenshincodes.com/privacy/">
<meta name="twitter:title" content="Privacy Policy — Free Genshin Codes">
<meta name="twitter:description" content="Short version: only Google Analytics counts visits — nothing personal.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700&family=Playfair+Display:wght@600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet">
{{SCHEMA}}
<style>
""" + UTIL_STYLE + """
.policy{counter-reset:point;list-style:none;margin-top:14px}
.policy li{counter-increment:point;padding:16px 0 16px 58px;position:relative;border-top:1px solid var(--line-soft)}
.policy li:first-child{border-top:0}
.policy li::before{content:counter(point);position:absolute;left:0;top:14px;width:36px;height:36px;border-radius:50%;background:rgba(216,181,109,.15);border:1px solid var(--gold);color:var(--gold);font-weight:700;font-size:16px;display:flex;align-items:center;justify-content:center;font-family:Cinzel,Georgia,serif}
.policy li b{display:block;font-size:16.5px;color:var(--ink)}
.policy li span{display:block;color:var(--peri);font-size:14.5px;margin-top:4px}
</style>
</head>
<body>
""" + UTIL_NAV + """
<main>
<div class="wrap">
<p class="crumb"><a href="/">Home</a> &nbsp;/&nbsp; Privacy</p>

<div class="pagehead">
<h1>Privacy policy</h1>
<p class="sub">Short version: only Google Analytics counts visits — nothing personal.</p>
<p class="reviewed">Last updated December 6, 2026.</p>
<a class="chip-link" href="/">See all active Genshin Impact codes &rarr;</a>
</div>

<section>
<ol class="policy">
<li><b>Analytics: Google Analytics only</b><span>This site uses Google Analytics to count visits and see which pages people read. It sets cookies to do that, and collects no names, email addresses, or other personal data. There are no ads and no other tracking scripts.</span></li>
<li><b>No accounts</b><span>There is nothing to sign into. The site itself sets no cookies and stores nothing in your browser — the only cookies are the ones Google Analytics sets to count visits.</span></li>
<li><b>No personal data collected</b><span>There are no forms and no sign-ups, so the site collects no names, no email addresses, and no other personal data from its pages.</span></li>
<li><b>Hosting</b><span>The site is static HTML hosted on GitHub Pages. GitHub may keep server logs of visits under its own privacy policy — that is GitHub&rsquo;s logging, not this site&rsquo;s.</span></li>
<li><b>Fonts</b><span>The site&rsquo;s fonts load from Google Fonts. Google may see that request under its own privacy policy.</span></li>
<li><b>Outbound links</b><span>The only place this site sends you to redeem a code is HoYoverse&rsquo;s official redemption page, which has its own privacy policy. Anything you enter there is between you and HoYoverse.</span></li>
<li><b>Contact</b><span>If you email us, we use your address only to reply to you. We do not share it, sell it, or add it to any list.</span></li>
</ol>
</section>
</div>
</main>
""" + UTIL_FOOTER + """
</body>
</html>
"""


def render_about():
    html = ABOUT_TEMPLATE.replace(
        "{{SCHEMA}}", _util_schema("About", "https://freegenshincodes.com/about/"))
    return html


def render_contact():
    html = CONTACT_TEMPLATE.replace(
        "{{SCHEMA}}", _util_schema("Contact", "https://freegenshincodes.com/contact/"))
    return html


def render_privacy():
    html = PRIVACY_TEMPLATE.replace(
        "{{SCHEMA}}", _util_schema("Privacy", "https://freegenshincodes.com/privacy/"))
    return html


if __name__ == "__main__":
    main()
