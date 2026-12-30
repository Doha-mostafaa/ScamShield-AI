"""URL extraction and analysis.

Nothing in this module opens a URL or uses the network. It only reads the text of the link.
"""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass, field
from urllib.parse import unquote, urlsplit

import idna
import tldextract
from rapidfuzz.distance import OSA

from .normalize import Folded, fold, script_of, strip_hidden
from .registry import Institution, Registry
from .schemas import DomainStatus, URLAnalysis

# suffix_list_urls=() makes tldextract use its bundled Public Suffix List: no network.
# Private suffixes are on, so "evil.web.app" is treated as its own site, not as "web.app".
_extract = tldextract.TLDExtract(suffix_list_urls=(), include_psl_private_domains=True)
_extract_icann = tldextract.TLDExtract(suffix_list_urls=(), include_psl_private_domains=False)

# Services whose purpose is to hide the destination.
SHORTENERS = frozenset(
    "bit.ly bitly.com tinyurl.com t.co goo.gl ow.ly is.gd v.gd buff.ly rebrand.ly cutt.ly "
    "shorturl.at rb.gy t.ly tiny.cc s.id shorter.me lnkd.in soo.gd bl.ink short.io qr.ae".split()
)

# A bare "word.word" is accepted as a link only with these endings. Without this limit,
# missing spaces after a full stop ("ok.so", "it.is") would be read as links.
_COMMON_BARE_SUFFIXES = frozenset(
    "com net org info biz online site website store shop app link click live club vip xyz top "
    "icu co io me ly cc tk ml ga cf gq ru cn eg com.eg org.eg gov.eg edu.eg net.eg co.uk uk "
    "sa com.sa ae support help cloud page dev tech bank finance pro win gd gl".split()
)

SENSITIVE_WORDS = frozenset(
    "login signin logon verify verification secure security update account confirm otp pin "
    "password wallet unlock activate reactivate suspended kyc auth customer online egypt eg "
    "bank card cards service support help".split()
)
# Words that show the page is about accounts. "egypt" or "bank" alone does not.
_ACTION_WORDS = SENSITIVE_WORDS - set("online egypt eg bank card cards service support help customer".split())

_CONFUSABLES = str.maketrans(
    # Cyrillic and Greek letters that look like Latin ones, then digits used as letters
    "авеорсухікмтнбіјѕԁɡⅼαορνικτυ" + "013457",
    "abeopcyxikmthbijsdglaopvikty" + "oleast",
)

_HOST_CHARS = r"[^\s/?#<>\"'،؛؟!()\[\]{}|,;«»]"
_PATH_CHARS = r"[A-Za-z0-9\-._~:/?#@!$&'()*+,;=%\\]"
_WITH_SCHEME = re.compile(rf"(?:h(?:tt|xx)ps?:[/\\]{{2}}){_HOST_CHARS}+(?:[/?#\\]{_PATH_CHARS}*)?", re.I)
_BARE = re.compile(
    rf"(?<![\w@.\-/])(?:www\.)?(?:[^\W_](?:[\w\-]*[^\W_])?\.)+[^\W\d_]{{2,}}(?::\d{{2,5}})?(?:[/?#]{_PATH_CHARS}*)?(?![\w@])",
    re.I,
)
_BARE_IP = re.compile(rf"(?<![\w@.\-/])(?:\d{{1,3}}\.){{3}}\d{{1,3}}(?::\d{{2,5}})?/{_PATH_CHARS}*")
_TRAILING = ".,;:!?'\")]}>*…"


@dataclass
class ParsedURL:
    raw: str
    ok: bool
    host: str = ""  # Unicode form, for people
    ascii_host: str = ""  # punycode form, for comparison
    registrable: str = ""
    label: str = ""  # registrable domain without its suffix, e.g. "nbe"
    subdomain: str = ""
    path: str = ""
    userinfo: str = ""
    port: int | None = None
    is_ip: bool = False
    free_hosting: bool = False
    flags: list[str] = field(default_factory=list)


_DEFANGED_DOT = re.compile(r"\[\.\]|\(\.\)|\[dot\]", re.I)


def _undo_defang(text: str) -> str:
    """'hxxps://evil[.]com' -> 'https://evil.com' (same link, written so nobody clicks it)."""
    return _DEFANGED_DOT.sub(".", re.sub(r"^hxxp", "http", text, flags=re.I))


def _searchable(message: str) -> Folded:
    """Message without hidden characters and with '[.]' written as '.', offsets kept."""
    clean = strip_hidden(message)
    out, index, pos = [], [], 0
    for m in _DEFANGED_DOT.finditer(clean.text):
        out.append(clean.text[pos : m.start()] + ".")
        index.extend(clean.index[pos : m.start() + 1])
        pos = m.end()
    out.append(clean.text[pos:])
    index.extend(clean.index[pos:])
    return Folded("".join(out), tuple(index))


