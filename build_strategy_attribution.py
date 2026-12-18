#!/usr/bin/env python3
"""Builds /strategy-attribution — the product page for the leased strategy-attribution software.

Product: fund houses send trades, end-of-day portfolio snapshots and AUM; we map every trade to a
strategy and attribute the fund's return daily / weekly / monthly, down to option Greeks and
yield-curve moves, with diagnostics on what each strategy could do better.
Full internal spec: content/product/strategy-attribution-spec.md (not served publicly).

Pricing is "on request" until the company sets numbers — edit LEASE below.

    python build_strategy_attribution.py
"""
import sitetpl as T

URL = T.SITE + "/strategy-attribution"
TITLE = "Strategy attribution software for fund houses | SIFintel"
DESC = ("Leased software for fund houses: send trades, end-of-day positions and AUM; every trade is mapped "
        "to a strategy and the fund's return is attributed daily, weekly and monthly, down to option Greeks "
        "and yield-curve moves, with diagnostics on what each strategy could do better.")

# Illustrative one-day attribution for a hybrid long-short fund, in basis points of AUM.
# (strategy, [(driver, bp), ...]) — totals are computed, so the table always adds up.
EXAMPLE = [
    ("Core long equity", [("Market (beta)", 12.1), ("Sector allocation", 1.9), ("Stock selection", 4.9), ("Trading (vs close)", -0.5)]),
    ("Index hedge", [("Delta", -8.9), ("Basis &amp; roll", 0.3)]),
    ("Covered calls", [("Theta", 3.0), ("Delta", -1.2), ("Gamma", -0.4), ("Vega", 0.7)]),
    ("Index short strangles", [("Theta", 1.4), ("Gamma", -1.1), ("Vega", 0.3)]),
    ("Cash&ndash;futures arbitrage", [("Locked carry", 1.0), ("Basis noise", -0.1)]),
    ("Fixed income", [("Carry", 1.1), ("Roll-down", 0.2), ("Curve shift", -0.3), ("Curve twist", 0.5), ("Butterfly", 0.0), ("Credit spread", 0.1)]),
    ("Costs", [("Brokerage, STT &amp; fees", -0.6)]),
    ("Expenses", [("TER accrual", -0.4)]),
    ("Residual", [("Unexplained (pricing / timing)", 0.02)]),
]

# (plan, what it covers, price)
LEASE = [
    ("Pilot", "One scheme, 6&ndash;12 months of history, run in parallel and reconciled to your NAV", "On request"),
    ("Scheme licence", "Annual lease per scheme: daily, weekly and monthly attribution, diagnostics, app and API", "On request"),
    ("Fund-house licence", "All schemes, cross-scheme strategy views, investment-committee packs", "On request"),
    ("Private deployment", "Runs in your own cloud account or data centre", "On request"),
]

STRATEGIES = [
    ("Equity", "Core long, tactical and sector tilts, directional shorts"),
    ("Relative value", "Pairs, sector-neutral and long-short baskets"),
    ("Hedging", "Index beta hedges, protective puts and collars, tail hedges"),
    ("Arbitrage &amp; carry", "Cash&ndash;futures, calendar rolls, dividend and special-situation arbitrage"),
    ("Option income", "Covered calls, put writing, strangles, straddles, iron condors"),
    ("Volatility", "Event straddles, calendar and skew trades"),
    ("Fixed income", "Duration, steepeners and flatteners, roll-down carry, credit carry, liquidity"),
    ("Allocation", "Equity, debt, gold, silver and REIT/InvIT switches for allocator funds"),
]

