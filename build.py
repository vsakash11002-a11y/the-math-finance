#!/usr/bin/env python3
"""
build.py — generates one standalone page per calculator from money-maths.html

Run:  python3 build.py [--base https://yoursite.com]

Produces a `site/` folder containing:
  index.html                             hub page linking to all tools
  mortgage-repayment-calculator.html
  mortgage-overpayment-calculator.html
  buy-to-let-yield-calculator.html
  investment-growth-calculator.html
  emi-calculator.html
  step-up-sip-calculator.html
  car-depreciation-calculator.html
  savings-goal-tracker.html
  glossary.html
  sitemap.xml, robots.txt

Each page gets its own <title>, meta description, canonical URL, H1,
breadcrumb + FAQ schema, and cross-links to the other tools.
"""
import re, json, html, os, argparse, shutil

SRC = os.path.join(os.path.dirname(__file__), "src", "money-maths.html")
OUT = os.path.join(os.path.dirname(__file__), "site")

# panel key -> (slug, H1, <title>, meta description, formula tags, FAQ keywords)
PAGES = {
 "repay": ("mortgage-repayment-calculator",
   "Mortgage Repayment Calculator",
   "Mortgage Repayment Calculator — Monthly Payment & Total Interest",
   "Work out your monthly mortgage payment, total interest over the term and loan-to-value ratio. Shows the formula and a worked example. 47 currencies.",
   ["Repayment"], ["monthly mortgage payment","LTV"]),
 "over": ("mortgage-overpayment-calculator",
   "Mortgage Overpayment Calculator",
   "Mortgage Overpayment Calculator — See Interest Saved",
   "See how much interest you save and how many years you cut off your mortgage by overpaying each month. Free, shows the maths, no sign-up.",
   ["Overpayment"], ["overpaying a mortgage"]),
 "btl": ("buy-to-let-yield-calculator",
   "Buy-to-Let Rental Yield Calculator",
   "Buy-to-Let Yield Calculator — Gross, Net & Cash-on-Cash",
   "Calculate gross yield, net yield, monthly cash flow and cash-on-cash return on a rental property. Compare interest-only against repayment financing.",
   ["Buy-to-let"], ["rental yield","gross yield and net yield","interest-only"]),
 "invest": ("investment-growth-calculator",
   "Investment Growth Calculator",
   "Investment Growth Calculator with Monte Carlo Simulation",
   "Project what regular investing could grow into as a range of outcomes, not one smooth line. 1,500 simulations show your odds of hitting a target.",
   ["Invest"], ["investment growth is calculated"]),
 "emi": ("emi-calculator",
   "EMI Calculator for Personal & Car Loans",
   "EMI Calculator — Personal & Car Loan Monthly Instalment",
   "Calculate the equated monthly instalment on a personal or car loan, total interest, and what it costs as a percentage of the amount borrowed.",
   ["Loan / EMI"], ["EMI calculated"]),
 "sip": ("step-up-sip-calculator",
   "Step-up SIP Calculator",
   "Step-up SIP Calculator — Increase Investments Yearly",
   "Work out what a monthly investment grows into when you raise it each year with pay rises, compared with keeping the amount flat.",
   ["Step-up SIP"], ["step-up SIP"]),
 "dep": ("car-depreciation-calculator",
   "Car Depreciation & True Cost of Ownership Calculator",
   "Car Depreciation Calculator — Resale Value & True Cost",
   "Find what your car will be worth in 5 years and what owning it really costs per month once depreciation and running costs are combined.",
   ["Depreciate"], ["car depreciate","true cost of owning","residual floor"]),
 "goal": ("savings-goal-tracker",
   "Savings Goal Tracker",
   "Savings Goal Tracker — Log Progress & Stay On Track",
   "Set a savings target and date, log contributions as you make them, and see whether your pace is on track. Saved privately in your own browser.",
   ["Goal tracker"], ["save each month to reach"]),
 "inflate": ("inflation-purchasing-power-calculator",
   "Inflation & Purchasing Power Calculator",
   "Inflation Calculator — What Your Money Is Worth Over Time",
   "See what money is really worth over time. Project how much value it loses to future inflation with an up and down band, or check how far prices have risen using real historical data for the UK, US, India, the euro area and the world.",
   ["Inflation"], ["worth in the future", "worth today"]),
}


