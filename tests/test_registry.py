import pytest
import tldextract

from scamshield.registry import DomainRecord


def test_entries_are_registrable_domains_with_an_official_source(registry):
    extract = tldextract.TLDExtract(suffix_list_urls=())
    for inst in registry.institutions:
        for record in inst.domains:
            assert extract(record.domain).top_domain_under_public_suffix == record.domain
            source = extract(str(record.source_url)).top_domain_under_public_suffix
            assert registry.lookup(source), f"{record.domain}: the source is not an official site"


def test_verified_needs_a_name_and_a_date():
    with pytest.raises(ValueError):
        DomainRecord(domain="x.com", source_url="https://x.com", found_on="2026-01-01", status="verified")


def test_mentions(registry):
    def names(text):
        from scamshield.normalize import fold

        return {i.id for i, _, _ in registry.find_mentions(fold(text).text)}

    assert names("والبنك الأهلي المصري") == {"nbe"}
    assert names("بنك مصر و CIB") == {"banquemisr", "cib"}
    assert names("cibil war, scribe, بنك مصري قديم") == set()
