"""Read the public GitHub calendar and render compact, self-contained SVGs."""
import argparse
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
import re
import urllib.request
import xml.etree.ElementTree as ET

USER = "vamshireddy-15"
ROOT = Path(__file__).resolve().parents[1]
NS = 'http://www.w3.org/2000/svg'
class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.tips = {}
        self.tip = None
        self.chunks = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'td' and 'data-date' in a and 'data-level' in a:
            self.cells[a['id']] = (date.fromisoformat(a['data-date']), int(a['data-level']))
        if tag == 'tool-tip' and 'for' in a:
            self.tip = a['for']
            self.chunks = []
    def handle_data(self, text):
        if self.tip is not None:
            self.chunks.append(text)
    def handle_endtag(self, tag):
        if tag == 'tool-tip' and self.tip is not None:
            self.tips[self.tip] = ''.join(self.chunks).strip()
            self.tip = None
    def results(self):
        records = {}
        for id_, (day, level) in self.cells.items():
            tip = self.tips.get(id_, '')
            match = re.match(r'(No|[\d,]+) contributions?\b', tip)
            if not match:
                raise ValueError(f'Missing contribution count for {day}')
            count = 0 if match[1] == 'No' else int(match[1].replace(',', ''))
            if (level == 0) != (count == 0) or not 0 <= level <= 4:
                raise ValueError(f'Inconsistent calendar on {day}')
            if day in records:
                raise ValueError(f'Duplicate date {day}')
            records[day] = count, level
        if not 365 <= len(records) <= 378:
            raise ValueError(f'Unexpected calendar length {len(records)}')
        start, end = min(records), max(records)
        if set(records) != {start + timedelta(days=i) for i in range((end-start).days+1)}:
            raise ValueError('Missing dates in calendar')
        return records

def fetch():
    request = urllib.request.Request(f'https://github.com/users/{USER}/contributions',
        headers={'User-Agent': 'Mozilla/5.0 (profile-calendar; public data)', 'Accept-Language': 'en-US'})
    with urllib.request.urlopen(request, timeout=40) as response:
        p = Calendar()
        p.feed(response.read().decode('utf8'))
    return p.results()

def svg(w,h,body, title):
    return f'<svg xmlns="{NS}" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" font-family="Arial,sans-serif"><title>{title}</title>{body}</svg>'

def stats(records):
    counts = [v[0] for _,v in sorted(records.items())]
    streak = run = 0
    for n in counts:
        run = run+1 if n else 0
        streak = max(streak,run)
    data = [(sum(counts),'Contributions'),(sum(n>0 for n in counts),'Active days'),(streak,'Longest streak')]
    body='<rect width="840" height="86" rx="10" fill="#11181b"/>'
    for i,(n,label) in enumerate(data):
        x=28+280*i
        body+=f'<text x="{x}" y="38" fill="#caff62" font-size="29" font-weight="700">{n:,}</text><text x="{x}" y="64" fill="#d3dfdf" font-size="16">{label}</text>'
        if i:body+=f'<path d="M{x-28} 17v52" stroke="#33454b"/>'
    return svg(840,86,body,'Contribution totals from the public GitHub calendar')

def snake(records):
    start,end=min(records),max(records)
    # Align columns with the Sunday-first GitHub calendar.
    base=start-timedelta(days=(start.weekday()+1)%7)
    cols=(end-base).days//7+1
    step=14; x0=48; y0=28; size=11
    points=[]
    for col in range(cols):
        rows=range(7) if col%2==0 else range(6,-1,-1)
        points.extend((x0+col*step+size/2,y0+row*step+size/2) for row in rows)
    route='M'+' L'.join(f'{x-points[0][0]:g},{y-points[0][1]:g}' for x,y in points)
    duration=32
    body='<style>@media(prefers-reduced-motion:reduce){.animated{display:none!important}.static{display:inline!important}}</style><rect width="840" height="165" rx="10" fill="#11181b"/>'
    palette=['#263439','#21665e','#3e9984','#81ce93','#caff62']
    erasable=[]
    for day,(n,level) in sorted(records.items()):
        ix=(day-base).days; col,row=divmod(ix,7)
        x=x0+col*step;y=y0+row*step
        body+=f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="2" fill="{palette[0]}"/>'
        if level:
            j=col*7+(row if col%2==0 else 6-row)
            pct=max(.0001,j/(len(points)-1))
            erasable.append((x,y,level,pct))
        if day.day==1:
            body+=f'<text x="{x}" y="18" fill="#b7c7c9" font-size="11">{day.strftime("%b")}</text>'
    for y,label in [(y0+21,'Mon'),(y0+49,'Wed'),(y0+77,'Fri')]:
        body+=f'<text x="10" y="{y}" fill="#b7c7c9" font-size="10">{label}</text>'
    for x,y,lev,pct in erasable:
        rect=f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="2" fill="{palette[lev]}"'
        body+=rect+' class="static" style="display:none"/>'
        # SMIL discrete animation: a real cell is eaten as the snake crosses it.
        body+=rect+f' class="animated"><animate attributeName="opacity" values="1;0;0" keyTimes="0;{min(pct,.9999):.5f};1" calcMode="discrete" dur="{duration}s" repeatCount="indefinite"/></rect>'
    body+=f'<g class="animated" transform="translate({points[0][0]} {points[0][1]})">'
    for i in reversed(range(7)):
        # Offsets keep the tail following the same path.
        r=5.3-i*.33
        color=['#d6ff7a','#b9f27a','#9de37e','#86cf85','#71b98b','#5c9c8d','#487f84'][i]
        segment=f'<circle r="{r:.2f}" fill="{color}"/>'
        if i==0: segment+='<circle cx="2.1" cy="-2.1" r=".9" fill="#17252a"/><circle cx="2.1" cy="2.1" r=".9" fill="#17252a"/>'
        delay=i*duration/(len(points)-1)
        visible='visible' if i==0 else 'hidden'
        body+=f'<g visibility="{visible}"><set attributeName="visibility" to="visible" begin="{delay:.4f}s" fill="freeze"/>{segment}<animateMotion path="{route}" dur="{duration}s" begin="{i*duration/(len(points)-1):.4f}s" repeatCount="indefinite" rotate="auto"/></g>'
    body+='</g>'
    body+=f'<text x="48" y="150" fill="#b7c7c9" font-size="12">{start:%d %b %Y} - {end:%d %b %Y} · Public GitHub activity</text>'
    body+='<text x="701" y="150" fill="#b7c7c9" font-size="11">Less</text>'
    for i,c in enumerate(palette):body+=f'<rect x="{730+i*13}" y="140" width="10" height="10" rx="2" fill="{c}"/>'
    body+='<text x="797" y="150" fill="#b7c7c9" font-size="11">More</text>'
    return svg(840,165,body,'Animated contribution snake; each colored square represents public GitHub contributions for a day')

def write(records):
    outputs={'stats.svg':stats(records),'snake.svg':snake(records)}
    for value in outputs.values():ET.fromstring(value)
    for name,value in outputs.items():
        (ROOT/'assets'/name).write_text(value+'\n',encoding='utf8')
    print(f'{len(records)} days, {sum(v[0] for v in records.values())} contributions')

if __name__=='__main__':
    write(fetch())
