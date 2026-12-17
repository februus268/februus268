import json
import os
import sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def github(path, **params):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'profile-stats'}
    token = os.environ.get('GH_TOKEN')
    if token:
        headers['Authorization'] = f'Bearer {token}'
    request = Request(f'https://api.github.com/{path}?{urlencode(params)}', headers=headers)
    with urlopen(request, timeout=20) as response:
        return json.load(response), response.headers.get('Link', '')


def public_repositories(login):
    repositories = []
    page = 1
    while True:
        entries, links = github(f'users/{login}/repos', type='owner', per_page=100, page=page)
        repositories.extend(repository for repository in entries if not repository['private'])
        if 'rel="next"' not in links:
            return repositories
        page += 1


def stats_card(stars, repositories, pull_requests):
    metrics = [
        (32, stars, 'Stars earned'),
        (324, repositories, 'Public repos'),
        (616, pull_requests, 'Merged PRs'),
    ]
    tiles = '\n'.join(f'''    <g transform="translate({x},0)">
      <g class="metric" style="--delay:{index * 160}ms">
        <text class="value" x="8" y="81" font-size="57" font-weight="720">{value:,}</text>
        <text class="label" x="9" y="123" font-size="27">{label}</text>
      </g>
      <path class="rail" d="M9 151h48" stroke-width="2" />
      <path class="signal" d="M9 151h48" pathLength="1" style="--delay:{index * 280}ms" />
    </g>''' for index, (x, value, label) in enumerate(metrics))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="920" height="181" viewBox="0 0 920 181" role="img" aria-labelledby="title description">
  <title id="title">GitHub Stats</title>
  <desc id="description">{stars:,} stars earned, {repositories:,} public repositories, {pull_requests:,} merged public pull requests.</desc>
  <style>
    svg {{ --paper:#f7f8fa; --border:#dfe3e9; --ink:#172033; --muted:#49556a; --accent:#514ac7 }}
    .paper {{ fill:var(--paper); stroke:var(--border) }}
    .value {{ fill:var(--ink) }}
    .label {{ fill:var(--muted) }}
    .rail {{ stroke:var(--border) }}
    .metric {{ animation:appear 720ms var(--delay) ease-out both }}
    .signal {{ stroke:var(--accent); stroke-width:3; stroke-dasharray:.38 .62; animation:scan 5s var(--delay) ease-in-out infinite }}
    @keyframes appear {{ from {{ opacity:.82; transform:translateY(7px) }} to {{ opacity:1; transform:translateY(0) }} }}
    @keyframes scan {{ 0%, 25% {{ stroke-dashoffset:0 }} 65%, 100% {{ stroke-dashoffset:-1 }} }}
    @media (prefers-color-scheme:dark) {{
      svg {{ --paper:#151921; --border:#303745; --ink:#f0f3f9; --muted:#bdc6d8; --accent:#aaa8ff }}
    }}
    @media (prefers-reduced-motion:reduce) {{ .metric, .signal {{ animation:none }} }}
  </style>
  <rect class="paper" x="1" y="1" width="918" height="179" rx="14" stroke-width="2" />
  <path class="rail" d="M308 29v123 M600 29v123" fill="none" stroke-width="2" />
  <g font-family="system-ui, 'Segoe UI', sans-serif">
{tiles}
  </g>
</svg>
'''


def main(login, output):
    repositories = public_repositories(login)
    stars = sum(repository['stargazers_count'] for repository in repositories)
    pull_requests, _ = github('search/issues', q=f'author:{login} is:pr is:merged is:public', per_page=1)
    if pull_requests['incomplete_results']:
        raise RuntimeError('GitHub returned incomplete pull request results')
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(stats_card(stars, len(repositories), pull_requests['total_count']),
                      encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
