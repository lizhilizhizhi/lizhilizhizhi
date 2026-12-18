"""Render a self-contained profile card from GitHub's contribution calendar."""
import json
import subprocess
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

# Use only the profile repo's scoped workflow token, not a local user's private calendar.
if os.getenv('GITHUB_ACTIONS') != 'true' or not os.getenv('GH_TOKEN'):
    raise SystemExit('Run via Refresh profile activity with the repository GITHUB_TOKEN.')

today = datetime.now(timezone.utc).date()
start = today - timedelta(days=364)
query = '''query($start:DateTime!, $end:DateTime!) { user(login: "lizhilizhizhi") {
  contributionsCollection(from:$start, to:$end) {
    totalCommitContributions totalPullRequestContributions
    contributionCalendar { weeks { contributionDays { date contributionCount } } }
  }
} }'''
result = json.loads(subprocess.check_output(['gh', 'api', 'graphql', '-f', 'query=' + query,
    '-f', f'start={start}T00:00:00Z', '-f', f'end={today}T23:59:59Z']))
collection = result['data']['user']['contributionsCollection']
weeks = collection['contributionCalendar']['weeks']
days = [(date.fromisoformat(d['date']), d['contributionCount'])
        for w in weeks for d in w['contributionDays'] if str(start) <= d['date'] <= str(today)]
pages = json.loads(subprocess.check_output(['gh', 'api', '--paginate', '--slurp',
    'users/lizhilizhizhi/repos?type=owner&per_page=100']))
stars = sum(repo['stargazers_count'] for page in pages for repo in page if not repo['private'])
if len(days) != 365 or any((b[0]-a[0]).days != 1 for a, b in zip(days, days[1:])):
    raise ValueError('Incomplete contribution calendar')
counts = [n for _, n in days]
streak = longest = 0
for n in counts:
    streak = streak + 1 if n else 0
    longest = max(streak, longest)
stats = [('累计 Stars', stars), ('Commits', collection['totalCommitContributions']),
         ('PR', collection['totalPullRequestContributions']), ('贡献次数', sum(counts)),
         ('当前连续天数', streak), ('最长连续天数', longest),
         ('活跃天数', sum(n > 0 for n in counts)), ('单日最高贡献', max(counts))]
period = f'{days[0][0]} — {days[-1][0]}'
summary = '，'.join(f'{label} {value}' for label, value in stats)
svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="420" viewBox="0 0 960 420" role="img">
<title>{period} · {summary}</title>
<style>text{{font-family:system-ui,sans-serif;fill:#d7deef}}.num{{font:bold 40px monospace;fill:#fff4df}}@media(prefers-reduced-motion:reduce){{.snake{{display:none}}.food{{opacity:1!important}}}}</style>
<rect width="960" height="420" rx="18" fill="#10152e"/>
<path fill="#f36370" d="M37 24h7v4h4v8h-4v4h-8v-4h-4v-8h5z"/><path fill="#8bf5c5" d="M41 23v-5h9v3h-4v2z"/>
<text x="60" y="39" font-size="20" font-weight="bold">GitHub · 近 365 天</text>
<text x="928" y="39" text-anchor="end" font-size="17">{period}</text>''']
for i, (label, value) in enumerate(stats):
    row, col = divmod(i, 4)
    x = 132 + col * 232
    svg.append(f'<g transform="translate({x} {row*100})" text-anchor="middle"><text class="num" y="95">{value}</text><text y="125" font-size="21">{label}</text></g>')
    if col and not row:
        svg.append(f'<path d="M{x-116} 66v58m0 42v58" stroke="#373664"/>')
svg.append('<path d="M32 145h896" stroke="#373664"/><g transform="translate(0 100)">')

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
svg.append('</g></g></svg>')
Path('activity.svg').write_text('\n'.join(svg)+'\n', encoding='utf-8')
print(period, summary)
