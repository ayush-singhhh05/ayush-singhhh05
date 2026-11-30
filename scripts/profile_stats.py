"""Render profile cards from GitHub's reported contribution and language data."""
import collections, datetime as dt, html, json, os, pathlib, urllib.request
query = """query($login:String!){user(login:$login){
contributionsCollection {totalCommitContributions contributionCalendar {totalContributions weeks {contributionDays {date contributionCount}}}}
repositories(first:100,ownerAffiliations:[OWNER],privacy:PUBLIC,isFork:false){totalCount nodes{name languages(first:20,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
}}"""
req=urllib.request.Request("https://api.github.com/graphql",data=json.dumps({"query":query,"variables":{"login":os.environ["GH_USER"]}}).encode(),headers={"Authorization":"Bearer "+os.environ["GH_TOKEN"],"Content-Type":"application/json","User-Agent":"profile-stats"})
with urllib.request.urlopen(req,timeout=40) as r: data=json.load(r)
if data.get("errors"): raise RuntimeError(data["errors"])
u=data["data"]["user"]; c=u["contributionsCollection"]; cal=c["contributionCalendar"]; repos=u["repositories"]
days=sorted((d["date"],d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"])
longest=run=0
for _,n in days:
    run=run+1 if n else 0
    longest=max(longest,run)
today=dt.datetime.now(dt.timezone.utc).date().isoformat()
if days and days[-1]==(today,0): days.pop()
current=0
for _,n in reversed(days):
    if not n: break
    current+=1
langs=collections.Counter(); colors={}
for repo in repos["nodes"]:
    if repo["name"].lower()==os.environ["GH_USER"].lower(): continue
    for e in repo["languages"]["edges"]:
        name=e["node"]["name"]; langs[name]+=e["size"]; colors[name]=e["node"]["color"] or "#9095aa"
total=sum(langs.values()); top=langs.most_common(5)
a=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="345" viewBox="0 0 900 345"><rect x="1" y="1" width="898" height="343" rx="16" fill="#111426" stroke="#34334b"/>']
def label(x,y,v,size=14,color="#b9b6d0",weight="normal"):
    a.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" fill="{color}" font-weight="{weight}">{html.escape(str(v))}</text>')
def panel(x,y,w,h):
    a.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#191c30" stroke="#33334d"/>')
label(25,35,"GITHUB ACTIVITY / LAST YEAR",13,"#b59aff","bold")
for i,(name,value) in enumerate([("Contributions",cal["totalContributions"]),("Commit contributions",c["totalCommitContributions"]),("Public repositories",repos["totalCount"])]):
    x=25+i*287; panel(x,53,276,90); label(x+18,91,value,30,"#e8e3ff","bold"); label(x+18,122,name)
panel(25,157,410,147); label(43,183,"CONTRIBUTION STREAK",13,"#b59aff","bold"); label(43,232,current,34,"#6ce8d3","bold"); label(43,260,"Current days"); label(240,232,longest,34,"#6ce8d3","bold"); label(240,260,"Longest days")
panel(449,157,424,147); label(467,183,"GITHUB-REPORTED LANGUAGES",13,"#b59aff","bold")
x=467
for i,(n,v) in enumerate(top):
    width=387*v/total
    a.append(f'<rect x="{x:.2f}" y="197" width="{width:.2f}" height="8" fill="{colors[n]}"/>'); x+=width
    xx=467+(i%2)*200; yy=226+(i//2)*25
    a.append(f'<circle cx="{xx+5}" cy="{yy-4}" r="4" fill="{colors[n]}"/>'); label(xx+15,yy,f"{n} {v/total:.1%}",12)
if not top: label(467,238,"No reported language data yet",13)
label(25,327,"GitHub-reported data | "+today+" UTC | Language indexing may lag",11)
a.append("</svg>")
pathlib.Path("assets/stats.svg").write_text("".join(a),encoding="utf-8")

# Isometric contribution city, built from the real GitHub calendar.
import math
weeks=cal["weeks"]
city=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="320" viewBox="0 0 900 320"><defs><linearGradient id="citybg" x2="1" y2="1"><stop stop-color="#0c1222"/><stop offset="1" stop-color="#21172f"/></linearGradient></defs><rect x="1" y="1" width="898" height="318" rx="16" fill="url(#citybg)" stroke="#383550"/><text x="25" y="35" fill="#b59aff" font-family="Arial,sans-serif" font-size="14" font-weight="bold" letter-spacing="2">CONTRIBUTION CITY / LAST YEAR</text>']
peak=max((d["contributionCount"] for w in weeks for d in w["contributionDays"]),default=1) or 1
base_x,base_y=90,204
for wi,w in enumerate(weeks):
    for d in w["contributionDays"]:
        day=(dt.date.fromisoformat(d["date"]).weekday()+1)%7
        x=base_x+wi*13+day*5
        y=base_y-wi*1.4+day*10
        n=d["contributionCount"]
        height=3+int(63*math.sqrt(n/peak)) if n else 0
        top=y-height
        colors=("#28344c","#22283b","#192234") if not n else ("#82e5d2","#398f99","#28516d")
        city.append(f'<g><title>{d["date"]}: {n} contributions</title><path d="M{x} {top}l5 -3 9 3 -5 3Z" fill="{colors[0]}"/><path d="M{x} {top}l9 3v{height}l-9 -3Z" fill="{colors[1]}"/><path d="M{x+9} {top+3}l5 -3v{height}l-5 3Z" fill="{colors[2]}"/></g>')
city.append('<path d="M76 263L825 182" stroke="#7464ab" stroke-opacity=".4"/><circle cx="76" cy="263" r="4" fill="#ad91ff"><animateMotion path="M0 0L749 -81" dur="7s" repeatCount="indefinite"/></circle>')
city.append(f'<text x="25" y="291" font-family="Arial,sans-serif" font-size="13" fill="#b9b6d0">{cal["totalContributions"]} contributions · Each block = one day · Taller blocks = more activity</text><text x="875" y="291" text-anchor="end" font-family="Arial,sans-serif" font-size="12" fill="#6ce8d3">LIVE DATA / {today}</text></svg>')
pathlib.Path("assets/contribution-city.svg").write_text("".join(city),encoding="utf-8")
