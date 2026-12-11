"""build.py -- static catalogue page for the AntTerrClim objects.

Reads manifest.tsv (key, bytes, last_modified: a listing of the bucket
prefix) and writes index.html: a variable reference table and, per variable,
a grid of model chain by period and domain showing how many files exist;
and catalogue.js, the same index for viewer.html. No data file is opened. DATA_BASE_URL is the one place the public address
of the objects goes once there is one.

  python3 build.py
"""
import csv, html, json, re, collections, pathlib

DATA_BASE_URL = "https://projects.pawsey.org.au/aad-derived/antterrclim/cog/"   # manifest keys are relative to this
HERE = pathlib.Path(__file__).parent
NAME = re.compile(r"^AntTerrClim_(?P<var>[^_]+)_(?P<domain>[^_]+)_(?P<gcm>[^_]+)_(?P<rcm>[^_]+)"
                  r"_(?P<period>\d{4}-\d{4})(?:_(?P<month>\d{2}))?\.tif$")

# description, units; confirmed=False where the wording is inferred from the
# processing scripts or the variable name and not yet checked with the authors
BIO = ["Annual mean temperature", "Mean diurnal range", "Isothermality", "Temperature seasonality",
       "Max temperature of warmest month", "Min temperature of coldest month", "Temperature annual range",
       "Mean temperature of wettest quarter", "Mean temperature of driest quarter",
       "Mean temperature of warmest quarter", "Mean temperature of coldest quarter",
       "Annual precipitation", "Precipitation of wettest month", "Precipitation of driest month",
       "Precipitation seasonality", "Precipitation of wettest quarter", "Precipitation of driest quarter",
       "Precipitation of warmest quarter", "Precipitation of coldest quarter"]
VARS = {
    "temp": ("Mean near-surface air temperature", "°C"),
    "tempmin": ("Mean daily minimum near-surface air temperature", "°C"),
    "tempmax": ("Mean daily maximum near-surface air temperature", "°C"),
    "vpd": ("Mean vapour pressure deficit", "Pa"),
    "solarnetmean": ("Mean net shortwave radiation (downward minus upward)", "MJ/m²/day"),
    "solarnettot": ("Total net shortwave radiation (downward minus upward)", "MJ/m²"),
    "degday0": ("Total degree-days above 0 °C", "°C day"),
    "degdayminus5": ("Total degree-days above -5 °C", "°C day"),
    "precipmean": ("Mean daily precipitation", "mm/day"),
    "preciptot": ("Total precipitation", "mm"),
    "relhumid": ("Mean near-surface relative humidity", "%"),
    "windspeed": ("Mean near-surface wind speed", "m/s"),
    "solardownmean": ("Mean downward shortwave radiation", "MJ/m²/day"),
    "solardowntot": ("Total downward shortwave radiation", "MJ/m²"),
    "seaiceconc": ("Mean sea ice concentration", "%"),
    "seaicedist": ("Distance to sea ice (concentration of 15 % or more)", ""),
    "seaiceedge": ("Distance to the sea ice edge (open water, concentration below 15 %)", ""),
}
for i, d in enumerate(BIO, 1):
    VARS[f"bio{i}"] = (f"BIO{i}: {d} (WorldClim definition, predicts::bcvars)", "")
def describe(v):
    m = re.fullmatch(r"seaiceconc(\d+)", v)
    if m:
        return (f"Mean sea ice concentration within {m.group(1)} km", "%")
    return VARS.get(v, ("", ""))

rows = []
skipped = []
for r in csv.DictReader(open(HERE / "manifest.tsv"), delimiter="\t"):
    m = NAME.match(r["key"].rsplit("/", 1)[-1])
    if not m:
        skipped.append(r["key"]); continue
    rows.append({**m.groupdict(), "key": r["key"], "bytes": int(r["bytes"]), "when": r["last_modified"]})

def vkey(v):
    m = re.fullmatch(r"([a-z]+?)(\d*)", v)
    return (m.group(1), int(m.group(2) or 0)) if m else (v, 0)
