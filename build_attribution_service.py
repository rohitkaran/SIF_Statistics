#!/usr/bin/env python3
"""Builds /attribution-reports — the return-attribution PRODUCT page (sold to fund houses/platforms).

The free /attribution page is the public demo (one method, every SIF). This page sells the fuller
service built on the same engine (build_attribution.py) and takes sample requests through the
existing /api/contact endpoint.

Pricing is deliberately "on request" until the company sets numbers — edit PLANS below.

    python build_attribution_service.py
"""
import sitetpl as T

URL = T.SITE + "/attribution-reports"
TITLE = "Return attribution reports for funds | SIFintel"
DESC = ("Monthly return attribution for fund houses and wealth platforms: how much of a fund's return "
        "came from market exposure and how much from the manager, with capture, size tilt and "
        "holdings-based long/short breakdowns. From " + T.COMPANY + ".")

# (name, who it is for, what is included, price)
PLANS = [
    ("Fund report", "One scheme",
     "Monthly PDF + data file: market vs manager split, rolling beta, capture, drawdown attribution, size tilt, holdings breakdown",
     "On request"),
    ("Fund-house pack", "All your schemes",
     "Everything in the fund report for each scheme, plus a category-context summary for the investment committee",
     "On request"),
    ("API / white-label", "Platforms and distributors",
     "Attribution endpoints and embeddable charts for your own portal, refreshed every trading day",
     "On request"),
]