def soup(src):
    return open(src, encoding="utf-8").read()


def extract(s, pattern, flags=re.S):
    m = re.search(pattern, s, flags)
    return m.group(0) if m else ""


def build(base):
    s = soup(SRC)
    os.makedirs(OUT, exist_ok=True)

    head_open = s[:s.index("</head>")]
    style = extract(s, r"<style>.*?</style>")
    fonts = "\n".join(re.findall(r'<link[^>]*fonts[^>]*>', s))
    preconn = "\n".join(re.findall(r'<link rel="preconnect"[^>]*>', s))
    favicon = extract(s, r'<link rel="icon"[^>]*>', 0)
    script = extract(s, r"<script>\n\(function\(\).*?</script>")
    if not script:
        script = extract(s, r"<script>(?!.*application/ld\+json).*?</script>")

    panels = {k: extract(s, r'<section data-panel="%s".*?\n  </section>' % k) for k in PAGES}
    fx_all = re.findall(r'<details class="fx">.*?</details>', s, re.S)
    faq_all = re.findall(r'<details class="fx">\s*<summary><span>([^<]+)</span></summary>\s*<div class="fx-body"><p class="where">(.*?)</p>', s, re.S)
    glossary = extract(s, r'<dl class="glossary">.*?</dl>')
    about = extract(s, r'<section class="ref" id="about".*?\n  </section>')

    def nav(current):
        li = []
        for k, (slug, h1, *_ ) in PAGES.items():
            cls = ' aria-current="page"' if k == current else ""
            li.append('<a class="tab%s" href="%s.html"%s>%s</a>' %
                      (" on" if k == current else "", slug, cls, SHORT[k]))
        return ('<nav aria-label="Calculators"><div class="tabs">%s</div></nav>'
                % "".join(li))

    def page(key, panel_html, title, desc, canon, h1, fx_tags, faq_keys, extra_body=""):
        # matching formula sections
        fx = [f for f in fx_all if any(('>%s<' % t) in f for t in fx_tags)]
        # always append assumptions + currency explainer
        fx += [f for f in fx_all if "Important" in f or "Currency" in f]
        # matching FAQs
        fq = [(q, a) for q, a in faq_all if any(k.lower() in q.lower() for k in faq_keys)]
        fq_html = "".join(
            '<details class="fx"><summary><span>%s</span></summary>'
            '<div class="fx-body"><p class="where">%s</p></div></details>' % (q, a)
            for q, a in fq)

        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "WebApplication", "name": h1, "url": canon,
             "applicationCategory": "FinanceApplication", "operatingSystem": "Any (web browser)",
             "description": desc, "inLanguage": "en-GB", "isAccessibleForFree": True,
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "GBP"}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": base + "/"},
                {"@type": "ListItem", "position": 2, "name": h1, "item": canon}]},
        ]}
        if fq:
            ld["@graph"].append({"@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q,
                 "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}}
                for q, a in fq]})

        related = "".join(
            '<a class="rel-card" href="%s.html"><b>%s</b><span>%s</span></a>'
            % (sl, hh, dd.split(".")[0] + ".")
            for k2, (sl, hh, _t, dd, *_r) in PAGES.items() if k2 != key)

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
<meta name="theme-color" content="#0F5C4A">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="The Money Maths">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:locale" content="en_GB">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{html.escape(title)}">
<meta name="twitter:description" content="{html.escape(desc)}">
{favicon}
{preconn}
{fonts}
<script type="application/ld+json">
{json.dumps(ld, indent=1, ensure_ascii=False)}
</script>
{style}
</head>
<body>
<div class="wrap">
  <div class="sitebar">
    <a class="home" href="index.html" aria-label="The Money Maths — home">
      <span class="logo" aria-hidden="true">M</span>
      <span class="wordmark">The Money<em> Maths</em></span>
    </a>
    <nav aria-label="Site"><a href="index.html">All calculators</a><a href="glossary.html">Glossary</a></nav>
  </div>
  <header>
    <p class="crumbs"><a href="index.html">Home</a><span>/</span>{html.escape(h1)}</p>
    <h1 class="mark">{html.escape(h1)}</h1>
    <p class="tagline">{html.escape(desc)}</p>
    <div class="toprow">
      {nav(key)}
      <div class="curwrap"><label class="sr-only" for="cur-select">Currency</label>
        <select id="cur-select" aria-label="Currency"></select></div>
    </div>
  </header>

  <main>
{panel_html}
  </main>

  <section class="ref" id="formulas">
    <h2 class="ref-head">How the maths works</h2>
    <p class="ref-sub">The formula behind this calculator, with a worked example built from your own inputs.</p>
    {"".join(fx)}
  </section>

  {f'<section class="ref" id="faq"><h2 class="ref-head">Frequently asked questions</h2><p class="ref-sub">Direct answers about this calculator.</p>{fq_html}</section>' if fq else ''}

  <section class="ref" id="more">
    <h2 class="ref-head">Other calculators</h2>
    <p class="ref-sub">All free, all showing their working.</p>
    <div class="rel-grid">{related}</div>
  </section>

  {about}
  {extra_body}

  <footer>
    <p style="margin-bottom:8px">Last updated <time datetime="2026-07-23">23 July 2026</time> ·
      <a href="glossary.html">Glossary</a> · <a href="index.html">All calculators</a></p>
    Estimates only · Not financial advice · All maths runs locally in your browser
  </footer>
