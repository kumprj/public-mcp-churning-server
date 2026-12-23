"""Daily churning digest emails for signed-in subscribers.

Collects shared Reddit/blog/NLL items once per run, filters out URLs already sent to each
subscriber, personalizes with the subscriber's saved cards when present (or sends a generic
digest otherwise), and handles one-click unsubscribe links.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import os
import re
import secrets
import smtplib
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date, timedelta
from email.message import EmailMessage
from html import escape
from pathlib import Path
from typing import Any

import psycopg
from dotenv import load_dotenv
from starlette.requests import Request
from starlette.responses import HTMLResponse, Response
from starlette.routing import Route

from public_mcp import metrics
from public_mcp.db_pool import commit_if_supported, pooled_connection

WINDOW_HOURS = 36
CANDIDATE_LIMIT = 100
PROMO_OFFER_DAYS = 2
PROMO_OFFER_LIMIT = 8
SNIPPET_WORDS_DEFAULT = 220
EXCLUDED_ASSESSMENT_CATEGORIES = ("satire", "spam", "off_topic")
PROMO_NOTE = "Observed on blogs; verify terms with the issuer before applying."
UNSUBSCRIBE_PATH = "/digest/unsubscribe"
UNSUBSCRIBE_TTL_DAYS = 90
# Dedupe only looks up URLs from the current window (WINDOW_HOURS, or --hours), so older sent rows are dead weight.
SENT_RETENTION_DAYS = 30
_HOST_RE = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9.-]*[a-zA-Z0-9])?")

_FONT = "-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif"
_MUTED = "#6b7280"
_LINK = "color:#1d4ed8;text-decoration:none"
_SECURITY_HEADERS = {
    "Cache-Control": "no-store",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}


def _database_backend():
    from churning_mcp import db

    return db


def _digest_backend():
    from churning_mcp import digest

    return digest


def _reddit_backend():
    from churning_mcp import reddit

    return reddit


def _rules_backend():
    from churning_mcp import rules

    return rules


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _h(text: object) -> str:
    return escape(str(text), quote=True)


def _page(title: str, message: str, status_code: int, *, form_token: str | None = None) -> HTMLResponse:
    form = ""
    if form_token is not None:
        form = (
            f'<form method="post" action="{UNSUBSCRIBE_PATH}" style="margin-top:16px">'
            f'<input type="hidden" name="token" value="{_h(form_token)}">'
            '<button type="submit" style="padding:10px 18px;font-size:14px;font-weight:600;'
            'background:#111827;color:#fff;border:0;border-radius:6px;cursor:pointer">'
            "Unsubscribe</button></form>"
        )
    body = (
        "<!doctype html><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
        f"<title>{_h(title)}</title>"
        f'<div style="max-width:480px;margin:48px auto;padding:0 16px;font-family:{_FONT};'
        f'font-size:15px;line-height:1.5;color:#111827">'
        f'<h1 style="font-size:20px;margin:0 0 12px">{_h(title)}</h1>'
        f"<p style='margin:0;color:#374151'>{_h(message)}</p>{form}</div>"
    )
    return HTMLResponse(body, status_code=status_code, headers=_SECURITY_HEADERS)


@dataclass(frozen=True)
class SmtpSettings:
    host: str
    port: int
    user: str
    password: str
    sender: str

    @classmethod
    def from_env(cls) -> SmtpSettings | None:
        user = os.environ.get("SMTP_USER", "").strip()
        password = os.environ.get("SMTP_PASSWORD", "")
        if not user and not password:
            return None
        if not user or not password:
            raise ValueError("Set both SMTP_USER and SMTP_PASSWORD, or neither.")
        host = os.environ.get("SMTP_HOST", "smtp.gmail.com").strip() or "smtp.gmail.com"
        raw_port = os.environ.get("SMTP_PORT", "587").strip() or "587"
        if not raw_port.isdigit() or not 1 <= int(raw_port) <= 65535:
            raise ValueError("SMTP_PORT must be between 1 and 65535.")
        sender = os.environ.get("SMTP_FROM", "").strip() or user
        return cls(host=host, port=int(raw_port), user=user, password=password, sender=sender)


@dataclass
class DigestPool:
    focus: list[tuple[str, list[dict[str, Any]]]] = field(default_factory=list)
    data_points: list[dict[str, Any]] = field(default_factory=list)
    posts: list[dict[str, Any]] = field(default_factory=list)
    articles: list[dict[str, Any]] = field(default_factory=list)
    new_reddit: int = 0
    nll_offers: list[dict[str, Any]] = field(default_factory=list)
    promo_offers: list[dict[str, Any]] = field(default_factory=list)

    def all_urls(self) -> list[str]:
        items = [i for _, items in self.focus for i in items] + self.data_points + self.posts + self.articles
        return list(dict.fromkeys(i["url"] for i in items))


@dataclass
class DigestData:
    cards: list[dict[str, Any]] = field(default_factory=list)
    data_points: list[dict[str, Any]] = field(default_factory=list)
    posts: list[dict[str, Any]] = field(default_factory=list)
    articles: list[dict[str, Any]] = field(default_factory=list)
    new_reddit: int = 0
    new_articles: int = 0
    nll_offers: list[dict[str, Any]] = field(default_factory=list)
    focus: list[tuple[str, list[dict[str, Any]]]] = field(default_factory=list)
    promo_offers: list[dict[str, Any]] = field(default_factory=list)

    def sent_urls(self) -> list[str]:
        items = [i for _, items in self.focus for i in items] + self.data_points + self.posts + self.articles
        return list(dict.fromkeys(i["url"] for i in items))


def collect_pool(conn: psycopg.Connection, hours: int = WINDOW_HOURS, today: date | None = None) -> DigestPool:
    """Fetch shared Reddit, blog, and NLL candidates once for all subscribers."""
    dg = _digest_backend()
    noisy_channels = sorted(name.lower() for name, minimum in _reddit_backend().SUBREDDITS.items() if minimum > 1)
    yesterday = (today or date.today()) - timedelta(days=1)

    def ranked(
        kinds: tuple[str, ...],
        limit: int,
        *,
        channel: str | None = None,
        megathread: str | None = None,
        titles: list[str] | None = None,
        with_posts: bool = False,
        snippet: int = dg.SNIPPET_CHARS,
        window: int = hours,
    ) -> list[dict[str, Any]]:
        return conn.execute(
            """
            WITH recent AS (
                SELECT * FROM documents WHERE kind IN ('post', 'comment')
                AND coalesce(source_type, 'reddit') = 'reddit'
                AND created_at >= now() - make_interval(hours => %(hours)s)
            ), thread_chatter AS (
                SELECT thread_id, count(*) AS n FROM recent WHERE kind = 'comment' GROUP BY thread_id
            ), reply_chatter AS (
                SELECT parent_id, count(*) AS n FROM recent WHERE kind = 'comment' GROUP BY parent_id
            )
            SELECT r.channel, r.kind, r.thread_id, r.title, left(r.body, %(snippet)s + 40) AS snippet, r.score, r.url,
                   CASE WHEN r.kind = 'post' THEN coalesce(t.n, 0) ELSE coalesce(p.n, 0) END AS chatter,
                   da.category AS assessment_category, da.outcome AS assessment_outcome
            FROM recent r
            LEFT JOIN thread_chatter t ON t.thread_id = r.id
            LEFT JOIN reply_chatter p ON p.parent_id = r.id
            LEFT JOIN document_assessments da
                ON da.document_id = r.id AND da.content_hash = r.content_hash
            WHERE r.kind = ANY(%(kinds)s) AND lower(r.channel) <> ALL(%(noisy)s)
              AND (%(channel)s::text IS NULL OR lower(r.channel) = %(channel)s)
              AND NOT (r.kind = 'post' AND r.title ~* %(any_megathread)s)
              AND (%(megathread)s::text IS NULL OR r.title ~* %(megathread)s
                   OR (%(with_posts)s AND r.kind = 'post'))
              AND (%(titles)s::text[] IS NULL OR lower(r.title) = ANY(%(titles)s))
              AND (da.category IS NULL OR da.category <> ALL(%(excluded_categories)s))
            ORDER BY (da.category = 'data_point') DESC NULLS LAST, chatter DESC, r.score DESC NULLS LAST,
                     r.created_at DESC
            LIMIT %(limit)s
            """,
            {
                "hours": window,
                "kinds": list(kinds),
                "noisy": noisy_channels,
                "channel": channel,
                "any_megathread": dg.MEGATHREAD,
                "megathread": megathread,
                "titles": titles,
                "with_posts": with_posts,
                "snippet": snippet,
                "excluded_categories": list(EXCLUDED_ASSESSMENT_CATEGORIES),
                "limit": limit,
            },
        ).fetchall()

    focus = [
        (
            heading,
            ranked(
                ("comment",),
                CANDIDATE_LIMIT,
                channel=sub,
                titles=dg.daily_thread_titles(prefixes, yesterday),
                snippet=dg.FOCUS_SNIPPET_CHARS,
                window=dg.DAILY_THREAD_HOURS,
            ),
        )
        for heading, sub, prefixes in dg.DAILY_THREADS
    ]
    focus.append(
        (
            dg.AWARDTRAVEL_HEADING,
            ranked(
                ("post", "comment"),
                CANDIDATE_LIMIT,
                channel="awardtravel",
                megathread=dg.MEGATHREAD,
                with_posts=True,
                snippet=dg.FOCUS_SNIPPET_CHARS,
            ),
        )
    )
    data_points = ranked(("comment",), CANDIDATE_LIMIT)
    posts = ranked(("post",), CANDIDATE_LIMIT)
    articles = conn.execute(
        "SELECT DISTINCT ON (thread_id) channel, title, url, created_at FROM documents "
        "WHERE kind = 'article' AND created_at >= now() - make_interval(hours => %s) "
        "ORDER BY thread_id, created_at DESC",
        (hours,),
    ).fetchall()
    new_reddit = conn.execute(
        "SELECT count(*) AS n FROM documents WHERE kind IN ('post', 'comment') "
        "AND coalesce(source_type, 'reddit') = 'reddit' "
        "AND created_at >= now() - make_interval(hours => %s)",
        (hours,),
    ).fetchone()["n"]
    nll_offers = conn.execute(
        "SELECT product, title, source_url, link_urls, bonus_amount, bonus_unit, spend_amount, spend_months, "
        "dated_at, first_seen_at >= now() - make_interval(hours => %s) AS is_new "
        "FROM current_nll_offers ORDER BY is_new DESC, dated_at DESC LIMIT %s",
        (hours, dg.TOP_NLL),
    ).fetchall()
    ref_day = today or date.today()
    promo_offers = conn.execute(
        "SELECT issuer, product, is_business, bonus_points, bonus_program, msr_amount, msr_months, "
        "annual_fee, first_year_fee_waived, historic_high_points, source_url, observed_on, expires_on "
        "FROM promotional_offers "
        "WHERE observed_on >= %s AND (expires_on IS NULL OR expires_on >= %s) "
        "ORDER BY observed_on DESC, bonus_points DESC LIMIT %s",
        (ref_day - timedelta(days=PROMO_OFFER_DAYS), ref_day, PROMO_OFFER_LIMIT),
    ).fetchall()
    return DigestPool(
        focus=focus,
        data_points=data_points,
        posts=posts,
        articles=articles,
        new_reddit=new_reddit,
        nll_offers=nll_offers,
        promo_offers=promo_offers,
    )


def build_for_owner(pool: DigestPool, cards: list[dict[str, Any]], sent_urls: set[str]) -> DigestData:
    """Slice `pool` for one subscriber, excluding already-sent URLs and personalizing if `cards` is non-empty."""
    dg = _digest_backend()
    focus: list[tuple[str, list[dict[str, Any]]]] = []
    for heading, candidates in pool.focus:
        items = [item for item in candidates if item["url"] not in sent_urls][: dg.TOP_FOCUS]
        if heading == dg.AWARDTRAVEL_HEADING:
            items = dg.group_by_thread(items)
        focus.append((heading, items))
    shown = {item["url"] for _, items in focus for item in items}
    excluded = sent_urls | shown
    points = dg.group_by_thread(
        [item for item in pool.data_points if item["url"] not in excluded][: dg.TOP_DATA_POINTS]
    )
    posts = [item for item in pool.posts if item["url"] not in excluded][: dg.TOP_POSTS]

    keywords = dg.portfolio_keywords(cards) if cards else set()
    articles = [
        {**a, "relevant": bool(keywords and dg.is_relevant(a["title"], keywords))}
        for a in pool.articles
        if a["url"] not in sent_urls
    ]
    articles.sort(key=lambda a: (not a["relevant"], -a["created_at"].timestamp()))
    return DigestData(
        cards=cards,
        data_points=points,
        posts=posts,
        articles=articles[: dg.TOP_ARTICLES],
        new_reddit=pool.new_reddit,
        new_articles=len(articles),
        nll_offers=pool.nll_offers,
        focus=focus,
        promo_offers=pool.promo_offers,
    )


def _chatter(p: dict[str, Any]) -> str:
    n = p.get("chatter") or 0
    if not n:
        return ""
    noun = ("comment" if n == 1 else "comments") if p["kind"] == "post" else ("reply" if n == 1 else "replies")
    return f"{n} {noun}"


def _outcome_tag(p: dict[str, Any]) -> str:
    outcome = p.get("assessment_outcome")
    return outcome.replace("_", " ") if outcome else ""


def _score(p: dict[str, Any]) -> str:
    tag = _outcome_tag(p)
    parts = (
        ([tag] if tag else [])
        + ([] if p["score"] is None else [f"score {p['score']}"])
        + ([_chatter(p)] if _chatter(p) else [])
    )
    return f" ({', '.join(parts)})" if parts else ""


def _trim_snippet(text: str, limit: int) -> str:
    collapsed = " ".join(text.split())
    if len(collapsed) <= limit:
        return collapsed
    cut = collapsed.rfind(" ", 0, limit)
    if cut <= 0:
        cut = limit
    return collapsed[:cut].rstrip(".,;:- ") + "…"


def _snippet(p: dict[str, Any], limit: int = SNIPPET_WORDS_DEFAULT) -> str:
    return _trim_snippet(p.get("snippet") or "", limit)


def _promo_offer_text(o: dict[str, Any]) -> str:
    program = f" {o['bonus_program']}" if o.get("bonus_program") else " pts"
    text = f"{o['issuer']} {o['product']}: {o['bonus_points']:,}{program}"
    if o.get("msr_amount") is not None and o.get("msr_months"):
        text += f" after ${float(o['msr_amount']):,.0f} in {o['msr_months']} mo"
    if o.get("first_year_fee_waived"):
        text += " (1st yr fee waived)"
    if o.get("historic_high_points") and o["bonus_points"] >= o["historic_high_points"]:
        text += " [historic high]"
    return text


def _preheader(data: DigestData) -> str:
    parts: list[str] = []
    new_nll = sum(1 for n in data.nll_offers if n.get("is_new"))
    if new_nll:
        parts.append(f"{new_nll} new NLL")
    if data.promo_offers:
        parts.append(f"{len(data.promo_offers)} elevated offer{'s' if len(data.promo_offers) != 1 else ''}")
    if data.data_points:
        parts.append(f"{len(data.data_points)} data points")
    if data.new_articles:
        parts.append(f"{data.new_articles} blog headlines")
    return ", ".join(parts) if parts else f"{data.new_reddit} Reddit items, {data.new_articles} blog articles"


def render_digest(
    data: DigestData,
    today: date,
    *,
    window_hours: int = WINDOW_HOURS,
    unsubscribe_url: str | None = None,
) -> tuple[str, str]:
    """Render `(subject, plain_text_body)` for a subscriber (personalized when `data.cards` is non-empty)."""
    dg = _digest_backend()
    nll_note = _rules_backend().NLL_NOTE
    rule = "-" * 60
    subject = f"Churning Digest {today.strftime('%m-%d-%Y')}"
    lines = [
        f"CHURNING DIGEST - {today.strftime('%a %b %d, %Y')}",
        f"New in the last {window_hours}h: {data.new_reddit} Reddit items, {data.new_articles} blog articles",
    ]
    if data.cards:
        lines += ["", rule, "YOUR PORTFOLIO", rule, *dg.portfolio_lines(data.cards, today)]
    lines += ["", rule, "AMEX NO LIFETIME LANGUAGE LINKS (Doctor of Credit)", rule]
    if data.nll_offers:
        new_nll = [n for n in data.nll_offers if n.get("is_new")]
        ongoing_nll = [n for n in data.nll_offers if not n.get("is_new")]
        for n in new_nll:
            lines.append(f"[NEW] {dg.nll_offer_text(n)}")
            lines += [f"   {n['title']}", f"   Post: {n['source_url']}"]
            lines += [f"   Link: {u}" for u in n["link_urls"]]
        if ongoing_nll:
            if new_nll:
                lines.append("")
            lines.append("Ongoing tracked NLLs:")
            for n in ongoing_nll:
                lines.append(f"- {dg.nll_offer_text(n)} — {n['title']} ({n['source_url']})")
        lines += ["", nll_note]
    else:
        lines.append("None currently tracked.")
    if data.promo_offers:
        lines += ["", rule, "ELEVATED OFFERS (verify with issuer)", rule]
        for o in data.promo_offers:
            lines.append(f"- {_promo_offer_text(o)}")
            if o.get("source_url"):
                lines.append(f"  {o['source_url']}")
        lines += ["", PROMO_NOTE]

    def numbered(items: list[dict[str, Any]]) -> list[str]:
        out: list[str] = []
        for i, p in enumerate(items, 1):
            out.append(f"{i}. [r/{p['channel']}] {p['title']}{_score(p)}")
            if _snippet(p):
                out.append(f"   {_snippet(p)}")
            out += [f"   {p['url']}", ""]
        return out[:-1]

    lines += [
        "",
        rule,
        f"R/CHURNING (YESTERDAY'S THREADS) AND R/AWARDTRAVEL (LAST {window_hours}H), MOST ACTIVE FIRST",
        rule,
    ]
    for heading, items in data.focus:
        lines.append(f"{heading}:")
        lines += numbered(items) or ["Nothing new."]
        lines.append("")
    if data.focus:
        lines.pop()
    else:
        lines.append("Nothing new.")
    lines += ["", rule, f"TOP DATA POINTS (comments, last {window_hours}h, most active first)", rule]
    lines += numbered(data.data_points) or ["Nothing new."]
    lines += ["", rule, f"TOP REDDIT POSTS (last {window_hours}h, most active first)", rule]
    if data.posts:
        for i, p in enumerate(data.posts, 1):
            lines += [f"{i}. [r/{p['channel']}] {p['title']}{_score(p)}", f"   {p['url']}", ""]
        lines.pop()
    else:
        lines.append("Nothing new.")
    blog_heading = "BLOG HEADLINES (* = mentions a card you hold)" if data.cards else "BLOG HEADLINES"
    lines += ["", rule, blog_heading, rule]
    if data.articles:
        lines += [
            f"{'*' if (data.cards and a['relevant']) else '-'} {a['channel']}: {a['title']}\n  {a['url']}"
            for a in data.articles
        ]
    else:
        lines.append("Nothing new.")

    lines += ["", rule]
    if not data.cards:
        lines.append(
            "Tip: Save your cards in your connected AI app to add 5/24 status, anniversary reminders, "
            "and card-specific blog highlights."
        )
    lines.append("You're receiving this because you opted in to the daily Churning digest.")
    if unsubscribe_url:
        lines.append(f"Unsubscribe: {unsubscribe_url}")
    else:
        lines.append("Manage your subscription in your connected AI app.")
    return subject, "\n".join(lines) + "\n"


def _section(title: str, inner: str) -> str:
    return (
        f'<h2 style="font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:{_MUTED};'
        f'border-bottom:1px solid #e5e7eb;padding-bottom:6px;margin:28px 0 12px">{_h(title)}</h2>{inner}'
    )


def _item(p: dict[str, Any], with_snippet: bool) -> str:
    tag = _outcome_tag(p)
    meta_parts = [f"r/{_h(p['channel'])}"]
    if tag:
        meta_parts.append(f'<span style="color:#065f46;font-weight:600">{_h(tag)}</span>')
    if p["score"] is not None:
        meta_parts.append(f"score {_h(p['score'])}")
    if _chatter(p):
        meta_parts.append(_h(_chatter(p)))
    meta = " &middot; ".join(meta_parts)
    text = _snippet(p)
    snippet = f'<div style="color:#374151;margin-top:4px">{_h(text)}</div>' if with_snippet and text else ""
    return (
        f'<div style="margin:0 0 14px"><a href="{_h(p["url"])}" style="{_LINK};font-weight:600">{_h(p["title"])}</a>'
        f'<div style="color:{_MUTED};font-size:12px">{meta}</div>{snippet}</div>'
    )


def render_digest_html(
    data: DigestData,
    today: date,
    *,
    window_hours: int = WINDOW_HOURS,
    unsubscribe_url: str | None = None,
) -> str:
    """Render the subscriber digest as an HTML email body with inline styles."""
    dg = _digest_backend()
    nll_note = _rules_backend().NLL_NOTE
    empty = f'<div style="color:{_MUTED}">Nothing new.</div>'

    def rows(lines: list[str]) -> str:
        return "".join(f'<div style="margin:2px 0">{_h(line)}</div>' for line in lines)

    portfolio_html = _section("Your portfolio", rows(dg.portfolio_lines(data.cards, today))) if data.cards else ""
    points = "".join(_item(p, True) for p in data.data_points) or empty
    posts = "".join(_item(p, False) for p in data.posts) or empty
    focus = (
        "".join(
            f'<h3 style="font-size:14px;margin:16px 0 8px">{_h(heading)}</h3>'
            + ("".join(_item(p, True) for p in items) or empty)
            for heading, items in data.focus
        )
        or empty
    )
    articles = (
        "".join(
            f'<div style="margin:0 0 10px">{"&#9733; " if (data.cards and a["relevant"]) else ""}'
            f'<a href="{_h(a["url"])}" style="{_LINK}">{_h(a["title"])}</a>'
            f'<div style="color:{_MUTED};font-size:12px">{_h(a["channel"])}</div></div>'
            for a in data.articles
        )
        or empty
    )
    if data.nll_offers:
        new_nll = [n for n in data.nll_offers if n.get("is_new")]
        ongoing_nll = [n for n in data.nll_offers if not n.get("is_new")]
        new_html = "".join(
            f'<div style="margin:0 0 14px"><div style="font-weight:600">[NEW] {_h(dg.nll_offer_text(n))}</div>'
            f'<div><a href="{_h(n["source_url"])}" style="{_LINK}">{_h(n["title"])}</a></div>'
            + "".join(f'<div><a href="{_h(u)}" style="{_LINK}">{_h(u)}</a></div>' for u in n["link_urls"])
            + "</div>"
            for n in new_nll
        )
        ongoing_html = (
            '<div style="margin:8px 0 12px;color:#374151;font-size:13px">'
            '<div style="font-weight:600;margin-bottom:4px">Ongoing tracked NLLs</div>'
            + "".join(
                f'<div style="margin:2px 0">&bull; {_h(dg.nll_offer_text(n))} &mdash; '
                f'<a href="{_h(n["source_url"])}" style="{_LINK}">{_h(n["title"])}</a></div>'
                for n in ongoing_nll
            )
            + "</div>"
            if ongoing_nll
            else ""
        )
        nll_html = new_html + ongoing_html + f'<div style="color:{_MUTED};font-size:12px">{_h(nll_note)}</div>'
    else:
        nll_html = f'<div style="color:{_MUTED}">None currently tracked.</div>'
    promo_html = (
        _section(
            "Elevated offers",
            "".join(
                f'<div style="margin:0 0 10px"><div style="font-weight:600">{_h(_promo_offer_text(o))}</div>'
                + (
                    f'<div><a href="{_h(o["source_url"])}" style="{_LINK}">Source</a></div>'
                    if o.get("source_url")
                    else ""
                )
                + "</div>"
                for o in data.promo_offers
            )
            + f'<div style="color:{_MUTED};font-size:12px">{_h(PROMO_NOTE)}</div>',
        )
        if data.promo_offers
        else ""
    )
    blog_heading = "Blog headlines (\u2605 = mentions a card you hold)" if data.cards else "Blog headlines"
    tip_html = (
        '<div style="margin-bottom:8px">Save your cards in your connected AI app to add 5/24 status, '
        "anniversary reminders, and card-specific blog highlights.</div>"
        if not data.cards
        else ""
    )
    unsub_html = (
        f'<a href="{_h(unsubscribe_url)}" style="{_LINK}">Unsubscribe</a> from daily digest emails.'
        if unsubscribe_url
        else "Manage your subscription in your connected AI app."
    )
    footer = (
        f'<div style="margin-top:28px;padding-top:16px;border-top:1px solid #e5e7eb;'
        f'color:{_MUTED};font-size:12px">{tip_html}'
        f"You're receiving this because you opted in to the daily Churning digest. {unsub_html}</div>"
    )
    preheader_html = f'<div style="display:none;max-height:0;overflow:hidden;opacity:0">{_h(_preheader(data))}</div>'
    return (
        '<!doctype html><html><body style="margin:0;background:#f3f4f6">'
        + preheader_html
        + f'<div style="max-width:640px;margin:0 auto;padding:24px 16px;font-family:{_FONT};font-size:14px;'
        'line-height:1.45;color:#111827"><div style="background:#fff;border-radius:8px;padding:24px">'
        f'<h1 style="font-size:20px;margin:0">Churning digest</h1>'
        f'<div style="color:{_MUTED}">{_h(today.strftime("%a %b %d, %Y"))}</div>'
        f'<div style="margin-top:8px;color:{_MUTED}">New in the last {window_hours}h: '
        f"{data.new_reddit} Reddit items, {data.new_articles} blog articles</div>"
        + portfolio_html
        + _section("Amex No Lifetime Language links (Doctor of Credit)", nll_html)
        + promo_html
        + _section(
            f"r/churning (yesterday's threads) and r/awardtravel (last {window_hours}h), most active first", focus
        )
        + _section(f"Top data points (comments, last {window_hours}h)", points)
        + _section(f"Top Reddit posts (last {window_hours}h)", posts)
        + _section(blog_heading, articles)
        + footer
        + "</div></div></body></html>"
    )


def _valid_token(raw: object) -> str | None:
    if not isinstance(raw, str):
        return None
    token = raw.strip()
    if not token or len(token) > 256:
        return None
    return token


async def handle_unsubscribe(request: Request) -> Response:
    """Confirm (GET) or apply (POST) a one-click email unsubscribe token."""
    db = _database_backend()
    if request.method == "GET":
        token = _valid_token(request.query_params.get("token"))
        if not token:
            return _page(
                "Unsubscribe",
                "This unsubscribe link is invalid. You can manage your subscription in your connected AI app.",
                400,
            )
        try:
            with pooled_connection(db, read_only=True) as conn:
                row = conn.execute(
                    "SELECT 1 FROM public_mcp_auth.digest_tokens WHERE token_hash = %s AND expires_at > now()",
                    (_hash(token),),
                ).fetchone()
        except psycopg.Error:
            return _page("Unsubscribe", "Subscription service is temporarily unavailable. Please try again later.", 503)
        if not row:
            return _page(
                "Unsubscribe",
                "This unsubscribe link has expired or was already used. You can manage your subscription in your "
                "connected AI app.",
                400,
            )
        return _page(
            "Unsubscribe from daily Churning digest",
            "Click below to stop receiving daily Churning digest emails.",
            200,
            form_token=token,
        )

    token = _valid_token(request.query_params.get("token"))
    if not token:
        try:
            form = await request.form()
            token = _valid_token(form.get("token"))
        except Exception:
            token = None
    if not token:
        return _page(
            "Unsubscribe",
            "This unsubscribe link is invalid. You can manage your subscription in your connected AI app.",
            400,
        )
    try:
        with pooled_connection(db, read_only=False) as conn:
            row = conn.execute(
                "DELETE FROM public_mcp_auth.digest_tokens "
                "WHERE token_hash = %s AND expires_at > now() RETURNING owner",
                (_hash(token),),
            ).fetchone()
            if not row:
                return _page(
                    "Unsubscribe",
                    "This unsubscribe link has expired or was already used. You can manage your subscription in your "
                    "connected AI app.",
                    400,
                )
            conn.execute(
                "UPDATE public_mcp_auth.users SET digest_enabled = false WHERE owner = %s",
                (row["owner"],),
            )
            conn.execute(
                "DELETE FROM public_mcp_auth.digest_tokens WHERE owner = %s",
                (row["owner"],),
            )
    except psycopg.Error:
        return _page("Unsubscribe", "Subscription service is temporarily unavailable. Please try again later.", 503)
    return _page(
        "Unsubscribed",
        "You have been unsubscribed from daily Churning digest emails. You can re-enable them anytime in your "
        "connected AI app.",
        200,
    )


def unsubscribe_route() -> Route:
    return Route(UNSUBSCRIBE_PATH, endpoint=handle_unsubscribe, methods=["GET", "POST"])


def _load_cards_by_owner(conn: psycopg.Connection, owners: list[str]) -> dict[str, list[dict[str, Any]]]:
    by_owner: dict[str, list[dict[str, Any]]] = {o: [] for o in owners}
    if not owners:
        return by_owner
    rows = conn.execute(
        "SELECT owner, issuer, product, opened_on, closed_on, annual_fee, counts_toward_524 "
        "FROM cards WHERE owner = ANY(%s)",
        (owners,),
    ).fetchall()
    for row in rows:
        by_owner.setdefault(row["owner"], []).append(row)
    return by_owner


def _load_sent_by_owner(conn: psycopg.Connection, owners: list[str], candidate_urls: list[str]) -> dict[str, set[str]]:
    by_owner: dict[str, set[str]] = {o: set() for o in owners}
    if not owners or not candidate_urls:
        return by_owner
    rows = conn.execute(
        "SELECT owner, url FROM public_mcp_auth.digest_sent WHERE owner = ANY(%s) AND url = ANY(%s)",
        (owners, candidate_urls),
    ).fetchall()
    for row in rows:
        by_owner.setdefault(row["owner"], set()).add(row["url"])
    return by_owner


def _build_message(
    smtp_cfg: SmtpSettings,
    recipient: str,
    subject: str,
    text_body: str,
    html_body: str,
    unsubscribe_url: str,
) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = smtp_cfg.sender
    msg["To"] = recipient
    msg["List-Unsubscribe"] = f"<{unsubscribe_url}>"
    msg["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")
    return msg


def _purge_expired_unsubscribe_tokens(conn: Any) -> None:
    conn.execute("DELETE FROM public_mcp_auth.digest_tokens WHERE expires_at < now()")


def _prune_sent_urls(conn: Any, hours: int) -> None:
    """Drop dedupe rows older than the retention period, never inside the window this run looks up."""
    keep_hours = max(SENT_RETENTION_DAYS * 24, hours)
    conn.execute(
        "DELETE FROM public_mcp_auth.digest_sent WHERE sent_at < now() - make_interval(hours => %s)",
        (keep_hours,),
    )


@contextmanager
def _write_conn(conn: Any) -> Iterator[Any]:
    """Use the caller's connection if given, otherwise borrow a pooled read-write one."""
    if conn is not None:
        yield conn
    else:
        with pooled_connection(_database_backend(), read_only=False) as write_conn:
            yield write_conn