MAIN = """
<article class="doc">
<h1>Return attribution for your funds</h1>
<p class="lede">What actually drove a fund's return this month: the market it was exposed to, or the
decisions its manager made. We answer that for every scheme you run or distribute, every month, from data
that is already published.</p>
<p class="meta">SIFintel · A service of %(company)s</p>

<div class="callout"><b>See the method working first.</b> Our free <a href="/attribution">SIF return attribution</a>
page runs the core of this analysis on every Specialized Investment Fund with enough history. The reports below
go further, for your schemes, in the format your team needs.</div>

<h2>Who it's for</h2>
<div class="grid">
<div class="card"><span class="tag">Fund houses</span><h3>Your own schemes</h3><p>Investment-committee and board packs,
factsheet commentary, and an independent read of how much of a quarter's return the strategy itself delivered.</p></div>
<div class="card"><span class="tag">Wealth platforms</span><h3>Client reporting</h3><p>Attribution for the funds your
clients hold, shown inside your own portal through the API, with no editorial view from us.</p></div>
<div class="card"><span class="tag">PMS &amp; AIF managers</span><h3>Bring your own NAVs</h3><p>Send us a daily NAV series
and a benchmark, and get the same analysis for a strategy that is not in public data.</p></div>
</div>

<h2>What's in a report</h2>
<div class="tablewrap">
<table class="data">
<thead><tr><th>Section</th><th>What it tells you</th><th>Built from</th></tr></thead>
<tbody>
<tr><td>Market vs manager</td><td>The period return split into beta &times; benchmark and the remainder not explained
by market exposure, annualised, with R&sup2; so a weak fit is visible</td><td>Daily NAVs, NIFTY 50</td></tr>
<tr><td>Rolling exposure</td><td>How the fund's realised beta moved through the period: the shape of its net
exposure, not just the average</td><td>Daily NAVs</td></tr>
<tr><td>Up / down capture</td><td>How much of the market's rises and falls the fund took, and on how many days</td><td>Daily NAVs, index</td></tr>
<tr><td>Drawdown attribution</td><td>For each drawdown: how deep, how long, and how much the market explains</td><td>Daily NAVs, index</td></tr>
<tr><td>Size tilt</td><td>Large-cap vs mid-cap sensitivity from a two-index fit, for funds whose mandate is not the NIFTY 50</td><td>NIFTY 50, NIFTY Midcap 50</td></tr>
<tr><td>Holdings breakdown</td><td>Long book vs short and hedge positions, and sector weights, at each disclosure date</td><td>Monthly portfolio disclosures</td></tr>
<tr><td>Category context</td><td>Where the fund's figures sit against the category's distribution; peers are not named</td><td>All SIFs in the category</td></tr>
</tbody>
</table>
</div>

<h2>Plans</h2>
<div class="tablewrap">
<table class="data">
<thead><tr><th>Plan</th><th>For</th><th>Includes</th><th>Price</th></tr></thead>
<tbody>
%(plans)s
</tbody>
</table>
</div>

<h2>How it works</h2>
<ol>
<li><strong>Ask for a sample.</strong> Name one of your schemes below and we send a sample report built on its published data.</li>
<li><strong>Agree the scope.</strong> Which schemes, which benchmark, how often, and in what format: PDF, data file or API.</li>
<li><strong>Get it every month.</strong> Reports are produced automatically once month-end NAVs are published, and checked before they are sent.</li>
</ol>

<h2>Method, and its limits</h2>
<ul>
<li><strong>Returns-based, by design.</strong> The core split regresses daily fund returns on daily index returns. The
remainder is everything the market does not explain: stock selection, the short book, timing, cash, costs and
luck. We call it "not explained by market exposure", not "skill".</li>
<li><strong>Not a Brinson table.</strong> Brinson allocation/selection needs benchmark sector weights at every date and
continuous holdings. Neither exists for this category, so we don't fake the precision.</li>
<li><strong>Enough history first.</strong> Below 60 overlapping trading days a beta is mostly noise. Those schemes get
the descriptive sections, not the split.</li>
<li><strong>Disclosure frequency.</strong> Holdings-based sections are only as current as the fund's latest portfolio
disclosure, and every one is dated.</li>
</ul>

<h2 id="request">Request a sample</h2>
<form id="aform" novalidate>
  <div class="field"><label>Your name</label><input name="name" required></div>
  <div class="field"><label>Work email</label><input name="email" type="email" required></div>
  <div class="field"><label>Organisation</label><input name="org"></div>
  <div class="field"><label>Which fund(s)?</label><input name="funds" placeholder="Scheme name, or &quot;all our SIFs&quot;"></div>
  <div class="field"><label>Anything else we should know</label><textarea name="message" rows="4"></textarea></div>
  <div style="position:absolute;left:-5000px" aria-hidden="true"><input name="company" tabindex="-1" autocomplete="off"></div>
  <button class="btn" type="submit">Request a sample</button>
  <span id="astatus" style="margin-left:12px;font-size:14px"></span>
</form>
<script>
(function(){
  var f=document.getElementById('aform'), s=document.getElementById('astatus');
  f.addEventListener('submit', async function(e){
    e.preventDefault();
    var btn=f.querySelector('button[type=submit]');
    if(!f.name.value.trim()||!f.email.value.trim()){ s.style.color='#d9820b'; s.textContent='Please fill in your name and email.'; return; }
    var msg='Organisation: '+(f.org.value.trim()||'-')+'\\nFund(s): '+(f.funds.value.trim()||'-')+'\\n\\n'+(f.message.value.trim()||'(no message)');
    var d={name:f.name.value,email:f.email.value,subject:'Attribution reports: sample request',message:msg,company:f.company.value};
    btn.disabled=true; s.style.color='#5a6485'; s.textContent='Sending…';
    try{
      var r=await fetch('/api/contact',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});
      var j=await r.json().catch(function(){return {};});
      if(r.ok && j.ok){ s.style.color='#12a150'; s.textContent='Thanks, we will be in touch about your sample.'; f.reset(); }
      else { s.style.color='#e5484d'; s.textContent=(j&&j.error)||'Could not send. Please email %(email)s.'; }
    }catch(err){ s.style.color='#e5484d'; s.textContent='Network error. Please email %(email)s.'; }
    btn.disabled=false;
  });
})();
</script>

<div class="callout warn">%(company)s is a software and analytics company. Reports describe past returns from
published data; they are not investment advice, research recommendations or ratings, and we do not rank or promote
any fund. Fund houses using report content in their own marketing remain responsible for the SEBI Advertisement Code.</div>
</article>
"""


def main():
    plans = "\n".join(f"<tr><td><strong>{n}</strong></td><td>{w}</td><td>{inc}</td><td>{p}</td></tr>"
                      for n, w, inc, p in PLANS)
    html = MAIN % {"company": T.COMPANY, "email": T.EMAIL, "plans": plans}
    ld = ('{"@context":"https://schema.org","@type":"Service","name":"Return attribution reports",'
          f'"description":{T.q(DESC)},"url":"{URL}",'
          f'"provider":{{"@type":"Organization","name":{T.q(T.COMPANY)},"email":"{T.EMAIL}","url":"{T.SITE}"}},'
          '"areaServed":"IN","serviceType":"Fund performance attribution"}')
    T.build("attribution-reports.html", TITLE, DESC,
            "return attribution, performance attribution, fund attribution, SIF, long-short fund, beta, "
            "up down capture, fund house reporting, SIFintel",
            URL, "services", [("Home", "/"), ("Build with us", "/services"), ("Attribution reports", None)],
            html, ld, ogtype="website")


if __name__ == "__main__":
    main()