variables = sorted({r["var"] for r in rows}, key=vkey)
periods = sorted({r["period"] for r in rows})
domains = sorted({r["domain"] for r in rows})
chains = sorted({(r["gcm"], r["rcm"]) for r in rows})
# a chain is expected in a period when any variable has it there
expected = {(r["gcm"], r["rcm"], r["period"]) for r in rows}
count = collections.Counter((r["var"], r["domain"], r["gcm"], r["rcm"], r["period"]) for r in rows)
monthly = {v: any(r["month"] for r in rows if r["var"] == v) for v in variables}
vdomains = {v: sorted({r["domain"] for r in rows if r["var"] == v}) for v in variables}
e = html.escape

def cell(v, d, g, rc, p):
    n, full = count[(v, d, g, rc, p)], 12 if monthly[v] else 1
    if (g, rc, p) not in expected:
        return '<td class="na" title="this model chain has no run for this period">n/a</td>'
    if n == full:
        return f'<td class="ok"><a href="viewer.html#{e("/".join((v, d, g, rc, p)))}">{n}/{full}</a></td>'
    if n == 0:
        return f'<td class="miss">missing</td>'
    return f'<td class="part">partial {n}/{full}</td>'

out = []
total = sum(r["bytes"] for r in rows)
listed = max(r["when"] for r in rows)[:10]
out.append(f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AntTerrClim file catalogue</title>
<style>
:root{{--bg:#f9f9f9;--surface:#fff;--ink:#191919;--ink2:#666;--line:#e7e7e7;--part:#fff3d6;--miss:#fde3e3}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0b0b0b;--surface:#191919;--ink:#efefef;--ink2:#9c9c9c;--line:#303030;--part:#4a3a10;--miss:#4a1c1c}}}}
body{{font:15px/1.5 system-ui,sans-serif;background:var(--bg);color:var(--ink);margin:0}}
main{{max-width:1000px;margin:0 auto;padding:24px 16px 64px}}
h1{{font-size:1.6rem;margin:0 0 4px}} h2{{font-size:1.2rem;margin:40px 0 8px}} h3{{font-size:1rem;margin:28px 0 6px}}
p,li{{max-width:70ch}} .sub{{color:var(--ink2)}}
code{{font:13px ui-monospace,monospace;background:var(--surface);border:1px solid var(--line);border-radius:4px;padding:1px 4px}}
.scroll{{overflow-x:auto}}
table{{border-collapse:collapse;background:var(--surface);font-size:13px;font-variant-numeric:tabular-nums}}
th,td{{border:1px solid var(--line);padding:4px 8px;text-align:left;white-space:nowrap}}
td.wrap{{white-space:normal;min-width:22ch}}
th{{font-weight:600}} td.na{{color:var(--ink2)}} td.part{{background:var(--part)}} td.miss{{background:var(--miss)}}
nav a{{margin-right:8px;white-space:nowrap}} a{{color:inherit}}
</style></head><body><main>
<h1>AntTerrClim file catalogue</h1>
<p class="sub">Draft. {len(rows):,} GeoTIFFs, {total/1e6:,.0f} MB, from a listing of the bucket on {listed}.
Built from file names only; no data file was read.</p>
<p>Monthly and annual climatologies of Antarctic near-surface climate from regional climate models,
on one 10 km grid (667 × 667 cells, EPSG:3031), for three 20-year periods.
{"Files are under <code>" + e(DATA_BASE_URL) + "</code>, as Cloud Optimized GeoTIFFs. A complete series in the tables below links to the <a href=\"viewer.html\">viewer</a>, which draws the file in the browser." if DATA_BASE_URL else "The files do not have a public address yet."}</p>
<h2>File names</h2>
<p><code>AntTerrClim_&lt;variable&gt;_&lt;domain&gt;_&lt;gcm&gt;_&lt;rcm&gt;_&lt;period&gt;_&lt;MM&gt;.tif</code><br>
Monthly files end in the month number, <code>01</code> to <code>12</code>; annual files (the bioclim variables) have no month field.
Each file sits in <code>v1/&lt;variable&gt;/&lt;period&gt;/&lt;gcm&gt;/&lt;rcm&gt;/&lt;domain&gt;/</code>.</p>
<ul>
<li>Domains: {", ".join(f"<code>{e(d)}</code>" for d in domains)}</li>
<li>Periods: {", ".join(f"<code>{e(p)}</code>" for p in periods)} (the first is historical, or evaluation for ERA5; the later two are SSP3-7.0)</li>
<li>Model chains (driving model, regional model): {", ".join(f"<code>{e(g)}_{e(rc)}</code>" for g, rc in chains)}</li>
</ul>
<h2>Variables</h2>
<p class="sub">Descriptions and units are taken from the processing scripts and the variable names, and are not yet confirmed by the authors. A blank unit is one not yet known.</p>
<div class="scroll"><table><tr><th>Variable</th><th>Description</th><th>Units</th><th>Cadence</th><th>Domains</th><th>Files</th></tr>""")
for v in variables:
    d, u = describe(v)
    n = sum(1 for r in rows if r["var"] == v)
    out.append(f'<tr><td><a href="#{e(v)}"><code>{e(v)}</code></a></td><td class="wrap">{e(d)}</td><td>{e(u)}</td>'
               f'<td>{"monthly" if monthly[v] else "annual"}</td><td>{e(", ".join(vdomains[v]))}</td><td>{n}</td></tr>')
out.append("</table></div>")

# completeness
groups = [(v, d, g, rc, p) for v in variables for d in vdomains[v] for g, rc in chains for p in periods
          if (g, rc, p) in expected]
full = lambda k: count[k] == (12 if monthly[k[0]] else 1)
nfull = sum(1 for k in groups if full(k))
out.append(f"""<h2>What is in the bucket</h2>
<p>One cell is one series: a variable, domain, model chain and period, holding 12 monthly files or 1 annual file.
{nfull:,} of {len(groups):,} series are complete. A cell reads <b>n/a</b> where that model chain has no run for the period.</p>""")
gaps = [k for k in groups if not full(k)]
if gaps:
    byvar = collections.OrderedDict()
    for k in gaps:
        byvar.setdefault(k[0], []).append(k)
    out.append("<p>Variables with gaps: " + ", ".join(
        f'<a href="#{e(v)}"><code>{e(v)}</code></a> ({len(ks)})' for v, ks in byvar.items()) + ".</p>")
for v in variables:
    out.append(f'<h3 id="{e(v)}"><code>{e(v)}</code> <span class="sub">{e(describe(v)[0])}</span></h3><div class="scroll"><table>')
    out.append("<tr><th rowspan=2>Model chain</th>" + "".join(
        f'<th colspan={len(periods)}>{e(d)}</th>' for d in vdomains[v]) + "</tr>")
    out.append("<tr>" + "".join(f"<th>{e(p)}</th>" for d in vdomains[v] for p in periods) + "</tr>")
    for g, rc in chains:
        out.append(f"<tr><th>{e(g)} / {e(rc)}</th>" + "".join(
            cell(v, d, g, rc, p) for d in vdomains[v] for p in periods) + "</tr>")
    out.append("</table></div>")
if skipped:
    out.append("<h2>Keys that do not match the pattern</h2><ul>" + "".join(f"<li><code>{e(k)}</code></li>" for k in skipped) + "</ul>")
out.append(f'<p class="sub">Generated by <code>site/build.py</code> from <code>site/manifest.tsv</code>.</p></main></body></html>')
(HERE / "index.html").write_text("\n".join(out))
(HERE / "catalogue.js").write_text("window.CATALOGUE = " + json.dumps({
    "base": DATA_BASE_URL, "listed": listed,
    "variables": {v: {"description": describe(v)[0], "units": describe(v)[1], "monthly": monthly[v]} for v in variables},
    "series": sorted("/".join(k) for k in groups if full(k)),
}, ensure_ascii=False, separators=(",", ":")) + ";\n")
print(f"{len(rows)} files, {len(variables)} variables, {nfull}/{len(groups)} series complete, {len(skipped)} unmatched keys")
print("gaps:", collections.Counter(k[0] for k in gaps).most_common())
