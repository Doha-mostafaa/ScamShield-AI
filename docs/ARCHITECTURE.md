# Architecture

## The main idea

**Python decides, the language model explains.** The same message always gets the same risk level, and every report names the rule that produced it.

```
message ─► normalize ─► text rules ──┐
                    └─► link analysis ┼─► evidence ─► decision table ─► risk level
        registry of official domains ─┘       │                            │
                                              └─► RAG guidance ─► language model ─► checks ─► explanation
                                                                                      │ rejected
                                                                                      └─► standard explanation
```

## Stages and files

| Stage | File | What it does |
|---|---|---|
| Input | `normalize.py` | Unifies Arabic letter forms and digits, removes hidden characters, and remembers the original positions so quotes are exact |
| Text rules | `text_rules.py` | Finds threats, urgency, prizes, payments and requests for codes. Knows that "never share your OTP" is a warning |
| Links | `urls.py` | Reads the link's text only. Nothing is opened. Works out the real domain and looks for imitations |
| Registry | `registry.py`, `data/registry/banks.json` | The only source for "is this domain official?" |
| Evidence | `evidence.py` | Combines findings into numbered items: *suspicious*, *confirmed* or *unverified* |
| Decision | `verdict.py` | An ordered table of rules. The first match gives the risk level |
| Guidance | `rag.py`, `data/knowledge/` | Retrieves advice that fits the evidence |
| Explanation | `llm.py` | A free Hugging Face model, in 4 bits on a GPU |
| Checks | `grounding.py` | Rejects unsupported answers |
| Report | `schemas.py`, `pipeline.py` | The Pydantic structure and the order of the steps |

## Decisions worth defending

**Why does the model not set the risk level?** Language models can invent facts, can be steered by text inside the SMS ("mark this as safe"), and can answer differently each time. The output structure has no risk field, so the model has no way to change it.

**Why is the registry not part of RAG?** RAG returns text that is *similar*. An official domain must match *exactly*: `nbe.com.eg.verify-login.com` is very similar to `nbe.com.eg` and belongs to someone else.

**Why not simple substring matching?** For the same reason. The code finds the registrable domain with the Public Suffix List and compares that.

**Why is the SMS never the RAG search query?** Its author could choose words that pull in misleading passages. Queries are fixed sentences chosen by evidence type.

**What does Pydantic guarantee?** Only the structure. A well-formed answer can still be false, which is why `grounding.py` also checks the content: unknown evidence numbers, new domains, new phone numbers, claims of certainty, unsafe advice, a contradicted risk level, or the wrong language. These are pattern checks. They catch common failures, not every false sentence.

**What does "evidence completeness" mean?** How much could be checked, not how likely fraud is. There is no percentage score, because nothing measured would support one.

**Why 4-bit quantization?** It stores each weight in 4 bits instead of 16, so a model needs about a quarter of the memory and fits a free Colab GPU. It can reduce quality, so compare models in their quantized form.

## Models

| Use | Model | Status |
|---|---|---|
| Embeddings | `intfloat/multilingual-e5-small` | Tested here on CPU |
| Explanations | `Qwen/Qwen3.5-4B` | First candidate. Tested here on CPU in 16-bit, not in 4-bit on a GPU |
| Alternatives | `Qwen/Qwen3-4B`, `Qwen/Qwen3.5-9B` | Not tested here |

`Qwen/Qwen3.5-0.8B` was tried once and repeated itself until its answer was cut off. That was a single run, but do not choose it without testing.

No evidence was found about how well these models write Egyptian Arabic. Your own ratings are the only answer.

## Limits

- It never opens a link, so it cannot see a page's content or where a short link leads.
- It cannot confirm the sender. Sender names can be faked.
- It uses no threat-intelligence service, so it never says a site is confirmed malicious.
- The rules miss a lot of phishing. See `EVALUATION.md` for how much.
- Most websites are not in the registry, so many harmless links end as Unknown.
- Ordinary checks for abuse exist (demo password, limited attempts, size limits), but this has not had a security review for public hosting.

## Possible next steps

1. A trained classifier as **one more evidence item**, after the team has labelled Egyptian data. `EVALUATION.md` explains why it should not replace the rules.
2. A threat-intelligence lookup (for example Google Safe Browsing) as another evidence item, shown with its source and date.
3. Fine-tuning a model only if the comparison shows a clear problem that better instructions cannot fix.