DIAGNOSTICS = [
    ("Covered calls", "Premium and theta earned against the upside given back when stocks rally through the strike. "
     "Replays the same months with strikes further out of the money, or with no writing through results weeks."),
    ("Option writing", "Theta earned against gamma and vega lost, by implied-volatility percentile at entry and around "
     "events (results, RBI policy, budget, expiry week). Shows which entries the premium actually paid for."),
    ("Hedges", "Hedge effectiveness, beta drift between rebalances, and the cost of protection against the drawdown "
     "it saved. Futures vs puts at the volatility you actually faced."),
    ("Arbitrage", "Realised annualised basis against TREPS after costs and margin. Flags entries below the hurdle "
     "and rolls done at a poor spread."),
    ("Pairs &amp; baskets", "Leftover market beta in trades meant to be neutral, spread half-life, stop discipline."),
    ("Core long", "Selection vs allocation, unintended factor tilts, sizing skill, entry timing, and how names did "
     "after you sold them."),
    ("Fixed income", "Was the curve view right? Separates parallel shift from twist and butterfly, and roll-down captured "
     "from roll-down available."),
    ("Execution", "Implementation shortfall by broker, algorithm, time of day and order size."),
]


def example_table():
    rows, total = [], 0.0
    for strat, drivers in EXAMPLE:
        sub = sum(v for _, v in drivers)
        total += sub
        rows.append(f'<tr><td><strong>{strat}</strong></td><td></td><td style="text-align:right;font-variant-numeric:tabular-nums"><strong>{sub:+.2f}</strong></td></tr>')
        for d, v in drivers:
            rows.append(f'<tr><td></td><td>{d}</td><td style="text-align:right;font-variant-numeric:tabular-nums">{v:+.2f}</td></tr>')
    rows.append(f'<tr><td><strong>Fund return</strong></td><td>Reconciles to NAV</td><td style="text-align:right;font-variant-numeric:tabular-nums"><strong>{total:+.2f}</strong></td></tr>')
    return "\n".join(rows)