def _issue_unsubscribe_token(owner: str, *, conn: Any = None) -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    token_hash = _hash(token)
    sql = (
        "INSERT INTO public_mcp_auth.digest_tokens (token_hash, owner, expires_at) "
        "VALUES (%s, %s, now() + make_interval(days => %s))"
    )
    params = (token_hash, owner, UNSUBSCRIBE_TTL_DAYS)
    with _write_conn(conn) as c:
        c.execute(sql, params)
    return token, token_hash


def _revoke_unsubscribe_token(token_hash: str, *, conn: Any = None) -> None:
    sql = "DELETE FROM public_mcp_auth.digest_tokens WHERE token_hash = %s"
    with _write_conn(conn) as c:
        c.execute(sql, (token_hash,))


def _record_sent(owner: str, urls: list[str], *, conn: Any = None) -> None:
    if not urls:
        return
    sql = "INSERT INTO public_mcp_auth.digest_sent (owner, url) VALUES (%s, %s) ON CONFLICT DO NOTHING"
    rows = [(owner, u) for u in urls]
    with _write_conn(conn) as c:
        c.cursor().executemany(sql, rows)


def send_digests(
    smtp_cfg: SmtpSettings,
    funnel_host: str,
    *,
    hours: int = WINDOW_HOURS,
    today: date | None = None,
    smtp_factory=smtplib.SMTP,
) -> tuple[int, int]:
    """Send personalized (or generic) digests to all active subscribed users. Returns `(sent, failed)`."""
    day = today or date.today()
    db = _database_backend()
    with pooled_connection(db, read_only=True) as conn:
        subscribers = conn.execute(
            "SELECT owner, email FROM public_mcp_auth.users "
            "WHERE digest_enabled AND disabled_at IS NULL AND email IS NOT NULL ORDER BY created_at"
        ).fetchall()
        if not subscribers:
            return 0, 0
        pool = collect_pool(conn, hours=hours, today=day)
        owners = [s["owner"] for s in subscribers]
        cards_by_owner = _load_cards_by_owner(conn, owners)
        sent_by_owner = _load_sent_by_owner(conn, owners, pool.all_urls())

    sent = 0
    failed = 0
    with contextlib.ExitStack() as stack:
        try:
            smtp = stack.enter_context(smtp_factory(smtp_cfg.host, smtp_cfg.port, timeout=30))
            smtp.starttls()
            smtp.login(smtp_cfg.user, smtp_cfg.password)
        except (smtplib.SMTPException, OSError) as err:
            # Nothing was sent: count every subscriber as failed so the run exits non-zero and alerts.
            # Only the error type is printed; SMTP replies can echo the account name.
            print(f"Could not connect to the mail server: {type(err).__name__}", file=sys.stderr)
            return 0, len(subscribers)
        with pooled_connection(db, read_only=False) as write_conn:
            _purge_expired_unsubscribe_tokens(write_conn)
            _prune_sent_urls(write_conn, hours)
            commit_if_supported(write_conn)
            for idx, sub in enumerate(subscribers, 1):
                owner = sub["owner"]
                data = build_for_owner(pool, cards_by_owner.get(owner, []), sent_by_owner.get(owner, set()))
                token, token_hash = _issue_unsubscribe_token(owner, conn=write_conn)
                commit_if_supported(write_conn)
                unsub_url = f"https://{funnel_host}{UNSUBSCRIBE_PATH}?token={token}"
                subject, text_body = render_digest(data, day, window_hours=hours, unsubscribe_url=unsub_url)
                html_body = render_digest_html(data, day, window_hours=hours, unsubscribe_url=unsub_url)
                msg = _build_message(smtp_cfg, sub["email"], subject, text_body, html_body, unsub_url)
                try:
                    smtp.send_message(msg)
                except (smtplib.SMTPException, OSError) as err:
                    failed += 1
                    _revoke_unsubscribe_token(token_hash, conn=write_conn)
                    commit_if_supported(write_conn)
                    print(f"Failed to send digest #{idx}: {type(err).__name__}", file=sys.stderr)
                    continue
                _record_sent(owner, data.sent_urls(), conn=write_conn)
                commit_if_supported(write_conn)
                sent += 1
    return sent, failed


