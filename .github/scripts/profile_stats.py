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
        (24, '#eadbf8', stars, 'Stars earned'),
        (284, '#d9f2e3', repositories, 'Public repos'),
        (544, '#ffe0d1', pull_requests, 'Merged PRs'),
    ]
    tiles = '\n'.join(f'''  <g transform="translate({x}, 75)">
    <rect width="248" height="105" rx="16" fill="{color}" />
    <text x="18" y="45" font-size="37" font-weight="750">{value:,}</text>
    <text x="19" y="79" font-size="21">{label}</text>
  </g>''' for x, color, value, label in metrics)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="816" height="204" viewBox="0 0 816 204" role="img" aria-labelledby="title description">
  <title id="title">GitHub Stats</title>
  <desc id="description">{stars:,} stars earned, {repositories:,} public repositories, {pull_requests:,} merged public pull requests.</desc>
  <rect x="1" y="1" width="814" height="202" rx="20" fill="#fff5e4" stroke="#e1c69d" stroke-width="2" />
  <g fill="#3c294e" font-family="system-ui, Segoe UI, sans-serif">
  <text x="25" y="48" font-size="29" font-weight="750">GitHub Stats</text>
  <path fill="#bc79cb" d="M767 19l5 11 11 5-11 5-5 11-5-11-11-5 11-5z" />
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
