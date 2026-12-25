# Confirming the official domains

`data/registry/banks.json` decides which domains count as official. A wrong entry would make the system trust the wrong site, so a person must confirm each one.

Every entry was found through a web search on 2026-12-23 and is marked `provisional`. While an entry is provisional, reports that rely on it show a lower evidence completeness.

## How to confirm one entry

Two team members do this separately:

1. Find the domain **without** using our file or a search advert. Good sources: the back of a bank card, a paper statement, the app's page in the official app store, or the Central Bank of Egypt's list of banks.
2. Type the address yourself. Check that it is the same registrable domain as in the file.
3. Check the hotline on the same page.
4. If both people agree, change the entry:

```json
{
  "domain": "nbe.com.eg",
  "source_url": "the page where you confirmed it",
  "found_on": "2026-12-23",
  "status": "verified",
  "verified_by": "initials of both people",
  "last_verified": "2027-01-10"
}
```

5. Run `python -m pytest`. The file is not accepted if `verified_by` or `last_verified` is missing.

## Rules

- Write the registrable domain only: `nbe.com.eg`, not `www.nbe.com.eg`.
- One domain can belong to one institution only.
- Do not add a domain because a language model suggested it.
- Check everything again before the final presentation. Banks change domains.

## Other fields

- `aliases`: names people use for the bank in messages.
- `brand_tokens`: short names to look for inside other domains, such as `cib` in `cib-eg.support`.
