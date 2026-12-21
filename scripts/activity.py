"""Generate the activity plate. No third-party packages or public stats embeds."""
import datetime as dt
import json
import os
from pathlib import Path
import urllib.request
import xml.etree.ElementTree as ET

def fetch():
    end = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)
    start = end - dt.timedelta(days=181)
    query = """query($login:String!, $start:DateTime!, $end:DateTime!){
      user(login:$login){contributionsCollection(from:$start,to:$end){
        contributionCalendar{weeks{contributionDays{date contributionCount}}}
      }}
    }"""
    variables = dict(login=os.environ["GITHUB_REPOSITORY_OWNER"],
                     start=f"{start}T00:00:00Z", end=f"{end}T23:59:59Z")
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps(dict(query=query,variables=variables)).encode(),
        {"Authorization":"Bearer "+os.environ["GH_TOKEN"],"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise ValueError("GitHub query failed. Keeping previous graphic.")
    calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    counts = {d["date"]: d["contributionCount"] for w in calendar["weeks"] for d in w["contributionDays"]}
    return [counts[str(start+dt.timedelta(days=i))] for i in range(182)], end.isoformat()

def render(days,end,commits=False):
    if len(days)!=182 or not all(type(d)==int and d>=0 for d in days):
        raise ValueError("Invalid contribution calendar")
    stats=[sum(days),sum(d>0 for d in days),max(sum(days[i:i+7]) for i in range(0,182,7))]
    label="TO "+end
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="840" height="402" viewBox="0 0 840 402" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Arial,sans-serif" fill="#f8faf9">',
       '<style>@keyframes sweep{to{stroke-dashoffset:-5460}}.trail{animation:sweep 28s linear infinite}@media(prefers-reduced-motion:reduce){.trail{animation:none}}</style>',
       '<rect width="840" height="402" rx="15" fill="#101315"/>']
    panel=[s[0].replace("402","156"),s[2].replace("402","156"),'<path d="M275 25V130M548 25V130" stroke="#334041"/>']
    for i,name in enumerate(["Commits" if commits else "Contributions","Active days","Best week"]):
        x=33+i*269
        n=f"{stats[i]:,}"
        panel.append(f'<text x="{x}" y="75" fill="#caff62" font-size="48" font-weight="bold">{n}</text><text x="{x}" y="119" font-size="25" fill="#b7c4c6">{name}</text>')
    panel.append("</svg>")
    s=[part.replace("402","303") for part in s]
    path=[]
    for i,n in enumerate(days):
        x=34+30*(i//7)
        y=36+29*(i%7)
        fill=["#242e30","#38847c","#83d596","#caff62"][min(n,3)]
        s.append(f'<rect x="{x}" y="{y}" width="22" height="22" rx="5" fill="{fill}"/>')
    for row in range(7):
        path.extend([(45,47+29*row),(795,47+29*row)][::1 if row%2==0 else -1])
    points=" ".join(f"{x},{y}" for x,y in path)
    s.append(f'<polyline points="{points}" pathLength="5460" class="trail" stroke="#9cfaff" stroke-dasharray="82 5378" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
    s.append(f'<g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Arial,sans-serif" font-size="23"><text x="34" y="278" fill="#caff62">{"26 WEEKS · PUBLIC REPO COMMITS" if commits else "26 WEEKS · CONTRIBUTIONS"}</text><text x="806" y="278" text-anchor="end" fill="#82e5ef">{label}</text></g></svg>')
    data="".join(s)
    ET.fromstring(data)
    ET.fromstring("".join(panel))
    return {"activity.svg":data,"stats.svg":"".join(panel)}

if __name__=="__main__":
    target=Path(__file__).resolve().parents[1]/"assets/data"
    for name,svg in render(*fetch()).items():
        (target/name).write_text(svg,encoding="utf8")
