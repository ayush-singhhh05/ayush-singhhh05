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

# Arcade calendar: the player traverses real contribution cells in date order.
cells=[]
for wi,w in enumerate(weeks):
    for d in w["contributionDays"]:
        dow=(dt.date.fromisoformat(d["date"]).weekday()+1)%7
        cells.append((45+wi*15,86+dow*15,d["contributionCount"],d["date"]))
active=[(x,y,n,date) for x,y,n,date in cells if n]
route=[(x,y) for x,y,_,_ in active]
p=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="256" viewBox="0 0 900 256"><rect x="1" y="1" width="898" height="254" rx="16" fill="#101426" stroke="#393653"/><g font-family="Arial,sans-serif"><text x="25" y="32" font-size="14" fill="#f4cb6c" font-weight="bold" letter-spacing="2">PAC-MAN / CONTRIBUTION CHASE</text><text x="875" y="32" font-size="12" text-anchor="end" fill="#b9b6d0">REAL GITHUB CALENDAR</text></g><rect x="24" y="49" width="852" height="160" rx="13" fill="#101b32" stroke="#6555bd" stroke-width="2"/><rect x="30" y="55" width="840" height="148" rx="9" fill="none" stroke="#343c79"/>']
for x,y,n,date in cells:
    p.append(f'<rect x="{x-5}" y="{y-5}" width="10" height="10" rx="2" fill="#202b43"><title>{date}: {n} contributions</title></rect>')
if route:
    path="M"+" L".join(f"{x} {y}" for x,y in route)
    lengths=[0]
    for (x1,y1),(x2,y2) in zip(route,route[1:]):
        lengths.append(lengths[-1]+math.hypot(x2-x1,y2-y1))
    distance=lengths[-1] or 1
    duration=max(9,min(30,distance/45))
    for (x,y,n,date),length in zip(active,lengths):
        eaten=min(.95,.08+.85*length/distance)
        p.append(f'<circle cx="{x}" cy="{y}" r="{min(5,2.4+math.sqrt(n)*.6):.2f}" fill="#f5d987"><animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;{max(.001,eaten-.004):.5f};{eaten:.5f};.98;1" dur="{duration:.2f}s" repeatCount="indefinite"/></circle>')
    if len(route)>1:
        p.append(f'<path d="{path}" stroke="#6c58bf" opacity=".22" stroke-width="1.2" stroke-dasharray="2 5" fill="none"/>')
    x,y=route[0]
    p.append('<g><path fill="#ffcf43" d="M0 0L7 -5A8.5 8.5 0 1 0 7 5Z"><animate attributeName="d" values="M0 0L7 -5A8.5 8.5 0 1 0 7 5Z;M0 0L8 -1A8.5 8.5 0 1 0 8 1Z;M0 0L7 -5A8.5 8.5 0 1 0 7 5Z" dur=".28s" repeatCount="indefinite"/></path>')
    if len(route)>1:
        p.append(f'<animateMotion path="{path}" rotate="auto" keyPoints="0;0;1;1" keyTimes="0;.08;.93;1" calcMode="linear" dur="{duration:.2f}s" repeatCount="indefinite"/>')
    else:
        p.append(f'<animateMotion path="M{x} {y}l1 0" dur="{duration:.2f}s" repeatCount="indefinite"/>')
    p.append('</g>')
else:
    p.append('<text x="450" y="127" fill="#c6b8ec" text-anchor="middle" font-family="Arial,sans-serif" font-size="15">The next contribution starts the chase.</text>')
p.append(f'<text x="25" y="238" font-family="Arial,sans-serif" font-size="13" fill="#c7c1da">{len(active)} active days · {cal["totalContributions"]} contributions · Each pellet is an active day</text><text x="875" y="238" text-anchor="end" font-family="Arial,sans-serif" font-size="12" fill="#f4cb6c">{today}</text></svg>')
pathlib.Path("assets/pacman.svg").write_text("".join(p),encoding="utf-8")

# A weekly activity signal, with an animated scan over the actual values.
recent=weeks[-16:]
counts=[sum(d["contributionCount"] for d in w["contributionDays"]) for w in recent]
maximum=max(counts,default=1) or 1
b=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="240" viewBox="0 0 900 240"><rect x="1" y="1" width="898" height="238" rx="16" fill="#111426" stroke="#383550"/><g font-family="Arial,sans-serif"><text x="25" y="32" font-size="14" font-weight="bold" letter-spacing="2" fill="#b59aff">DEVELOPER SIGNAL / 16 WEEKS</text><text x="875" y="32" text-anchor="end" font-size="12" fill="#6ce8d3">GITHUB ACTIVITY</text></g>']
for i in range(4):
    y=67+i*39
    b.append(f'<path d="M30 {y}H870" stroke="#30344c" stroke-dasharray="3 5"/>')
for i,n in enumerate(counts):
    x=35+i*52
    height=125*n/maximum
    b.append(f'<rect x="{x}" y="{184-height:.2f}" width="33" height="{max(2,height):.2f}" rx="3" fill="{ "#70d9cf" if n else "#36394f"}"><title>Week starting {recent[i]["contributionDays"][0]["date"]}: {n} contributions</title></rect>')
    if n:
        b.append(f'<text x="{x+16.5}" y="{175-height:.2f}" text-anchor="middle" font-family="Arial,sans-serif" font-size="12" fill="#e5dfff">{n}</text>')
b.append('<rect x="30" y="48" width="2" height="139" fill="#bba3ff" opacity=".85"><animate attributeName="x" values="30;870;30" dur="9s" repeatCount="indefinite"/></rect>')
b.append(f'<text x="25" y="217" font-family="Arial,sans-serif" font-size="13" fill="#b9b6d0">{sum(counts)} contributions in the displayed weeks · Weekly totals, oldest to newest</text><text x="875" y="217" text-anchor="end" font-family="Arial,sans-serif" font-size="12" fill="#b59aff">{today}</text></svg>')
pathlib.Path("assets/activity-signal.svg").write_text("".join(b),encoding="utf-8")
