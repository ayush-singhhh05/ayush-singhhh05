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