def find_urls(message: str) -> list[tuple[str, int, int]]:
    """Links in the message as (text, start, end), with offsets in the original message."""
    clean = _searchable(message)
    text = clean.text
    taken: list[tuple[int, int]] = []

    def add(start: int, end: int) -> None:
        while end > start and text[end - 1] in _TRAILING:
            end -= 1
        if end - start >= 4 and not any(start < e and end > s for s, e in taken):
            taken.append((start, end))

    for m in _WITH_SCHEME.finditer(text):
        add(m.start(), _trim_glued_arabic(text, m.start(), m.end()))
    for m in _BARE_IP.finditer(text):
        add(m.start(), m.end())
    for m in _BARE.finditer(text):
        end = _trim_glued_arabic(text, m.start(), m.end())
        if _bare_is_link(text[m.start() : end]):
            add(m.start(), end)
    return [(text[s:e], *clean.original_span(s, e)) for s, e in sorted(taken)]


def _trim_glued_arabic(text: str, start: int, end: int) -> int:
    """'nbe.com.egاضغط' -> stop before the Arabic word stuck to a Latin link."""
    chunk = text[start:end]
    body = re.sub(r"^h(?:tt|xx)ps?:[/\\]{2}", "", chunk, flags=re.I)
    if not body or script_of(body[0]) != "LATIN":
        return end
    for i, ch in enumerate(chunk):
        if script_of(ch) == "ARABIC":
            return start + i
    return end


def _bare_is_link(candidate: str) -> bool:
    host = re.split(r"[/?#:]", candidate, maxsplit=1)[0]
    parts = _extract_icann(host)
    if not parts.suffix:
        return False
    if not parts.domain:
        # Some countries (.bd, .ck) register names directly under a wildcard suffix.
        return "." in parts.suffix and "/" in candidate
    if candidate.lower().startswith("www.") or "/" in candidate:
        return True
    # "Thanks.Me" is a missing space, not a link: the ending is capitalised but the start is not all caps
    if host.split(".")[-1][:1].isupper() and not host.isupper():
        return False
    return parts.suffix.lower() in _COMMON_BARE_SUFFIXES and len(parts.domain) >= 3


def _as_ip(host: str) -> str:
    """Dotted, decimal ("3232235777") or hex ("0xC0A80101") IP address, or ''."""
    try:
        return str(ipaddress.ip_address(host.strip("[]")))
    except ValueError:
        pass
    if re.fullmatch(r"\d{8,10}|0x[0-9a-f]{8}", host, re.I):
        value = int(host, 0)
        if value < 2**32:
            return str(ipaddress.ip_address(value))
    return ""


def parse_url(raw: str) -> ParsedURL:
    parsed = ParsedURL(raw=raw, ok=False)
    # Browsers treat "\" as "/", so "evil.com\@nbe.com.eg" goes to evil.com.
    text = _undo_defang(strip_hidden(raw.strip()).text).replace("\\", "/")
    if not re.match(r"^[a-z][a-z0-9+.\-]*://", text, re.I):
        text = "http://" + text
    try:
        parts = urlsplit(text)
        host = parts.hostname or ""
        parsed.port = parts.port
    except ValueError:
        return parsed
    if parts.scheme.lower() not in ("http", "https"):
        return parsed
    host = unquote(host).strip(".").lower()
    parsed.path = "?".join(p for p in (parts.path, parts.query) if p)
    if "@" in parts.netloc:
        parsed.userinfo = parts.netloc.rsplit("@", 1)[0]
        parsed.flags.append("USERINFO_TRICK")
    if parsed.port and parsed.port not in (80, 443):
        parsed.flags.append("UNUSUAL_PORT")
    if not host:
        return parsed

    ip = _as_ip(host)
    if ip:
        parsed.ok = parsed.is_ip = True
        parsed.host = parsed.ascii_host = parsed.registrable = ip
        return parsed

    try:
        parsed.ascii_host = idna.encode(host, uts46=True).decode()
        parsed.host = idna.decode(parsed.ascii_host)
    except (idna.IDNAError, UnicodeError):
        # Names with "_" are not valid IDNA but browsers accept them.
        if not re.fullmatch(r"[a-z0-9_\-]+(\.[a-z0-9_\-]+)+", host):
            return parsed
        parsed.ascii_host = parsed.host = host

    ext = _extract(parsed.host)
    if not ext.suffix or not (ext.domain or "." in ext.suffix):
        return parsed
    parsed.ok = True
    # Without a domain part the host is itself a wildcard suffix, such as "tax-audit.bd".
    parsed.label = ext.domain or ext.suffix.split(".")[0]
    parsed.subdomain = ext.subdomain
    parsed.registrable = f"{ext.domain}.{ext.suffix}" if ext.domain else ext.suffix
    parsed.free_hosting = ext.is_private
    if ext.is_private:
        parsed.flags.append("FREE_HOSTING")
    if parsed.ascii_host != parsed.host and _mixes_scripts(parsed.host):
        parsed.flags.append("MIXED_SCRIPT_DOMAIN")
    if parsed.subdomain.count(".") >= 3:
        parsed.flags.append("MANY_SUBDOMAINS")
    words = set(re.split(r"[^a-z0-9]+", f"{parsed.host} {parsed.path}".lower()))
    if words & _ACTION_WORDS:
        parsed.flags.append("ACCOUNT_WORDS_IN_URL")
    return parsed


