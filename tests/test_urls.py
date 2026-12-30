import pytest

from scamshield.schemas import DomainStatus
from scamshield.urls import analyze_url, defang, find_urls, parse_url


@pytest.mark.parametrize(
    "url",
    ["https://www.nbe.com.eg/x", "NBE.COM.EG", "https://cibeg.com.", "http://ib.qnb.com.eg:443/login", "hxxps://qnb[.]com[.]eg"],
)
def test_official_domains(url, registry):
    assert analyze_url(url, registry).status is DomainStatus.OFFICIAL


@pytest.mark.parametrize(
    "url, real_domain",
    [
        ("https://nbe.com.eg.verify-login.com/a", "verify-login.com"),
        ("https://secure.nbe.com.eg.co/", "eg.co"),
        ("https://nbe.com.eg@evil.com/", "evil.com"),
        ("https://evil.com\\@nbe.com.eg", "evil.com"),
        ("https://evil.com/nbe.com.eg", "evil.com"),
        ("https://evil.com/?u=https://nbe.com.eg", "evil.com"),
        ("https://evil.com#@nbe.com.eg", "evil.com"),
        ("https://notnbe.com.eg", "notnbe.com.eg"),
        ("https://nbe-egypt.ngrok-free.app", "nbe-egypt.ngrok-free.app"),
        ("https://n\u200bbe.com.eg.evil.com", "evil.com"),
    ],
)
def test_official_name_elsewhere_in_the_link_is_not_official(url, real_domain, registry):
    result = analyze_url(url, registry)
    assert result.status is DomainStatus.NOT_IN_REGISTRY
    assert result.registrable_domain == real_domain


@pytest.mark.parametrize(
    "url, flag, official",
    [
        ("nbe.com.eg.verify-login.com", "OFFICIAL_DOMAIN_EMBEDDED", "nbe.com.eg"),
        ("cibeg.net", "SAME_NAME_OTHER_ENDING", "cibeg.com"),
        ("c1beg.com", "LOOKALIKE_CHARACTERS", "cibeg.com"),
        ("\u0441ibeg.com", "LOOKALIKE_CHARACTERS", "cibeg.com"),
        ("banquemisr-verify.com", "BRAND_NAME_IN_DOMAIN", "banquemisr.com"),
        ("securecib.com", "BRAND_NAME_IN_DOMAIN", "cibeg.com"),
        ("بنك-مصر.com", "BRAND_NAME_IN_DOMAIN", "banquemisr.com"),
        ("alexbnk.com", "SIMILAR_SPELLING", "alexbank.com"),
    ],
)
def test_lookalikes(url, flag, official, registry):
    result = analyze_url(url, registry)
    assert flag in result.flags
    assert result.lookalike_of == official


@pytest.mark.parametrize("url", ["google.com", "nbeauty.com", "noon.com", "egypt.travel", "cairo24.com", "https://en.wikipedia.org/wiki/Bank"])
def test_ordinary_domains_are_not_lookalikes(url, registry):
    result = analyze_url(url, registry)
    assert result.status is DomainStatus.NOT_IN_REGISTRY
    assert result.lookalike_of == ""


@pytest.mark.parametrize("url", ["http://192.168.1.1/x", "http://3232235777/", "http://0xC0A80101/", "http://[::1]/"])
def test_ip_addresses(url, registry):
    assert analyze_url(url, registry).status is DomainStatus.IP_ADDRESS


@pytest.mark.parametrize("url", ["https://", "http://[bad", "ftp://x.com", "javascript://x.com/%0aalert(1)", "http://a..b", "x", "http://x.com:99999"])
def test_unreadable_links_do_not_crash(url, registry):
    assert analyze_url(url, registry).status is DomainStatus.UNPARSEABLE


def test_shortener(registry):
    assert analyze_url("https://bit.ly/3x", registry).status is DomainStatus.SHORTENER


@pytest.mark.parametrize(
    "message, expected",
    [
        ("ادخل على https://a-b.com/x?y=1، شكرا", ["https://a-b.com/x?y=1"]),
        ("الرابطhttps://nbe.com.egاضغط", ["https://nbe.com.eg"]),
        ("go to evil-site.xyz now.", ["evil-site.xyz"]),
        ("visit (www.cibeg.com).", ["www.cibeg.com"]),
        ("evil[.]com and hxxp://x[.]net/a", ["evil.com", "hxxp://x.net/a"]),
        ("mail me at a.b@cibeg.com", []),
        ("ok.so see you at 7.30, thanks.Me", []),
        ("تم خصم 1.250 جنيه", []),
        ("ev\u200bil.com/login", ["evil.com/login"]),
    ],
)
def test_find_urls(message, expected):
    assert [raw for raw, _, _ in find_urls(message)] == expected


def test_link_position_points_into_the_original_message():
    message = "افتح\u200b ev\u200bil.com/login الآن"
    [(_, start, end)] = find_urls(message)
    assert message[start:end] == "ev\u200bil.com/login"


def test_defang():
    assert defang("https://evil.com/a") == "hxxps://evil[.]com/a"


def test_very_long_input_is_fast():
    import time

    begin = time.perf_counter()
    find_urls("a." * 1000)
    find_urls("http://" + "a-" * 990)
    parse_url("http://" + "a" * 1900 + ".com")
    assert time.perf_counter() - begin < 2


def test_names_registered_under_a_wildcard_suffix_are_links():
    found = find_urls("Pay the fine: tax-audit.bd/urgent now")
    assert [raw for raw, *_ in found] == ["tax-audit.bd/urgent"]
    url = parse_url("tax-audit.bd/urgent")
    assert url.ok and url.registrable == "tax-audit.bd"