MAIN = """
<article class="doc">
<h1>Strategy attribution for fund houses</h1>
<p class="lede">You send us your trades, end-of-day positions and AUM. Every morning you see which strategy made
or lost money yesterday, and why, down to theta, gamma, vega and the shape of the yield curve. You also get
specific evidence on what each strategy could do better.</p>
<p class="meta">Leased software · %(company)s</p>

<div class="callout"><b>Built for long-short books.</b> SIFs and hedged funds run option overwriting, index hedges,
arbitrage, pairs and debt sleeves side by side. A single "stock selection vs allocation" number cannot explain that
P&amp;L. This software attributes it strategy by strategy.</div>

<h2>How it works</h2>
<div class="grid">
<div class="card"><span class="tag">1 · You send</span><h3>Trades, positions, AUM</h3><p>Daily OMS trade blotter, end-of-day
portfolio snapshot from fund accounting, AUM, flows and expense accruals, by SFTP or API.</p></div>
<div class="card"><span class="tag">2 · We map</span><h3>Every trade to a strategy</h3><p>Trades are grouped into
structures (cash plus future, stock plus short call, put plus call) and assigned to your strategy list, each with a
confidence score and an audit trail.</p></div>
<div class="card"><span class="tag">3 · We attribute</span><h3>Daily, weekly, monthly</h3><p>Each strategy's P&amp;L is
split into its drivers and linked across periods so the totals add up exactly to your NAV return.</p></div>
<div class="card"><span class="tag">4 · We diagnose</span><h3>What could be better</h3><p>Evidence-backed findings per
strategy, with "what if" replays on the actual market data.</p></div>
</div>

<h2>Trade-to-strategy mapping</h2>
<p>Your strategies, your names. We start from a predefined list and configure it to how your desk thinks:</p>
<div class="tablewrap"><table class="data">
<thead><tr><th>Family</th><th>Strategies</th></tr></thead>
<tbody>%(strategies)s</tbody></table></div>
<ul>
<li><strong>Tags first.</strong> If your OMS carries a strategy tag or order note, we use it.</li>
<li><strong>Structure next.</strong> Legs traded together are recognised by shape. A cash buy plus a same-quantity
future sell is an arbitrage. Stock plus a short call is a covered call. A near-month close plus a next-month open is
a roll, and it stays with the strategy it came from.</li>
<li><strong>Context, then a model.</strong> Trades that change an existing position stay with the strategy that holds
it. Index futures that track the long book's beta are a hedge. A model trained on your own history scores whatever
is left.</li>
<li><strong>Humans close the loop.</strong> Low-confidence mappings go to a review queue with the top suggestions and the
evidence. Every decision is logged and versioned, so any past report can be reproduced.</li>
<li><strong>Positions can be split.</strong> 70%% of a holding can sit in the core long book and 30%% in an arbitrage, each
measured separately.</li>
</ul>

<h2>What gets attributed</h2>
<div class="tablewrap"><table class="data">
<thead><tr><th>Sleeve</th><th>Drivers reported</th></tr></thead>
<tbody>
<tr><td><strong>Equity</strong></td><td>Market beta and size, sector allocation, stock selection (Brinson-Fachler against your
benchmark), style factors (value, momentum, quality, low volatility, liquidity), and a trading effect that separates
what you held from what you did today</td></tr>
<tr><td><strong>Options</strong></td><td><strong>Delta</strong> (direction), <strong>gamma</strong> (convexity from the size of the move),
<strong>theta</strong> (time decay), <strong>vega</strong> (implied-volatility change), vanna and volga (second-order),
skew and smile reshaping, rho, and expiry and pin effects. Each option is re-priced daily on a volatility surface
built from exchange option chains</td></tr>
<tr><td><strong>Futures</strong></td><td>Delta, basis change, roll cost, and for arbitrage the locked-in carry separated from
mark-to-market basis noise, measured against TREPS</td></tr>
<tr><td><strong>Fixed income</strong></td><td>Carry, roll-down, curve <strong>shift</strong> (level), <strong>twist</strong>
(steepening or flattening), <strong>butterfly</strong> (curvature), convexity, credit-spread change and bond-specific
selection, using key-rate durations on the government curve</td></tr>
<tr><td><strong>Costs &amp; execution</strong></td><td>Brokerage, STT, stamp duty, exchange fees and GST by strategy;
implementation shortfall (delay, impact, missed fills) by broker, algorithm and time of day</td></tr>
<tr><td><strong>Fund level</strong></td><td>Cash drag, margin, flow timing, expense accrual and a residual that is always shown,
never hidden</td></tr>
</tbody></table></div>
<p>Daily results are linked into weekly, monthly, quarterly and since-inception views with Cari&ntilde;o log-linking, so
contributions sum exactly to the compounded fund return with no unexplained interaction term.</p>

<h3>Example: one day, in basis points of AUM</h3>
<p class="meta">Illustrative numbers, not a real fund.</p>
<div class="tablewrap"><table class="data">
<thead><tr><th>Strategy</th><th>Driver</th><th style="text-align:right;font-variant-numeric:tabular-nums">bp</th></tr></thead>
<tbody>%(example)s</tbody></table></div>
<p>Read it like a PM would. The hedge cost 8.6 bp on an up day, as designed. Covered calls kept 2.1 bp, but only
because vega rescued a gamma and delta give-back. The curve twist paid more than the parallel move cost.</p>

<h2>What each strategy could do better</h2>
<div class="grid">%(diagnostics)s</div>
<p>Every finding states its evidence and its size in basis points. Where possible it is backed by a replay of your own
trades with one rule changed. These are analytics for your investment team, checked against your scheme's
regulatory limits, not instructions.</p>

<h2>What you get</h2>
<ul>
<li><strong>Every morning:</strong> a one-page P&amp;L by strategy and driver, anomalies, reconciliation status and the
mapping review queue.</li>
<li><strong>Weekly and monthly:</strong> linked attribution, Greek and curve summaries, diagnostics and an
investment-committee pack (PDF plus data).</li>
<li><strong>Any time:</strong> an app that drills from fund to strategy to driver to position to trade, for any date range,
plus an API for your own BI and risk systems.</li>
</ul>

<h2>Security and deployment</h2>
<ul>
<li>Single-tenant: your data is never mixed with another client's. Hosted in an Indian cloud region, or in your own
cloud account or data centre.</li>
<li>Encrypted at rest and in transit, single sign-on, role-based access by scheme and strategy, and a full audit log
of mappings and overrides.</li>
<li>Built to support your obligations under SEBI's cybersecurity and cyber-resilience framework. We work through
the details with your CISO during onboarding.</li>
</ul>

<h2>Lease</h2>
<div class="tablewrap"><table class="data">
<thead><tr><th>Option</th><th>What it covers</th><th>Price</th></tr></thead>
<tbody>%(lease)s</tbody></table></div>

<h2 id="request">Book a pilot</h2>
<form id="aform" novalidate>
  <div class="field"><label>Your name</label><input name="name" required></div>
  <div class="field"><label>Work email</label><input name="email" type="email" required></div>
  <div class="field"><label>Fund house</label><input name="org"></div>
  <div class="field"><label>Schemes and strategies you'd want covered</label><input name="funds" placeholder="e.g. hybrid long-short: covered calls, arbitrage, debt sleeve"></div>
  <div class="field"><label>Anything else we should know</label><textarea name="message" rows="4"></textarea></div>
  <div style="position:absolute;left:-5000px" aria-hidden="true"><input name="company" tabindex="-1" autocomplete="off"></div>
  <button class="btn" type="submit">Book a pilot</button>
  <span id="astatus" style="margin-left:12px;font-size:14px"></span>
</form>
<script>
(function(){
  var f=document.getElementById('aform'), s=document.getElementById('astatus');
  f.addEventListener('submit', async function(e){
    e.preventDefault();
    var btn=f.querySelector('button[type=submit]');
    if(!f.name.value.trim()||!f.email.value.trim()){ s.style.color='#d9820b'; s.textContent='Please fill in your name and email.'; return; }
    var msg='Fund house: '+(f.org.value.trim()||'-')+'\\nSchemes/strategies: '+(f.funds.value.trim()||'-')+'\\n\\n'+(f.message.value.trim()||'(no message)');
    var d={name:f.name.value,email:f.email.value,subject:'Strategy attribution: pilot request',message:msg,company:f.company.value};
    btn.disabled=true; s.style.color='#5a6485'; s.textContent='Sending…';
    try{
      var r=await fetch('/api/contact',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});
      var j=await r.json().catch(function(){return {};});
      if(r.ok && j.ok){ s.style.color='#12a150'; s.textContent='Thanks, we will be in touch to set up the pilot.'; f.reset(); }
      else { s.style.color='#e5484d'; s.textContent=(j&&j.error)||'Could not send. Please email %(email)s.'; }
    }catch(err){ s.style.color='#e5484d'; s.textContent='Network error. Please email %(email)s.'; }
    btn.disabled=false;
  });
})();
</script>

<div class="callout warn">%(company)s licenses analytics software to fund houses for their internal use. It analyses each
client's own past trades and returns. It does not give investment advice, rate or recommend funds, or publish anything
about a client's portfolio.</div>
</article>
"""


