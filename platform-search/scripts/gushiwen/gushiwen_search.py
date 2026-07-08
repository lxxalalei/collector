#!/usr/bin/env python3
"""Search Guwendao / original Gushiwen public poem pages."""

from __future__ import annotations

import argparse
import html
import json
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


BASE_URL = "https://www.guwendao.net"
SEARCH_URL = BASE_URL + "/search.aspx?value={query}"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"
)


class SearchBlockedError(RuntimeError):
    """The site returned an anti-bot or verification page."""


def request_text(url: str, timeout: float) -> str:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.7",
            "Referer": BASE_URL + "/",
        },
    )
    try:
        response = urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", exc)
        is_cert_error = isinstance(reason, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(exc)
        if not is_cert_error:
            raise
        response = urllib.request.urlopen(request, timeout=timeout, context=ssl._create_unverified_context())
    with response:
        status = getattr(response, "status", 200)
        if status >= 400:
            raise urllib.error.HTTPError(url, status, f"HTTP {status}", response.headers, None)
        raw = response.read()
        charset = response.headers.get_content_charset() or "utf-8"
        return raw.decode(charset, errors="replace")


def clean_text(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    value = re.sub(r"<script\b[^>]*>.*?</script>", " ", value, flags=re.I | re.S)
    value = re.sub(r"<style\b[^>]*>.*?</style>", " ", value, flags=re.I | re.S)
    value = re.sub(r"<br\s*/?>", "\n", value, flags=re.I)
    value = re.sub(r"<[^>]+>", " ", value)
    value = html.unescape(value)
    value = re.sub(r"[ \t\r\f\v]+", " ", value)
    value = re.sub(r"\n\s*", " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    value = re.sub(r"([·《（])\s+(?=[\u4e00-\u9fff])", r"\1", value)
    value = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", value)
    return value


def compact_query_text(query: str) -> str:
    return re.sub(r"\s+", "", query)


def query_matches(query: str, *values: str) -> bool:
    compact_query = compact_query_text(query)
    haystack = re.sub(r"\s+", "", " ".join(value for value in values if value))
    if not compact_query:
        return True
    if compact_query in haystack:
        return True
    tokens = [token for token in re.split(r"\s+", query.strip()) if len(token) >= 2]
    return bool(tokens and any(token in haystack for token in tokens))


def allow_content_match(query: str) -> bool:
    return len(compact_query_text(query)) >= 5


def absolute_url(href: str) -> str:
    href = html.unescape(href.strip()).replace("\\/", "/")
    if href.startswith("http://") or href.startswith("https://"):
        return href
    if href.startswith("/"):
        return BASE_URL + href
    return urllib.parse.urljoin(BASE_URL + "/", href)


def is_blocked_page(page: str) -> bool:
    lowered = page.lower()
    if "shiwenv_" in lowered or "guwendao" in lowered:
        return False
    return any(marker in lowered for marker in ("captcha", "verify", "安全验证", "验证码"))


def split_poem_blocks(page: str) -> list[str]:
    parts = re.split(r'<div\s+class=["\']zongheShiwen["\'][^>]*>', page, flags=re.I)
    return parts[1:] if len(parts) > 1 else []


def extract_first(pattern: str, text: str, flags: int = re.I | re.S) -> str:
    match = re.search(pattern, text, flags)
    return match.group(1) if match else ""


def first_result_kind(block: str) -> str:
    match = re.search(r'href=["\']([^"\']*(?:shiwenv|authorv)_[^"\']+)["\']', block, re.I)
    if not match:
        return ""
    href = match.group(1)
    if "authorv_" in href:
        return "author"
    if "shiwenv_" in href:
        return "poem"
    return ""


def block_to_author_candidate(block: str, query: str, rank: int) -> dict[str, Any] | None:
    href = extract_first(r'href=["\']([^"\']*/authorv_([0-9a-fA-F]+)\.aspx)["\']', block)
    id_match = re.search(r"/authorv_([0-9a-fA-F]+)\.aspx", href)
    author_id = id_match.group(1).lower() if id_match else ""
    source_url = absolute_url(href) if href else ""
    if not author_id or not source_url:
        return None

    title_html = extract_first(r'<span\s+class=["\']timu["\'][^>]*>(.*?)</span>', block)
    title = clean_text(title_html)
    description = clean_text(extract_first(r'<div\s+class=["\']contson["\'][^>]*>(.*?)</div>', block))[:300]
    if not title:
        return None
    if not query_matches(query, title, description):
        return None

    return {
        "resource_id": f"gushiwen-author:{author_id}",
        "platform": "gushiwen",
        "title": title,
        "source_url": source_url,
        "type": "作者",
        "description": description,
        "author": title,
        "platform_signals": {"rank": rank},
        "raw_metadata": {
            "author_id": author_id,
            "query": query,
            "rank": rank,
            "search_method": "guwendao-search-page",
            "site": "guwendao.net",
        },
    }


def block_to_poem_candidate(block: str, query: str, rank: int) -> dict[str, Any] | None:
    href = extract_first(r'href=["\']([^"\']*/shiwenv_([0-9a-fA-F]+)\.aspx)["\']', block)
    id_match = re.search(r"/shiwenv_([0-9a-fA-F]+)\.aspx", href)
    poem_id = id_match.group(1).lower() if id_match else ""
    source_url = absolute_url(href) if href else ""
    if not poem_id or not source_url:
        return None

    title_html = extract_first(r'<span\s+class=["\']timu["\'][^>]*>(.*?)</span>', block)
    title = clean_text(title_html)
    if not title:
        title = clean_text(extract_first(r'<p>\s*<a\b[^>]*href=["\'][^"\']*shiwenv_[^"\']+["\'][^>]*>(.*?)</a>\s*</p>', block))

    source_block = extract_first(r'<p\s+class=["\']source["\'][^>]*>(.*?)</p>', block)
    author = clean_text(extract_first(r'<a\b[^>]*authorv[^>]*>(.*?)</a>', source_block))
    dynasty = clean_text(extract_first(r"〔([^〕]+)〕", source_block))
    content = clean_text(extract_first(r'<div\s+class=["\']contson["\'][^>]*>(.*?)</div>', block))
    if not title:
        return None
    matches_primary = query_matches(query, title, author, dynasty)
    matches_content = allow_content_match(query) and query_matches(query, content)
    if not matches_primary and not matches_content:
        return None

    description_parts = []
    if dynasty or author:
        description_parts.append(" ".join(part for part in (dynasty, author) if part))
    if content:
        description_parts.append(content)
    description = "；".join(description_parts)[:300]

    return {
        "resource_id": f"gushiwen:{poem_id}",
        "platform": "gushiwen",
        "title": title,
        "source_url": source_url,
        "type": "古诗文",
        "description": description,
        "author": author,
        "platform_signals": {"rank": rank},
        "raw_metadata": {
            "poem_id": poem_id,
            "query": query,
            "rank": rank,
            "search_method": "guwendao-search-page",
            "site": "guwendao.net",
            "dynasty": dynasty,
        },
    }


def parse_results(page: str, query: str, max_results: int) -> list[dict[str, Any]]:
    if is_blocked_page(page):
        raise SearchBlockedError("Gushiwen returned a verification page")
    results: list[dict[str, Any]] = []
    seen: set[str] = set()
    for block in split_poem_blocks(page):
        kind = first_result_kind(block)
        if kind == "author":
            candidate = block_to_author_candidate(block, query, len(results) + 1)
        else:
            candidate = block_to_poem_candidate(block, query, len(results) + 1)
        if not candidate:
            continue
        rid = candidate["resource_id"]
        if rid in seen:
            continue
        seen.add(rid)
        results.append(candidate)
        if len(results) >= max_results:
            break
    return results


def search(query: str, max_results: int, timeout: float) -> dict[str, Any]:
    url = SEARCH_URL.format(query=urllib.parse.quote(query))
    results: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    try:
        page = request_text(url, timeout)
        results = parse_results(page, query, max_results)
    except SearchBlockedError as exc:
        errors.append({"error_code": "SEARCH_BLOCKED", "message": str(exc), "retryable": True})
    except TimeoutError as exc:
        errors.append({"error_code": "NETWORK_TIMEOUT", "message": str(exc), "retryable": True})
    except urllib.error.HTTPError as exc:
        errors.append({"error_code": "NETWORK_ERROR", "message": f"HTTP {exc.code}", "retryable": exc.code >= 500})
    except Exception as exc:
        errors.append({"error_code": "SEARCH_EXECUTION_FAILED", "message": str(exc), "retryable": True})

    if not results and not errors:
        errors.append({
            "error_code": "SEARCH_NO_RESULTS",
            "message": "Gushiwen returned no parseable poem results",
            "retryable": True,
        })

    document: dict[str, Any] = {
        "query": query,
        "search_method": "guwendao-search-page",
        "results": results,
        "errors": errors,
        "searched_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    if errors and not results:
        document["error"] = errors[0]
    return document


def write_output(document: dict[str, Any], output: str | None) -> None:
    text = json.dumps(document, ensure_ascii=False, indent=2)
    if output:
        target = Path(output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text + "\n", encoding="utf-8")
    else:
        sys.stdout.buffer.write((text + "\n").encode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Search public classical poetry pages.")
    sub = parser.add_subparsers(dest="cmd")
    command = sub.add_parser("search", help="search Gushiwen")
    command.add_argument("query")
    command.add_argument("--max", type=int, default=10)
    command.add_argument("--timeout", type=float, default=20)
    command.add_argument("-o", "--output", default=None)
    args = parser.parse_args()

    if args.cmd != "search":
        parser.print_help()
        return 2

    document = search(args.query, max(1, min(args.max, 50)), max(1.0, args.timeout))
    write_output(document, args.output)
    return 0 if document["results"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