def _mixes_scripts(host: str) -> bool:
    return any(len({script_of(c) for c in label if c.isalpha()}) > 1 for label in host.split("."))


def _skeleton(label: str) -> str:
    """Collapse characters that look alike: 'n8e' stays, 'c1beg' -> 'clbeg', 'ⅼ' -> 'l'."""
    out = label.lower().translate(_CONFUSABLES)
    return out.replace("rn", "m").replace("vv", "w").replace("i", "l")


def find_lookalike(url: ParsedURL, registry: Registry) -> tuple[str, Institution, str] | None:
    """(flag, institution, official domain) if the host imitates a registered domain.

    A resemblance is a warning sign, never proof.
    """
    if not url.ok or url.is_ip or registry.lookup(url.registrable):
        return None
    host = fold(url.host).text
    label = fold(url.label).text
    host_tokens = set(re.split(r"[.\-_]", host))
    label_tokens = set(re.split(r"[\-_]", label))
    compact = re.sub(r"[\-_]", "", host)
    best: tuple[int, tuple[str, Institution, str]] | None = None

    def offer(rank: int, flag: str, inst: Institution, domain: str) -> None:
        nonlocal best
        if best is None or rank < best[0]:
            best = (rank, (flag, inst, domain))

    for domain, inst in registry.domains():
        official_label = _extract(domain).domain
        # nbe.com.eg.verify-login.com, or nbe.com.eg@evil.com
        if re.search(rf"(?:^|\.){re.escape(domain)}(?:\.|$)", host) or domain in url.userinfo.lower():
            offer(0, "OFFICIAL_DOMAIN_EMBEDDED", inst, domain)
        elif label == official_label:
            offer(1, "SAME_NAME_OTHER_ENDING", inst, domain)
        elif _skeleton(label) == _skeleton(official_label):
            offer(1, "LOOKALIKE_CHARACTERS", inst, domain)
        elif len(official_label) >= 5:
            allowed = 2 if len(official_label) >= 9 else 1
            if min(OSA.distance(t, official_label) for t in label_tokens | {label}) <= allowed:
                offer(3, "SIMILAR_SPELLING", inst, domain)
    for inst in registry.institutions:
        for brand in inst.brand_tokens:
            inside = brand in compact if len(brand) >= 5 else _brand_plus_word(host_tokens, brand)
            if brand in host_tokens or inside:
                offer(2, "BRAND_NAME_IN_DOMAIN", inst, inst.domains[0].domain)
    return best[1] if best else None


def _brand_plus_word(tokens: set[str], brand: str) -> bool:
    """'nbeonline', 'securecib': a short brand glued to a typical phishing word."""
    for token in tokens:
        for rest in (token.removeprefix(brand), token.removesuffix(brand)):
            if rest != token and rest in SENSITIVE_WORDS:
                return True
    return False


def analyze_url(
    raw: str, registry: Registry, start: int | None = None, end: int | None = None
) -> URLAnalysis:
    url = parse_url(raw)
    base = {"raw": raw, "start": start, "end": end}
    if not url.ok:
        return URLAnalysis(**base, status=DomainStatus.UNPARSEABLE, flags=url.flags)
    base |= {"host": url.host, "registrable_domain": url.registrable}
    if url.is_ip:
        return URLAnalysis(**base, status=DomainStatus.IP_ADDRESS, flags=url.flags)

    match = registry.lookup(url.registrable)
    if match:
        inst, record = match
        # The address after "@" is what counts, and it is official here.
        return URLAnalysis(
            **base,
            status=DomainStatus.OFFICIAL,
            official_owner=inst.id,
            registry_provisional=record.status != "verified",
            flags=[f for f in url.flags if f in ("USERINFO_TRICK", "UNUSUAL_PORT")],
        )
    flags = list(url.flags)
    lookalike_of = ""
    look = find_lookalike(url, registry)
    if look:
        flags.insert(0, look[0])
        lookalike_of = look[2]
    icann = _extract_icann(url.host)
    icann_domain = f"{icann.domain}.{icann.suffix}"
    status = (
        DomainStatus.SHORTENER
        if url.registrable in SHORTENERS or icann_domain in SHORTENERS
        else DomainStatus.NOT_IN_REGISTRY
    )
    return URLAnalysis(**base, status=status, flags=flags, lookalike_of=lookalike_of)


def defang(url: str) -> str:
    """Write a link so that it cannot be clicked by accident."""
    out = re.sub(r"^http", "hxxp", url, flags=re.I)
    return out.replace(".", "[.]")