def main():
    html = MAIN % {
        "company": T.COMPANY, "email": T.EMAIL,
        "strategies": "".join(f"<tr><td><strong>{a}</strong></td><td>{b}</td></tr>" for a, b in STRATEGIES),
        "example": example_table(),
        "diagnostics": "".join(f'<div class="card"><span class="tag">{a}</span><p>{b}</p></div>' for a, b in DIAGNOSTICS),
        "lease": "".join(f"<tr><td><strong>{a}</strong></td><td>{b}</td><td>{c}</td></tr>" for a, b, c in LEASE),
    }
    ld = ('{"@context":"https://schema.org","@type":"SoftwareApplication","name":"SIFintel Strategy Attribution",'
          '"applicationCategory":"BusinessApplication","operatingSystem":"Web",'
          f'"description":{T.q(DESC)},"url":"{URL}",'
          f'"publisher":{{"@type":"Organization","name":{T.q(T.COMPANY)},"email":"{T.EMAIL}","url":"{T.SITE}"}}}}')
    T.build("strategy-attribution.html", TITLE, DESC,
            "strategy attribution, performance attribution, P&L attribution, greek attribution, theta decay, gamma, "
            "vega, yield curve attribution, curve twist, fund house software, long-short fund, SIF, SIFintel",
            URL, "services", [("Home", "/"), ("Build with us", "/services"), ("Strategy attribution", None)],
            html, ld, ogtype="website")


if __name__ == "__main__":
    main()
