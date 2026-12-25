# Building the team's test set

No public dataset we found has Egyptian messages labelled as *phishing*. The Egyptian dataset on Zenodo says only "ham" or "spam", and its spam is mostly advertising. This guide creates the missing test set.

## Labels

| Label | Use it when | Example |
|---|---|---|
| `smishing` | The message tries to trick the reader into giving data, money or access | "حسابك هيتقفل، ابعت الكود" |
| `promotional` | Unwanted or not, it sells a real product or service | A shop's discount message |
| `legitimate` | Personal messages, real bank notices, real OTP messages | "رمز التحقق 482913، لا تشاركه" |
| `unsure` | You cannot tell from the text | Left out of the test set |

Judge the text only. Never open a link or call a number to find out.

## Steps

1. Download the data: `python scripts/datasets.py download`
2. Create the sheets: `python scripts/labeling.py make --count 300`. They appear in `data/external/labeling/`.
3. Two people fill in the `label` column **separately**, without discussing it.
4. Run `python scripts/labeling.py merge`. It prints Cohen's kappa, which is agreement beyond chance (1 is perfect, 0 is guessing). If it is low, the label definitions are unclear: improve them and label again.
5. Decide the disagreements together in `disagreements.csv`, then run `merge` again.
6. Measure: `python scripts/evaluate.py team`

## You also need real phishing messages

The sheets will contain few phishing messages, perhaps none. Collect real ones from family, friends and public warnings, and add them to `data/eval/team_test_set.csv`:

- Ask permission. Remove names, phone numbers of victims, account numbers and codes.
- Also collect **real bank messages**. They are the hardest legitimate messages, because they use the same words as phishing.
- Write down where each message came from.
- Do not use messages written by an AI as test data. They can go in the development set, labelled as such.

## Keep it a test set

After you look at which test messages the system got wrong, it is no longer a fair test. Improve the rules with the development messages, and run the test set at the end.