</div>
{script}
</body>
</html>"""

    # ---- tool pages
    for key, (slug, h1, title, desc, fx_tags, faq_keys) in PAGES.items():
        canon = f"{base}/{slug}.html"
        p = panels[key]
        p = re.sub(r'\sclass="hidden"', "", p)          # always visible on its own page
        p = re.sub(r'<h2 class="tool-h">.*?</h2>', "", p, flags=re.S)  # H1 covers it
        p = re.sub(r'<p class="tool-intro">.*?</p>', "", p, flags=re.S)
        open(f"{OUT}/{slug}.html", "w", encoding="utf-8").write(
            page(key, p, title, desc, canon, h1, fx_tags, faq_keys))

    # ---- glossary page
    g_ld = {"@context": "https://schema.org", "@type": "DefinedTermSet",
            "name": "Finance terms in plain English", "url": f"{base}/glossary.html"}
    open(f"{OUT}/glossary.html", "w", encoding="utf-8").write(f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Finance Terms Explained in Plain English | Money Maths</title>
<meta name="description" content="Plain-English definitions of mortgage, loan, property, investment and depreciation terms — LTV, APR, EMI, SIP, yield, amortisation, depreciation and more.">
<link rel="canonical" href="{base}/glossary.html">
<meta name="robots" content="index, follow">
{favicon}{preconn}
{fonts}
<script type="application/ld+json">{json.dumps(g_ld, ensure_ascii=False)}</script>
{style}</head>
<body><div class="wrap">
<div class="sitebar">
<a class="home" href="index.html" aria-label="The Money Maths — home"><span class="logo" aria-hidden="true">M</span><span class="wordmark">The Money<em> Maths</em></span></a>
<nav aria-label="Site"><a href="index.html">All calculators</a></nav></div>
<header><p class="crumbs"><a href="index.html">Home</a><span>/</span>Glossary</p>
<h1 class="mark">Finance terms in plain English</h1>
<p class="tagline">Every term used across these calculators, explained without jargon.</p></header>
<main><section class="ref">{glossary}</section></main>
<footer><p><a href="index.html">All calculators</a></p>Not financial advice</footer>
</div></body></html>""")

    # ---- index hub
    GROUPS = [
        ("Borrowing", ["repay", "over", "emi"]),
        ("Investing & saving", ["invest", "sip", "goal", "inflate"]),
        ("Property & assets", ["btl", "dep"]),
    ]
    def card(k):
        sl, hh, _t, dd, *_r = PAGES[k]
        return ('<a class="rel-card" href="%s.html"><b>%s</b><span>%s</span>'
                '<span class="go">Open calculator &rarr;</span></a>' % (sl, hh, dd))
    cards = "".join(
        '<div class="group"><div class="group-h">%s</div><div class="rel-grid">%s</div></div>'
        % (title, "".join(card(k) for k in keys))
        for title, keys in GROUPS)
    idx_ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "name": "The Money Maths", "url": base + "/", "inLanguage": "en-GB"},
        {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": hh, "url": f"{base}/{sl}.html"}
            for i, (sl, hh, *_x) in enumerate(v for v in PAGES.values())]}]}
    open(f"{OUT}/index.html", "w", encoding="utf-8").write(f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Free Finance Calculators That Show Their Working | Money Maths</title>
<meta name="description" content="Nine free calculators — mortgage, overpayment, buy-to-let yield, investment, EMI, step-up SIP, car depreciation, a savings goal tracker and an inflation and purchasing power tool. Every formula shown.">
<link rel="canonical" href="{base}/">
<meta name="robots" content="index, follow">
<meta property="og:title" content="Free Finance Calculators That Show Their Working">
<meta property="og:description" content="Mortgage, EMI, SIP, buy-to-let, depreciation and savings goal calculators. No sign-up, no tracking, every formula on the page.">
<meta property="og:url" content="{base}/">
{favicon}{preconn}
{fonts}
<script type="application/ld+json">{json.dumps(idx_ld, indent=1, ensure_ascii=False)}</script>
{style}</head>
<body><div class="wrap">
<div class="sitebar">
<a class="home" href="index.html" aria-label="The Money Maths — home"><span class="logo" aria-hidden="true">M</span><span class="wordmark">The Money<em> Maths</em></span></a>
<nav aria-label="Site"><a href="glossary.html">Glossary</a><a href="#about">About</a></nav></div>
<header class="hero">
<h1>Finance calculators that <em>show their working</em>.</h1>
<p>Nine tools for the money maths most people guess at — what a mortgage really costs, what overpaying saves, what a car loses in value, whether you will actually hit your savings goal, and what inflation quietly does to your money. Every formula is printed on the page and every term explained in plain English.</p>
<div class="trust">
  <span class="chip">Free, no sign-up</span>
  <span class="chip">No adverts or affiliate links</span>
  <span class="chip">Private by default</span>
  <span class="chip">47 currencies</span>
</div>
</header>
<main>{cards}
<section class="ref"><h2 class="ref-head">Not sure where to start?</h2>
<p class="ref-sub">If you are weighing up a purchase, the <a href="car-depreciation-calculator.html">depreciation calculator</a> is the one people find most surprising — it shows the cost that never arrives as a bill. If you are saving toward something, start with the <a href="savings-goal-tracker.html">goal tracker</a>, the only tool here that remembers your progress. Unfamiliar with a term? The <a href="glossary.html">glossary</a> explains all 55 of them without jargon.</p>
</section></main>
{about}
<footer><p><a href="glossary.html">Glossary</a></p>Estimates only · Not financial advice</footer>
</div></body></html>""")

    # ---- sitemap + robots
    urls = [f"{base}/", f"{base}/glossary.html"] + [f"{base}/{v[0]}.html" for v in PAGES.values()]
    sm = "\n".join(f"  <url><loc>{u}</loc><lastmod>2026-07-23</lastmod></url>" for u in urls)
    open(f"{OUT}/sitemap.xml", "w", encoding="utf-8").write(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}\n</urlset>\n')
    open(f"{OUT}/robots.txt", "w", encoding="utf-8").write(
        f"User-agent: *\nAllow: /\n\nSitemap: {base}/sitemap.xml\n")

    print(f"Built {len(PAGES)+2} pages into {OUT}/")
    for f in sorted(os.listdir(OUT)):
        print("  ", f)


SHORT = {"repay": "Mortgage", "over": "Overpay", "btl": "Buy-to-let", "invest": "Invest",
         "emi": "Loan / EMI", "sip": "Step-up SIP", "dep": "Depreciate", "goal": "Goal tracker",
         "inflate": "Inflation"}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://example.com",
                    help="Site base URL, no trailing slash")
    a = ap.parse_args()
    build(a.base.rstrip("/"))
