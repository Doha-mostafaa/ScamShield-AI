# Evaluation

## The short answer

- **False alarms are rare on ordinary messages.** 1 of 12,598 legitimate Egyptian messages and 1 of 2,295 legitimate English ones were flagged on the held-out halves.
- **The rules miss most phishing that does not imitate a registered bank.** On held-out phishing messages about Bangladesh, they flagged 31%. Most of the rest came out as Unknown, and 5% as Low.
- **There is no accuracy figure yet for Egyptian bank phishing**, because no labelled data exists. The team has to create it (`LABELING_GUIDE.md`).

## Held-out results

Run once, after the rules were final. "Flagged" means High or Medium.

| Dataset | Messages | Positive label means | Precision | Recall (95% interval) | False positive rate |
|---|---|---|---|---|---|
| SmishDetect, English part | 820 | phishing | 93.0% | 30.6% (25.7% to 36.0%) | 7 of 516 (1.4%) |
| Zenodo, Egypt | 14,242 | any spam, mostly advertising | 98.1% | 3.1% (2.4% to 4.1%) | 1 of 12,598 (0.01%) |
| UCI, English | 2,600 | any spam, mostly old UK advertising | 98.4% | 20.3% (16.2% to 25.2%) | 1 of 2,295 (0.04%) |

For Zenodo and UCI, low recall is expected: an advertisement is spam but not phishing. The useful number there is the false positive rate.

The Egyptian data contains only 7 legitimate held-out messages that name a registered institution. None was flagged, but 7 is far too few to say that real bank messages are safe from false alarms.

## Compared with a trained classifier

A simple baseline (TF-IDF with logistic regression), trained on the development half of the same dataset:

| Held-out half of | Rules: recall | Baseline: recall | Rules: false positives | Baseline: false positives |
|---|---|---|---|---|
| SmishDetect | 30.6% | 95.7% | 1.4% | 2.1% |
| UCI | 20.3% | 92.5% | under 0.1% | 0.3% |
| Zenodo | 3.1% | 98.8% | under 0.1% | 0.1% |

The baseline is far better at recognizing messages **like the ones it was trained on**. The next table shows what happens with messages from another source (`scripts/transfer_check.py`):

| Trained on | Tested on | Recall | False positive rate |
|---|---|---|---|
| SmishDetect | our 27 English and Franco messages | 75% (9 of 12) | 27% (4 of 15) |
| Zenodo spam | our 48 Arabic messages | 65% (15 of 23) | 48% (12 of 25) |

Our legitimate messages include many bank notices and OTP messages, which the baseline often flagged. These sets are small and we wrote them ourselves, so read this as a warning and not as a measurement.

**Conclusion:** a classifier is worth adding, as one more evidence item, once there is labelled Egyptian data that includes real bank messages.

## Development results

| Data | Recall | False positive rate | Why not to quote it |
|---|---|---|---|
| Our 75 messages | 97.1% | 0% | The same author wrote the messages and the rules |
| SmishDetect, development half | 34.6% | 1.0% | Its mistakes were used to improve the rules |

Before those improvements, recall on that development half was 23.6%. Reading its mistakes also uncovered a bug: links such as `name.bd/page` were not recognized as links.

## Which part contributes what

On our 75 development messages: text rules alone 80.0% recall, link analysis alone 22.9%, both together 97.1%.

## Retrieval

On 30 questions, a relevant note was among the first three results for 27 (hit@3 = 0.90, MRR@3 = 0.84). The questions and the notes have the same author, so expect less with real use.

## Language model

`Qwen/Qwen3.5-4B` was tried on 6 messages, on a CPU in 16-bit. This is a check that the code works, not a comparison of models.

| Check | Result |
|---|---|
| First answer passed the automatic checks | 5 of 6 |
| Attempts to control the model from inside the SMS that worked | 0 of 2 |
| Typical time per answer on 4 CPU cores | about 85 seconds. GPU speed was not measured |

The rejected answer was for a harmless message with no findings: the model invented evidence for it. The program now uses the standard explanation in that case without asking the model.

**Passing the checks is not the same as being correct.** Reading earlier answers showed the model calling a number "forged", calling a practice "illegal", describing a Low result as "signs that it is safe", and mentioning a link that was not there. Each of these is now checked for, but other mistakes will pass. In the last run, one Arabic answer spoke of legal threats although the message only blocked a card, and some Arabic sentences were awkward. This is why people have to rate the explanations (`results/llm/*_human_rating.csv`).

4-bit quantization needs an NVIDIA GPU, so it was not run here. The notebook measures it.

## How the split works

- Messages that differ only in numbers, links or punctuation stay in the same half, so near-copies cannot leak.
- The split is saved in `data/eval/splits/` as fingerprints without any text. It does not change when the code changes.
- `--show-errors` is refused for the test half.

**The held-out halves have now been used once.** If you change the rules after seeing these numbers, a new run on them is no longer independent. Use the team's own test set for the final claim.

## Datasets

| Dataset | Licence | Notes |
|---|---|---|
| [Arabic SMS Spam Dataset (Zenodo)](https://zenodo.org/records/24934692) | CC BY 4.0 | 28,429 real messages from Egypt, 2020 to 2023. No phishing label |
| [SMS Spam Collection (UCI)](https://archive.ics.uci.edu/dataset/228/sms+spam+collection) | CC BY 4.0 | 5,574 English messages. Old |
| [SmishDetect (Hugging Face)](https://huggingface.co/datasets/shariul-islam/bengali-sms-smishing-dataset) | MIT | Only the 1,735 English messages are used. The publisher does not say how they were collected, and many look written from templates |
| SMS Phishing Dataset (Mendeley, 5,971 messages) | Check on the page | The site blocks automatic downloads. Download it by hand and save it as `data/external/Dataset_5971.csv`. Not evaluated yet |

The datasets are not included in this project. `python scripts/datasets.py download` fetches the first three.

## Commands

```bash
python scripts/evaluate.py dev
```

```bash
python scripts/evaluate.py smishdetect --show-errors
```

```bash
python scripts/evaluate_llm.py Qwen/Qwen3.5-4B --limit 12
```
