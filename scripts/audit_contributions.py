#!/usr/bin/env python3
"""Four-channel upstream contribution observability audit for the profile README.

Covers the blind spots of GitHub's native contribution graph and `author:@me` queries:
  Channel 1: Direct merged PRs authored by configured handles.
  Channel 2: Merged PRs authored by *others* that credit, mention, or reference your forks.
  Channel 3: `referenced` and `cross-referenced` timeline events on your open & closed-unmerged
             upstream PRs (catches silent maintainer splits and downstream fork ports even with
             no @mention, e.g. statsmodels #11867/#12288 or rattle-foundation #342).
  Channel 4: Direct per-repo `/commits?author=<handle>` queries on listed & watched repos
             (works on forks like MorpheApp/MicroG-RE where GitHub Commit Search is blind).

Requires only Python 3.10+ stdlib and the `gh` CLI (preinstalled on GitHub Actions runners).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


PR_URL_RE = re.compile(r"https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/pull/(\d+)")
TABLE_ROW_RE = re.compile(
    r"^\|\s*\[([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)\]\(https://github\.com/[^)]+\)\s*\|\s*([0-9,]+)\s*\|(.*)\|$"
)
HEADER_TOTAL_RE = re.compile(
    r"\*\*([0-9,]+) combined GitHub stars\*\* across \*\*(\d+) projects\*\*"
)
REF_COMMIT_RE = re.compile(r"https://api\.github\.com/repos/([^/]+/[^/]+)/commits/([0-9a-f]+)")


@dataclass
class DiscoveredPR:
    repo: str
    number: int
    title: str
    author: str
    merged_at: str
    url: str
    channels: set[str] = field(default_factory=set)
    source_note: str = ""

    @property
    def key(self) -> str:
        return f"{self.repo}#{self.number}"


class GitHubClient:
    """Thin wrapper around `gh api` with polite search pacing and in-memory caching."""

    def __init__(self, search_delay: float = 2.5) -> None:
        self.search_delay = search_delay
        self._last_search = 0.0
        self.incomplete: list[str] = []
        self._repo_cache: dict[str, dict[str, Any] | None] = {}
        self._commit_pulls_cache: dict[str, list[dict[str, Any]]] = {}

    def api_json(self, endpoint: str, params: list[str] | None = None, paginate: bool = False) -> Any:
        cmd = ["gh", "api", endpoint]
        if paginate:
            cmd.append("--paginate")
        if params:
            cmd.extend(params)
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"gh api failed ({endpoint}): {proc.stderr.strip()[:240]}")
        raw = proc.stdout.strip()
        if not raw:
            return [] if paginate else {}
        if paginate:
            # `gh api --paginate` concatenates JSON arrays or objects per page.
            # Parse sequentially using JSONDecoder.raw_decode.
            decoder = json.JSONDecoder()
            idx = 0
            pages: list[Any] = []
            length = len(raw)
            while idx < length:
                while idx < length and raw[idx].isspace():
                    idx += 1
                if idx >= length:
                    break
                obj, next_idx = decoder.raw_decode(raw, idx)
                pages.append(obj)
                idx = next_idx
            if all(isinstance(p, list) for p in pages):
                merged: list[Any] = []
                for p in pages:
                    merged.extend(p)
                return merged
            if all(isinstance(p, dict) and "items" in p for p in pages):
                items: list[Any] = []
                for p in pages:
                    items.extend(p.get("items", []))
                return {"items": items, "total_count": pages[0].get("total_count", len(items)),
                        "incomplete_results": any(p.get("incomplete_results", False) for p in pages)}
            return pages[0] if len(pages) == 1 else pages
        return json.loads(raw)

    def _search(self, query: str, paginate: bool) -> dict[str, Any]:
        for attempt in range(3):
            elapsed = time.monotonic() - self._last_search
            if elapsed < self.search_delay:
                time.sleep(self.search_delay - elapsed)
            self._last_search = time.monotonic()
            try:
                data = self.api_json(
                    "search/issues",
                    params=["-X", "GET", "-f", f"q={query}", "-f", "per_page=100"],
                    paginate=paginate,
                )
                if not isinstance(data, dict) or data.get("incomplete_results"):
                    raise RuntimeError("GitHub returned incomplete search results")
                return data
            except RuntimeError as exc:
                if attempt < 2:
                    time.sleep(20 * (attempt + 1))
                    continue
                self.incomplete.append(f"Search incomplete: {query}")
                print(f"[warn] Search incomplete: {exc}", file=sys.stderr)
                return {}
        return {}

    def search_issues(self, query: str, paginate: bool = True) -> list[dict[str, Any]]:
        # GitHub Search caps a query at 1,000 results even with pagination.
        # Split the date range before paginating; never silently treat a cap as complete.
        def walk(q: str, lo: dt.date, hi: dt.date) -> list[dict[str, Any]]:
            first = self._search(q, False)
            if not first:
                return []
            total = int(first.get("total_count", 0))
            if total > 1000:
                if lo == hi:
                    self.incomplete.append(f"Search exceeds 1000 on {lo}: {query}")
                    return []
                mid = lo + (hi - lo) // 2
                right = mid + dt.timedelta(days=1)
                return (walk(f"{query} created:{lo}..{mid}", lo, mid)
                        + walk(f"{query} created:{right}..{hi}", right, hi))
            data = self._search(q, True) if paginate and total > 100 else first
            items = data.get("items", [])
            seen = {it.get("id", it.get("html_url")): it for it in items}
            if len(seen) != total or int(data.get("total_count", total)) != total:
                self.incomplete.append(f"Search pagination/count mismatch: {q}")
            return list(seen.values())

        return walk(query, dt.date(2007, 1, 1), dt.datetime.now(dt.timezone.utc).date())

    def repo_info(self, full_name: str) -> dict[str, Any] | None:
        key = full_name.lower()
        if key not in self._repo_cache:
            try:
                self._repo_cache[key] = self.api_json(f"repos/{full_name}")
            except RuntimeError:
                self.incomplete.append(f"Repository lookup failed: {full_name}")
                self._repo_cache[key] = None
        return self._repo_cache[key]

    def commit_pulls(self, repo: str, sha: str) -> list[dict[str, Any]]:
        cache_key = f"{repo.lower()}@{sha}"
        if cache_key not in self._commit_pulls_cache:
            try:
                res = self.api_json(f"repos/{repo}/commits/{sha}/pulls")
                self._commit_pulls_cache[cache_key] = res if isinstance(res, list) else []
            except RuntimeError:
                self.incomplete.append(f"Commit association lookup failed: {cache_key}")
                self._commit_pulls_cache[cache_key] = []
        return self._commit_pulls_cache[cache_key]


def parse_readme(readme_path: Path) -> dict[str, Any]:
    text = readme_path.read_text(encoding="utf-8")
    listed_repos: dict[str, int] = {}
    all_prs_query_repos: set[str] = set()
    linked_prs: set[str] = set()

    for line in text.splitlines():
        m = TABLE_ROW_RE.match(line)
        if m:
            repo = m.group(1)
            stars = int(m.group(2).replace(",", ""))
            rest = m.group(3)
            listed_repos[repo] = stars
            if "All merged PRs" in rest or "pulls?q=is%3Apr" in rest:
                all_prs_query_repos.add(repo.lower())

    for m in PR_URL_RE.finditer(text):
        linked_prs.add(f"{m.group(1).lower()}#{m.group(2)}")

    header_match = HEADER_TOTAL_RE.search(text)
    header_stars = int(header_match.group(1).replace(",", "")) if header_match else None
    header_count = int(header_match.group(2)) if header_match else None

    return {
        "text": text,
        "listed_repos": listed_repos,
        "listed_repos_lower": {r.lower(): r for r in listed_repos},
        "all_prs_query_repos": all_prs_query_repos,
        "linked_prs": linked_prs,
        "header_stars": header_stars,
        "header_count": header_count,
    }


def is_ignored_repo(repo: str, ignore_patterns: list[re.Pattern[str]], own_handles: set[str]) -> bool:
    owner = repo.split("/", 1)[0].lower()
    if owner in own_handles:
        return True
    return any(p.search(repo) for p in ignore_patterns)


def is_institutional(repo: str, institutional_orgs: set[str], watched_repos: set[str]) -> bool:
    owner = repo.split("/", 1)[0].lower()
    return owner in institutional_orgs or repo.lower() in watched_repos


def add_discovery(
    store: dict[str, DiscoveredPR],
    repo: str,
    number: int,
    title: str,
    author: str,
    merged_at: str,
    url: str,
    channel: str,
    note: str = "",
) -> None:
    key = f"{repo.lower()}#{number}"
    if key in store:
        store[key].channels.add(channel)
        if note and note not in store[key].source_note:
            store[key].source_note = "; ".join(filter(None, [store[key].source_note, note]))
    else:
        store[key] = DiscoveredPR(
            repo=repo,
            number=number,
            title=title,
            author=author,
            merged_at=merged_at[:10] if merged_at else "",
            url=f"https://github.com/{repo}/pull/{number}",
            channels={channel},
            source_note=note,
        )


def sync_readme_stars(readme_path: Path, live_stars: dict[str, int]) -> bool:
    text = readme_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    new_lines: list[str] = []
    repo_count = 0
    total_stars = 0

    for line in lines:
        m = TABLE_ROW_RE.match(line)
        if m:
            repo = m.group(1)
            old_stars_str = m.group(2)
            stars = live_stars.get(repo, int(old_stars_str.replace(",", "")))
            repo_count += 1
            total_stars += stars
            # Replace only the star column on this row.
            updated = re.sub(
                r"^(\|\s*\[" + re.escape(repo) + r"\]\([^)]+\)\s*\|\s*)[0-9,]+(\s*\|)",
                rf"\g<1>{stars:,}\g<2>",
                line,
                count=1,
            )
            new_lines.append(updated)
        else:
            new_lines.append(line)

    new_text = "\n".join(new_lines) + ("\n" if text.endswith("\n") else "")
    new_text = HEADER_TOTAL_RE.sub(
        f"**{total_stars:,} combined GitHub stars** across **{repo_count} projects**",
        new_text,
        count=1,
    )
    today_utc = dt.datetime.now(dt.timezone.utc).strftime("%B %-d, %Y UTC")
    new_text = re.sub(
        r"\*GitHub star counts checked [^*]+\.\*",
        f"*GitHub star counts checked {today_utc}. Totals count each listed repository once.*",
        new_text,
        count=1,
    )
    if new_text != text:
        readme_path.write_text(new_text, encoding="utf-8")
        return True
    return False


def safe_text(value: str) -> str:
    # Public tracking issue: prevent automatic mentions or injected Markdown/HTML.
    return re.sub(r"([\\`*_{}\[\]()<>#!|])", r"\\\1", value.replace("@", "＠").replace("\n", " ").replace("\r", " "))


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit upstream GitHub contributions vs profile README.")
    parser.add_argument("--readme", type=Path, default=Path("README.md"))
    parser.add_argument("--config", type=Path, default=Path("contributions-config.json"))
    parser.add_argument("--report-out", type=Path, default=None)
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument("--skip-timeline", action="store_true", help="Skip Channel 3 timeline crawl")
    parser.add_argument("--max-timeline-prs", type=int, default=0, help="Optional maximum; 0 means no cap")
    parser.add_argument("--sync-stars", action="store_true", help="Rewrite star counts in README.md")
    parser.add_argument("--fail-on-missing", action="store_true", help="Exit 2 if missing shelf items found")
    args = parser.parse_args()

    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    handles: list[str] = cfg["handles"]
    own_handles = {h.lower() for h in handles}
    min_stars: int = int(cfg.get("min_stars", 1000))
    institutional_orgs = {o.lower() for o in cfg.get("institutional_orgs", [])}
    watched_repos = {r.lower() for r in cfg.get("watched_repos", [])}
    ignore_patterns = [re.compile(p, re.I) for p in cfg.get("ignore_repo_patterns", [])]
    ignored_prs = {p.lower() for p in cfg.get("ignored_prs", [])}
    allow_all_query_cfg = {r.lower() for r in cfg.get("allow_all_prs_query_repos", [])}

    readme = parse_readme(args.readme)
    all_prs_query_repos = readme["all_prs_query_repos"] | allow_all_query_cfg
    listed_lower = set(readme["listed_repos_lower"].keys())

    gh = GitHubClient()
    discovered: dict[str, DiscoveredPR] = {}

    # ── Channel 1: Direct merged PRs authored by configured handles ──
    print("[channel 1] Scanning directly authored merged PRs...", file=sys.stderr)
    for h in handles:
        items = gh.search_issues(f"is:pr is:merged author:{h} -user:{h}")
        for it in items:
            repo = (it.get("repository_url") or "").replace("https://api.github.com/repos/", "")
            if not repo or is_ignored_repo(repo, ignore_patterns, own_handles):
                continue
            add_discovery(
                discovered,
                repo=repo,
                number=int(it["number"]),
                title=it.get("title", ""),
                author=(it.get("user") or {}).get("login", h),
                merged_at=(it.get("pull_request") or {}).get("merged_at") or it.get("closed_at", ""),
                url=it.get("html_url", ""),
                channel="direct-pr",
            )

    # ── Channel 2: Credited / co-authored / donor-ported merged PRs authored by others ──
    print("[channel 2] Scanning credited/co-authored merged PRs authored by others...", file=sys.stderr)
    for h in handles:
        for q, ch in (
            (f'is:pr is:merged "{h}" -author:{h} -user:{h}', "credited-mention"),
            (f'is:pr is:merged "{h}/" -user:{h}', "fork-reference"),
        ):
            items = gh.search_issues(q)
            for it in items:
                repo = (it.get("repository_url") or "").replace("https://api.github.com/repos/", "")
                if not repo or is_ignored_repo(repo, ignore_patterns, own_handles):
                    continue
                add_discovery(
                    discovered,
                    repo=repo,
                    number=int(it["number"]),
                    title=it.get("title", ""),
                    author=(it.get("user") or {}).get("login", ""),
                    merged_at=(it.get("pull_request") or {}).get("merged_at") or it.get("closed_at", ""),
                    url=it.get("html_url", ""),
                    channel=ch,
                )

    # ── Channel 3: `referenced` & `cross-referenced` timeline events on open/closed-unmerged PRs ──
    if not args.skip_timeline:
        print("[channel 3] Scanning timeline references on open & closed-unmerged PRs...", file=sys.stderr)
        source_prs: list[tuple[str, int]] = []
        for state_q in (
            f"is:pr {state} author:{handle} -user:{handle}"
            for handle in handles for state in ("is:open", "is:closed is:unmerged")
        ):
            for it in gh.search_issues(state_q):
                repo = (it.get("repository_url") or "").replace("https://api.github.com/repos/", "")
                if repo and not is_ignored_repo(repo, ignore_patterns, own_handles):
                    source_prs.append((repo, int(it["number"])))

        source_prs = sorted(set(source_prs))
        if args.max_timeline_prs and len(source_prs) > args.max_timeline_prs:
            gh.incomplete.append("Timeline scan capped by --max-timeline-prs")
            source_prs = source_prs[:args.max_timeline_prs]
        print(f"[channel 3] Checking timelines for {len(source_prs)} non-ignored upstream PRs...", file=sys.stderr)

        def fetch_timeline_refs(item: tuple[str, int]) -> list[dict[str, Any]]:
            repo, num = item
            out: list[dict[str, Any]] = []
            try:
                events = gh.api_json(f"repos/{repo}/issues/{num}/timeline?per_page=100", paginate=True)
            except RuntimeError:
                gh.incomplete.append(f"Timeline lookup failed: {repo}#{num}")
                return out
            if not isinstance(events, list):
                return out
            for ev in events:
                et = ev.get("event")
                if et == "referenced":
                    cu = ev.get("commit_url") or ""
                    m = REF_COMMIT_RE.match(cu)
                    if m:
                        target_repo, sha = m.group(1), m.group(2)
                        if not is_ignored_repo(target_repo, ignore_patterns, own_handles):
                            out.append({"kind": "commit", "orig": f"{repo}#{num}", "repo": target_repo, "sha": sha})
                elif et == "cross-referenced":
                    src = (ev.get("source") or {}).get("issue") or {}
                    pr_obj = src.get("pull_request")
                    if pr_obj and pr_obj.get("merged_at"):
                        target_repo = (src.get("repository") or {}).get("full_name") or (
                            src.get("repository_url") or ""
                        ).replace("https://api.github.com/repos/", "")
                        if target_repo and not is_ignored_repo(target_repo, ignore_patterns, own_handles):
                            out.append(
                                {
                                    "kind": "pr",
                                    "orig": f"{repo}#{num}",
                                    "repo": target_repo,
                                    "number": int(src["number"]),
                                    "title": src.get("title", ""),
                                    "author": (src.get("user") or {}).get("login", ""),
                                    "merged_at": pr_obj.get("merged_at", ""),
                                    "url": src.get("html_url", ""),
                                }
                            )
            return out

        raw_refs: list[dict[str, Any]] = []
        with ThreadPoolExecutor(max_workers=6) as pool:
            for batch in pool.map(fetch_timeline_refs, source_prs):
                raw_refs.extend(batch)

        # Deduplicate commit refs and resolve only repos that can qualify (listed/watched/institutional or >= min_stars).
        seen_commits: dict[tuple[str, str], str] = {}
        for ref in raw_refs:
            if ref["kind"] == "pr":
                add_discovery(
                    discovered,
                    repo=ref["repo"],
                    number=ref["number"],
                    title=ref["title"],
                    author=ref["author"],
                    merged_at=ref["merged_at"],
                    url=ref["url"],
                    channel="timeline-xref",
                    note=f"cross-referenced from {ref['orig']}",
                )
            else:
                seen_commits.setdefault((ref["repo"], ref["sha"]), ref["orig"])

        for (target_repo, sha), orig in seen_commits.items():
            qualifies = (
                target_repo.lower() in listed_lower
                or is_institutional(target_repo, institutional_orgs, watched_repos)
            )
            if not qualifies:
                info = gh.repo_info(target_repo)
                if info and int(info.get("stargazers_count", 0)) >= min_stars:
                    qualifies = True
            if not qualifies:
                continue
            for pr in gh.commit_pulls(target_repo, sha):
                if pr.get("merged_at"):
                    add_discovery(
                        discovered,
                        repo=target_repo,
                        number=int(pr["number"]),
                        title=pr.get("title", ""),
                        author=(pr.get("user") or {}).get("login", ""),
                        merged_at=pr["merged_at"],
                        url=pr.get("html_url", ""),
                        channel="timeline-commit-ref",
                        note=f"commit {sha[:8]} referenced {orig}",
                    )

    # ── Channel 4: Direct per-repo commit checks on listed & watched repos (bypasses fork search blind spot) ──
    print("[channel 4] Checking direct commits on listed & watched repos...", file=sys.stderr)
    direct_check_repos = sorted(
        {
            r
            for r in list(readme["listed_repos"].keys()) + list(cfg.get("watched_repos", []))
            if r.lower() not in all_prs_query_repos
        }
    )
    for repo in direct_check_repos:
        for handle in handles:
            try:
                commits = gh.api_json(f"repos/{repo}/commits?author={handle}&per_page=100", paginate=True)
            except RuntimeError:
                gh.incomplete.append(f"Commit scan failed: {repo} ({handle})")
                continue
            if not isinstance(commits, list):
                continue
            for c in commits:
                sha = c.get("sha")
                if not sha:
                    continue
                for pr in gh.commit_pulls(repo, sha):
                    if pr.get("merged_at"):
                        add_discovery(
                            discovered,
                            repo=repo,
                            number=int(pr["number"]),
                            title=pr.get("title", ""),
                            author=(pr.get("user") or {}).get("login", ""),
                            merged_at=pr["merged_at"],
                            url=pr.get("html_url", ""),
                            channel="direct-repo-commit",
                        )

    # ── Refresh live star counts for all listed repos + discovered repos ──
    all_repos = sorted(set(readme["listed_repos"].keys()) | {d.repo for d in discovered.values()})
    live_stars: dict[str, int] = {}
    for repo in all_repos:
        info = gh.repo_info(repo)
        if info is not None:
            live_stars[repo] = int(info.get("stargazers_count", 0))

    # ── Classify findings ──
    missing_new_repos: dict[str, list[DiscoveredPR]] = {}
    missing_prs_existing_repos: dict[str, list[DiscoveredPR]] = {}

    for key, item in sorted(discovered.items()):
        if key in readme["linked_prs"] or key in ignored_prs:
            continue
        info = gh.repo_info(item.repo)
        # The profile and its issue tracker are public. Never include private
        # repositories or unverified visibility in the report.
        if not info or info.get("private", True) or info.get("visibility") not in (None, "public"):
            continue
        repo_l = item.repo.lower()
        stars = live_stars.get(item.repo, 0)
        if repo_l in listed_lower:
            # Skip extra directly-authored PRs in repos that use an "All merged PRs" link.
            if repo_l in all_prs_query_repos and item.author.lower() in own_handles:
                continue
            missing_prs_existing_repos.setdefault(item.repo, []).append(item)
        else:
            if stars >= min_stars or is_institutional(item.repo, institutional_orgs, watched_repos):
                missing_new_repos.setdefault(item.repo, []).append(item)

    # Check README star math & drift
    readme_sum = sum(readme["listed_repos"].values())
    live_listed_sum = sum(live_stars.get(r, s) for r, s in readme["listed_repos"].items())
    star_drift = [
        (r, old, live_stars[r], live_stars[r] - old)
        for r, old in readme["listed_repos"].items()
        if r in live_stars and live_stars[r] != old
    ]
    header_mismatch = (
        readme["header_stars"] != readme_sum
        or readme["header_count"] != len(readme["listed_repos"])
    )

    if args.sync_stars:
        changed = sync_readme_stars(args.readme, live_stars)
        print(f"[sync-stars] README updated: {changed}", file=sys.stderr)

    # ── Build Markdown report ──
    now_str = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    md: list[str] = [
        f"# Shelf Observability Report ({now_str})",
        "",
        f"- **Listed repositories:** {len(readme['listed_repos'])} (README sum: **{readme_sum:,}**, live sum: **{live_listed_sum:,}**)",
        f"- **Potential upstream contributions found across 4 channels:** {len(discovered)}",
        f"- **Potential missing qualifying repositories (`>={min_stars:,}` stars or institutional):** {len(missing_new_repos)}",
        f"- **Potential missing PRs on already-listed repositories:** {sum(len(v) for v in missing_prs_existing_repos.values())}",
        "",
    ]

    if header_mismatch:
        md.append(
            f"> [!WARNING]\n> Header says **{readme['header_stars']:,} stars / {readme['header_count']} projects**, "
            f"but the table sums to **{readme_sum:,} stars / {len(readme['listed_repos'])} projects**.\n"
        )

    if missing_new_repos:
        md.append("## Potential missing qualifying repositories (review attribution)")
        md.append("")
        for repo, items in sorted(missing_new_repos.items(), key=lambda kv: -live_stars.get(kv[0], 0)):
            stars = live_stars.get(repo, 0)
            md.append(f"### [{repo}](https://github.com/{repo}) ({stars:,} stars)")
            for pr in sorted(items, key=lambda x: x.number):
                ch = ", ".join(sorted(pr.channels))
                note = f" — {safe_text(pr.source_note)}" if pr.source_note else ""
                md.append(f"- [#{pr.number}]({pr.url}) {safe_text(pr.title)} *(by `{safe_text(pr.author)}`, merged {pr.merged_at}, via `{ch}`{note})*")
            md.append("")

    if missing_prs_existing_repos:
        md.append("## Potential missing PRs on already-listed repositories (review attribution)")
        md.append("")
        for repo, items in sorted(missing_prs_existing_repos.items(), key=lambda kv: -live_stars.get(kv[0], 0)):
            stars = live_stars.get(repo, 0)
            md.append(f"### [{repo}](https://github.com/{repo}) ({stars:,} stars)")
            for pr in sorted(items, key=lambda x: x.number):
                ch = ", ".join(sorted(pr.channels))
                note = f" — {safe_text(pr.source_note)}" if pr.source_note else ""
                md.append(f"- [#{pr.number}]({pr.url}) {safe_text(pr.title)} *(by `{safe_text(pr.author)}`, merged {pr.merged_at}, via `{ch}`{note})*")
            md.append("")

    if gh.incomplete or args.skip_timeline:
        md.append("**Audit incomplete:** some channels or pages could not be checked. Do not infer that the shelf is current.")
        md.append("")
    if not missing_new_repos and not missing_prs_existing_repos and not header_mismatch and not gh.incomplete and not args.skip_timeline:
        md.append("No unlisted findings in the completed discovery scan.")
        md.append("")

    if star_drift:
        md.append("## Star count drift")
        md.append("")
        md.append("| Repository | README | Live | Delta |")
        md.append("|---|---:|---:|---:|")
        for r, old, new, delta in sorted(star_drift, key=lambda x: -abs(x[3])):
            sign = "+" if delta > 0 else ""
            md.append(f"| `{r}` | {old:,} | {new:,} | {sign}{delta:,} |")
        md.append("")

    report_md = "\n".join(md)
    print(report_md)

    if args.report_out:
        args.report_out.write_text(report_md, encoding="utf-8")

    payload = {
        "generated_at": now_str,
        "listed_count": len(readme["listed_repos"]),
        "readme_stars_sum": readme_sum,
        "live_stars_sum": live_listed_sum,
        "header_mismatch": header_mismatch,
        "complete": not gh.incomplete and not args.skip_timeline,
        "incomplete_count": len(gh.incomplete) + int(args.skip_timeline),
        "has_missing": bool(missing_new_repos or missing_prs_existing_repos or header_mismatch),
        "missing_new_repos": {
            r: [
                {
                    "number": p.number,
                    "title": p.title,
                    "author": p.author,
                    "merged_at": p.merged_at,
                    "url": p.url,
                    "channels": sorted(p.channels),
                    "source_note": p.source_note,
                    "stars": live_stars.get(r, 0),
                }
                for p in items
            ]
            for r, items in missing_new_repos.items()
        },
        "missing_prs_existing_repos": {
            r: [
                {
                    "number": p.number,
                    "title": p.title,
                    "author": p.author,
                    "merged_at": p.merged_at,
                    "url": p.url,
                    "channels": sorted(p.channels),
                    "source_note": p.source_note,
                    "stars": live_stars.get(r, 0),
                }
                for p in items
            ]
            for r, items in missing_prs_existing_repos.items()
        },
        "star_drift": [
            {"repo": r, "readme": old, "live": new, "delta": delta}
            for r, old, new, delta in star_drift
        ],
    }
    if args.json_out:
        args.json_out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    if not payload["complete"]:
        return 3
    if args.fail_on_missing and payload["has_missing"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