def preview_digest(
    *, email: str | None = None, hours: int = WINDOW_HOURS, today: date | None = None
) -> tuple[str, str]:
    """Render a digest preview to `(subject, body)` without sending email or recording sent URLs."""
    day = today or date.today()
    db = _database_backend()
    with pooled_connection(db, read_only=True) as conn:
        pool = collect_pool(conn, hours=hours, today=day)
        cards: list[dict[str, Any]] = []
        sent_urls: set[str] = set()
        if email:
            row = conn.execute(
                "SELECT owner FROM public_mcp_auth.users WHERE lower(email) = lower(%s) AND disabled_at IS NULL",
                (email.strip(),),
            ).fetchone()
            if not row:
                raise ValueError("No active signed-in user matches that email.")
            owner = row["owner"]
            cards = _load_cards_by_owner(conn, [owner]).get(owner, [])
            sent_urls = _load_sent_by_owner(conn, [owner], pool.all_urls()).get(owner, set())
    data = build_for_owner(pool, cards, sent_urls)
    return render_digest(data, day, window_hours=hours)


def main(argv: list[str] | None = None) -> int:
    load_dotenv(Path.cwd() / ".env")
    parser = argparse.ArgumentParser(prog="public-mcp-digest", description=__doc__)
    parser.add_argument("--send", action="store_true", help="Email all subscribed users and record sent URLs.")
    parser.add_argument("--hours", type=int, default=WINDOW_HOURS, help="Look back this many hours (default: 36).")
    parser.add_argument("--email", help="Preview using a specific active user's portfolio (ignored with --send).")
    args = parser.parse_args(argv)
    if args.hours < 1:
        parser.error("--hours must be positive.")

    sys.stdout.reconfigure(line_buffering=True, encoding="utf-8", errors="replace")
    if not args.send:
        try:
            subject, body = preview_digest(email=args.email, hours=args.hours)
        except ValueError as err:
            print(str(err), file=sys.stderr)
            return 2
        print(f"Subject: {subject}\n\n{body}")
        return 0

    funnel_host = os.environ.get("FUNNEL_HOST", "").strip()
    if not _HOST_RE.fullmatch(funnel_host):
        print("FUNNEL_HOST must be set to a valid hostname for unsubscribe links.", file=sys.stderr)
        return 2
    try:
        smtp_cfg = SmtpSettings.from_env()
    except ValueError as err:
        print(str(err), file=sys.stderr)
        return 2
    if smtp_cfg is None:
        print("SMTP is not configured: set SMTP_USER and SMTP_PASSWORD in .env.", file=sys.stderr)
        return 2

    sent, failed = send_digests(smtp_cfg, funnel_host, hours=args.hours)
    if sent == 0 and failed == 0:
        print("No active digest subscribers.")
        return 0
    print(f"Sent {sent} digest(s)" + (f", {failed} failed" if failed else ""))
    if failed:
        metrics.publish_digest_failures(failed)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
