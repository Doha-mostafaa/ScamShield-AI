# 🚀 [Tips Hindawi](https://www.tipshindawi.com/) Challenge (June–July) 2026

> 🏆 This repository is my official submission for the [ **Tips Hindawi** ](https://www.tipshindawi.com/) **Challenge (June–July) 2026**.

## 👤 Participant

| Field            | Value                                |
| ---------------- | ------------------------------------ |
| Full Name        | Duha Mostafa Fathy                     |
| Project Name     | ScamShield AI – Explainable SMS & URL Phishing Detection |
| GitHub Username  | [Doha-mostafaa](https://github.com/Doha-mostafaa) |
| Challenge Batch  | June–July 2026                       |
| Training Program | Large Language Models (LLMs) Program |
| Organization     | [**Edrak for Ai**](https://edrak4ai.com/en)                         |

---

# 📖 Project Overview

ScamShield AI is an explainable web application that analyzes suspicious SMS messages and URLs, especially messages that impersonate Egyptian banks and financial institutions. It supports Arabic, Egyptian Arabic, Franco-Arabic, and English.

Instead of simply labeling a message as "scam" or "safe", the system produces an evidence-based security report: a risk level (**High**, **Medium**, **Low**, or **Unknown**), the exact words and links that led to it, what could not be verified, and the recommended next steps.

The core design principle is **"Python decides, the language model explains"**: deterministic Python rules and an official-domain registry decide the risk level, while a local quantized LLM only explains the decision in plain language. This keeps the verdict reproducible and defensible, and prevents the model from inventing evidence or changing the result.

---

# ✨ Features

* Analyze an SMS message and an optional sender name, in Arabic, Egyptian Arabic, Franco-Arabic, or English.
* Arabic/English text normalization that unifies letter forms and digits, removes hidden characters, and preserves the original positions so evidence quotes are exact.
* Rule-based detection of suspicious indicators: account threats, urgency, requests for OTPs/PINs/passwords, verification requests, prize and advance-fee scams, payment requests, call-back requests, and attempts to instruct the AI itself.
* URL extraction and text-only link analysis — suspicious links are never opened.
* Official-domain verification by comparing the real registrable domain against a structured registry of Egyptian institutions (9 institutions, 12 domains), instead of unsafe substring matching.
* Lookalike-domain detection: brand names inside foreign domains, similar spellings, lookalike characters, embedded official domains, IP-address links, and URL shorteners.
* Numbered, traceable evidence items classified as **confirmed**, **suspicious**, or **unverified**.
* A deterministic decision table that outputs the risk level, scam type, evidence-completeness confidence, and the exact rule that produced the verdict — including an explicit **Unknown** result when evidence is insufficient.
* Retrieval-Augmented Generation (RAG) over trusted cybersecurity guidance notes from banks, the FTC, CISA, and similar sources, used only to support the explanation.
* A local LLM explanation layer with Pydantic-validated structured output and grounding checks that reject invented domains, phone numbers, certainty claims, or unsafe advice.
* A built-in template explanation fallback, so the full rule-based system works with no GPU and no AI packages installed.
* A bilingual (Arabic/English) web interface with pages for checking a message, explaining how the system works, browsing the official-domain registry, and viewing evaluation results.
* Privacy-conscious design: submitted messages are analyzed in memory and are never logged or saved.
* Temporary public demo access through ngrok, protected by a demo password.

---

# 🛠️ Technologies Used

* **Programming language:** Python 3.12+
* **Backend / API:** FastAPI, Uvicorn
* **Frontend:** HTML, CSS, JavaScript (no framework, no build step)
* **Text and URL analysis:** regular expressions, tldextract (Public Suffix List), rapidfuzz, idna
* **Structured output:** Pydantic
* **RAG:** LangChain, ChromaDB, `intfloat/multilingual-e5-small` embeddings
* **Local LLM:** Hugging Face Transformers, with `Qwen/Qwen3.5-4B` as the leading candidate model
* **Quantization:** 4-bit NF4 with double quantization via bitsandbytes (when an NVIDIA GPU is available)
* **Demo access:** ngrok (pyngrok), Google Colab notebook for GPU execution
* **Evaluation and testing:** pytest, scikit-learn, pandas

---

# ⚙️ Installation

You need Python 3.12 or newer. No GPU is needed for the core rule-based system.

```bash
python -m venv .venv
```

```bash
source .venv/bin/activate      # Windows: .venv\Scripts\activate
```

```bash
pip install -r requirements.txt
```

```bash
python server.py
```

Then open <http://127.0.0.1:8000>. The full rule-based system works at this point, with standard explanations.

### Optional: add guideline retrieval (RAG)

The AI packages are large (several GB with PyTorch), and the first run downloads the embedding model.

```bash
pip install -r requirements-ai.txt
python scripts/build_index.py --test
```

Restart `server.py`. Reports now include matching advice from banks, the FTC, CISA, and other trusted sources.

### Optional: add the language model

Use the notebook `notebooks/ScamShield_Colab.ipynb` on Google Colab with a free T4 GPU. Upload the notebook to Colab, then upload the project ZIP when the first cell asks for it. It loads the model in 4 bits and shows the reports inside the notebook.

If your own computer has an NVIDIA GPU, the web app can use the model directly:

```bash
SCAMSHIELD_LLM_MODEL=Qwen/Qwen3.5-4B python server.py
```

### Optional: share a temporary demo link

```bash
export NGROK_AUTHTOKEN=your-token
export SCAMSHIELD_DEMO_PASSWORD=choose-a-password
python scripts/demo.py
```

ngrok is for the demonstration only, not for permanent hosting.

---

# 🚀 Usage

1. Open the web app and paste the suspicious SMS message. You can also enter the sender name if it is shown.
2. Press the check button. The system first returns the rule-based verdict immediately, and an AI explanation can be requested when the model is available.
3. Read the report:
   * **Risk level** — High, Medium, Low, or Unknown, with the rule that produced it.
   * **Evidence** — numbered findings with exact quotes from your message, classified as confirmed, suspicious, or unverified.
   * **Link analysis** — the real registrable domain, whether it is in the official registry, and any lookalike warnings.
   * **Explanation** — a plain-language summary of why the indicators matter.
   * **Recommended actions** — what to do next, such as contacting the bank through its official app or hotline instead of the number in the message.
   * **Confidence and limits** — how complete the evidence is, and what the system could not check.
4. Use the other pages to see how the system works, browse the official-domain registry, and view the saved evaluation results.

Example: a message claiming to be from a bank, threatening to freeze the account, and linking to a non-official domain is reported as **High** risk with bank-impersonation evidence, while a message containing only an unknown link is honestly reported as **Unknown** instead of being guessed as safe or dangerous.

---

# 📸 Demo

![ScamShield AI home page](docs/screenshots/home.png)

![ScamShield AI analysis result](docs/screenshots/result.png)

![ScamShield AI on mobile](docs/screenshots/mobile.png)

---

# 📈 Results

The system was evaluated on published datasets using held-out halves that were not used to develop the rules. "Flagged" means a High or Medium risk level.

| Dataset | Messages | Positive label means | Precision | Recall | False positive rate |
|---|---|---|---|---|---|
| SmishDetect, English part | 820 | phishing | 93.0% | 30.6% | 7 of 516 (1.4%) |
| Zenodo, Egypt | 14,242 | any spam, mostly advertising | 98.1% | 3.1% | 1 of 12,598 (0.01%) |
| UCI, English | 2,600 | any spam, mostly old UK advertising | 98.4% | 20.3% | 1 of 2,295 (0.04%) |

Key findings:

* **False alarms are rare on ordinary messages**, which matters because flagging real bank messages would destroy user trust.
* **The rules miss much phishing that does not imitate a registered institution.** Most missed cases come out as Unknown rather than Low, which is the honest outcome when evidence is insufficient.
* For Zenodo and UCI, low recall is expected because an advertisement is spam but not phishing; the useful number there is the false positive rate.
* A trained TF-IDF + logistic-regression baseline achieved much higher recall on data similar to its training set, but produced many false positives on bank notices and OTP messages from a different source. This supports adding a classifier later as one more evidence item, not as a replacement for the rules.
* **Retrieval:** on 30 questions, a relevant guidance note was among the first three results for 27 of them (hit@3 = 0.90, MRR@3 = 0.84).
* **Language model:** the candidate model was checked on 6 messages on CPU in 16-bit; 5 of 6 first answers passed the automatic grounding checks, and 2 attempts to control the model from inside the SMS both failed. This is a functionality check, not a model comparison.
* There is **no accuracy figure yet for Egyptian bank phishing**, because no labeled dataset for it exists yet; building one is the main next step.
* The project includes an automated test suite of 213 tests covering normalization, text rules, URL analysis, the registry, the pipeline, RAG, the LLM layer, the server, datasets, and demo tooling.

---

# 🔮 Future Improvements

* Confirm every official domain in the registry against its official source, and review each guidance note with a named reviewer.
* Build a labeled Egyptian Arabic test set of bank-impersonation and legitimate bank messages, with human review, to measure performance on the target problem.
* Compare quantized candidate LLMs on a GPU and collect human ratings of the Arabic explanations before fixing the final model.
* Add a trained classifier as one additional evidence item once labeled Egyptian data exists, while keeping the deterministic verdict.
* Add a threat-intelligence lookup (for example Google Safe Browsing) as another evidence item, shown with its source and date.
* Consider fine-tuning only if evaluation shows a clear problem that better prompting cannot fix and suitable labeled data is available.
* Expand the registry with more Egyptian institutions and verified hotlines.

---

# 📚 About the Challenge

This project was developed as part of the [**Tips Hindawi**](https://www.tipshindawi.com/) **Challenge (June–July) 2026**.

[Tips Hindawi](https://www.tipshindawi.com/) is the internships department of [**Edrak for Ai**](https://edrak4ai.com/en), and the challenge encourages participants to build real-world projects, apply practical skills, and showcase their work through GitHub.

For more information about the challenge, training programs, and upcoming batches, visit the official [Tips Hindawi](https://www.tipshindawi.com/) website.

---

# 📄 License

This project is shared for educational and portfolio purposes.
