# The Money Maths

Nine finance calculators that show their working. Static site, no build
dependencies, no tracking, no backend — everything runs in the browser.

**Tools:** mortgage repayment · mortgage overpayment · buy-to-let yield ·
investment growth (Monte Carlo) · EMI / personal loan · step-up SIP ·
car depreciation & true cost of ownership · savings goal tracker ·
inflation & purchasing power (with optional live World Bank update)

---

## Quick start

```bash
# generate the site
python3 build.py --base https://yourdomain.com

# preview locally
cd site && python3 -m http.server 8000   # → http://localhost:8000
```

That's it. No npm, no bundler, no framework.

---

## How it works

```
project/
├── src/
│   └── money-maths.html      ← THE MASTER FILE. Edit this.
├── build.py                  ← generates site/ from the master
├── site/                     ← GENERATED OUTPUT. Never edit by hand.
│   ├── index.html
│   ├── mortgage-repayment-calculator.html
│   ├── … 7 more calculator pages
│   ├── glossary.html
│   ├── sitemap.xml
│   └── robots.txt
└── financial_analysis.py     ← standalone Python analysis pipeline
```

`src/money-maths.html` is a single self-contained file holding all nine
calculators as tab panels, plus shared CSS, JS, glossary and formula
reference. `build.py` splits it into one standalone page per calculator,
giving each its own `<title>`, meta description, canonical URL, `<h1>`,
breadcrumb and FAQ schema, and cross-links.

**Edit the master, then rebuild.** Editing files in `site/` directly will
be overwritten on the next build.

### Adding a calculator

1. Add a `<section data-panel="key">` to `src/money-maths.html`
2. Add a `calcKey()` function, guarded with
   `if(!document.getElementById("…")) return;` so it runs standalone
3. Call it from `recalcAll()`
4. Add an entry to the `PAGES` dict in `build.py` (slug, H1, title,
   description, formula tags, FAQ keywords)
5. Rebuild

---

## Deploying

The `site/` folder is plain static files — host it anywhere.

**GitHub Pages:** push, then Settings → Pages → deploy from `/site`.
**Netlify / Vercel / Cloudflare Pages:** build command
`python3 build.py --base https://yourdomain.com`, publish directory `site`.

### Before going live

- [ ] Run with your real `--base` URL (fixes canonicals, `og:url`, sitemap)
- [ ] Replace `you@example.com` in the About section of the master file
- [ ] Add a 1200×630 OG image and `og:image` / `twitter:image` tags
- [ ] Optional: add a named author with real credentials — the strongest
      E-E-A-T signal for financial content. Do not invent one.

---

## Testing

Tests use `jsdom` to drive the real DOM — clicking tabs, typing into
inputs, and checking output against independently calculated values.

```bash
npm install jsdom --no-save
node tests/run.js
```

Covers: formula accuracy vs. closed-form maths, edge cases (zero rates,
blank inputs, negative cash flow, past dates), all 47 currencies, per-page
SEO uniqueness, schema validity, link integrity, and no-JS crawlability.

---

## Notes on the maths

Every formula is documented on the page itself under *How the maths works*,
with a worked example generated from live inputs. Key points:

- Interest compounds monthly on the outstanding balance
- **Net yield excludes the mortgage** — financing is a separate decision
  from how the property itself performs. Use cash-on-cash for your own
  money's return.
- The investment tab is a seeded Monte Carlo (1,500 runs), so identical
  inputs give identical results. That is for consistency, not because the
  future is predictable.
- Currency selection **relabels, it does not convert.** No exchange rates.

## Limitations

Estimating tools, not advice. Exclude fees, stamp duty, early repayment
charges, tax, void periods, maintenance and inflation. Not financial advice.

## Licence

MIT
