"""Render a self-contained profile card from GitHub's contribution calendar."""
import json
import subprocess
from datetime import date
from pathlib import Path

query = '''query { user(login: "lizhilizhizhi") { contributionsCollection {
  contributionCalendar { weeks { contributionDays { date contributionCount } } }
} } }'''
result = json.loads(subprocess.check_output(['gh', 'api', 'graphql', '-f', 'query=' + query]))
weeks = result['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
days = [(date.fromisoformat(d['date']), d['contributionCount'])
        for w in weeks for d in w['contributionDays']][-365:]
if len(days) != 365 or any((b[0]-a[0]).days != 1 for a, b in zip(days, days[1:])):
    raise ValueError('Incomplete contribution calendar')
counts = [n for _, n in days]
streak = longest = 0
for n in counts:
    streak = streak + 1 if n else 0
    longest = max(streak, longest)
stats = [('贡献次数', sum(counts)), ('活跃天数', sum(n > 0 for n in counts)),
         ('最长连续天数', longest), ('单日最高贡献', max(counts))]
period = f'{days[0][0]} — {days[-1][0]}'
summary = '，'.join(f'{label} {value}' for label, value in stats)
svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="320" viewBox="0 0 960 320" role="img">
<title>{period} · {summary}</title>
<style>text{{font-family:system-ui,sans-serif;fill:#d7deef}}.num{{font:bold 40px monospace;fill:#fff4df}}@media(prefers-reduced-motion:reduce){{.snake{{display:none}}.food{{opacity:1!important}}}}</style>
<rect width="960" height="320" rx="18" fill="#10152e"/>
<path fill="#f36370" d="M37 24h7v4h4v8h-4v4h-8v-4h-4v-8h5z"/><path fill="#8bf5c5" d="M41 23v-5h9v3h-4v2z"/>
<text x="60" y="39" font-size="20" font-weight="bold">GitHub · 近 365 天</text>
<text x="928" y="39" text-anchor="end" font-size="17">{period}</text>''']
for i, (label, value) in enumerate(stats):
    x = 132 + i * 232
    svg.append(f'<g text-anchor="middle"><text class="num" x="{x}" y="95">{value}</text><text x="{x}" y="125" font-size="19">{label}</text></g>')
    if i:
        svg.append(f'<path d="M{x-116} 66v58" stroke="#373664"/>')

# Follow every row, then return outside the grid. Each edge takes one tick.
route = [(x,y) for y in range(7) for x in (range(53) if y%2 == 0 else reversed(range(53)))]
route += [(53,6),(53,7)] + [(x,7) for x in range(52,-2,-1)] + [(-1,y) for y in range(6,-1,-1)]
arrival = {p:i for i,p in enumerate(route)}
path = 'M' + ' '.join(f'{38+x*17},{164+y*17}' for x,y in route) + 'Z'
tick = 0.085
duration = len(route)*tick
offset = days[0][0].isoweekday()%7
for i, (day, n) in enumerate(days):
    x,y = divmod(i+offset,7)
    rect = f'x="{32+x*17}" y="{158+y*17}" width="12" height="12" rx="3"'
    svg.append(f'<rect {rect} fill="#2a3352"/>')
    if n:
        at = arrival[x,y]/len(route)
        animation = (f'values="1;0;1" keyTimes="0;{at:.6f};0.95"' if at else 'values="0;1" keyTimes="0;0.95"')
        svg.append(f'<rect class="food" {rect} fill="#f36370"><title>{day}: {n}</title><animate attributeName="opacity" {animation} calcMode="discrete" dur="{duration}s" repeatCount="indefinite"/></rect>')
svg.append(f'<defs><path id="track" d="{path}"/></defs><g class="snake">')
for i in reversed(range(7)):
    color = ['#b2ffda','#8bf5c5','#74e3ad','#5ac89d','#45ac90','#349784','#218879'][i]
    eyes = '<path fill="#10152e" d="M2 -5h3v3H2zM2 2h3v3H2z"/>' if not i else ''
    svg.append(f'<g><rect x="-8" y="-8" width="16" height="16" rx="5" fill="{color}"/>{eyes}<animateMotion begin="{i*tick-duration:.3f}s" dur="{duration}s" rotate="auto" repeatCount="indefinite"><mpath href="#track"/></animateMotion></g>')
svg.append('</g></svg>')
Path('activity.svg').write_text('\n'.join(svg)+'\n', encoding='utf-8')
print(period, summary)
