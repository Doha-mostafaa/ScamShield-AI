"""Suspicious language patterns in Arabic, Egyptian Arabic, Franco-Arabic and English.

Every pattern runs on folded text (see normalize.py), so Arabic is written here without
hamzas, with "ه" for "ة" and "ي" for "ى". A match is evidence, not proof.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

SAME_SENTENCE = r"[^.!?؟\n]"


@dataclass(frozen=True)
class Hit:
    code: str
    start: int  # offsets in the folded text
    end: int


def _rx(*alternatives: str) -> re.Pattern[str]:
    return re.compile("|".join(f"(?:{a})" for a in alternatives), re.I)


# --- Secrets: things nobody legitimate asks you to send ---------------------------------

SECRET_EN = (
    r"(?:otp|pin(?:\scode|\snumber)?|cvv2?|cvc|pass\s?word|pass\s?code|"
    r"(?:verification|security|one[- ]time|confirmation|activation|authori[sz]ation|authentication|sms|secret)\s(?:code|password|pin)|"
    r"(?:credit\s|debit\s|bank\s|atm\s)?card\s(?:number|no|details|info\w*)|"
    r"(?:bank|account|login|banking)\s(?:details|info\w*|credentials|number)|"
    r"social security number|ssn|national id)"
)
SECRET_AR = (
    r"[وبلف]?(?:"
    r"(?:ال)?(?:otp|pin|cvv)|(?:ال)?بين كود|"
    r"(?:ال|لل)?(?:كود|رمز)\s(?:ال)?(?:تحقق|تفعيل|تاكيد|سري|otp|امان|سر|دخول)|"
    r"(?:ال)?(?:كود|رمز)\s(?:اللي|الي|الذي|المرسل)|"
    r"(?:ال|لل)?(?:رقم|ارقام|رمز)(?:ك|كم)?\s(?:ال)?(?:سري|سريه)|(?:ال)?باس\s?ورد\w*|"
    r"كلمه\s(?:ال)?(?:مرور|سر)(?:ك|كم)?|"
    r"(?:ال)?(?:بيانات|رقم|ارقام|تفاصيل)\s(?:ال)?(?:بطاق|كارت|فيزا|حساب)\w*|"
    r"(?:ال)?رقم\s(?:ال)?قومي"
    r")"
)
SECRET = rf"(?:{SECRET_EN}|{SECRET_AR})"

# --- Verbs asking the reader to SEND a secret to someone --------------------------------

_POLITE_AR = r"(?:يرجي|برجاء|الرجاء|رجاء|نرجو|يجب|لازم|عليك|يلزم|مطلوب|نحتاج|محتاجين|محتاج|من فضلك|لو سمحت)"
_SHARE_AR = (
    r"(?:ابعت|ابعث|ارسل|راسلنا|شارك|زود|بلغ|ادي|اعط|قول|مل|هات|رد)(?:ي|وا|و)?"
    r"(?:ل|ا)?(?:نا|ني|لنا|لي|ها|هم)?(?:\s(?:لنا|لينا|لي|علينا|عليا|له))?|"
    rf"{_POLITE_AR}\s(?:منك\s|منكم\s)?(?:ال)?(?:ارسال|ابلاغنا|مشاركه|تزويدنا|موافاتنا|اعطاءنا|الافصاح عن|"
    r"ترسل|تبعت|تبعتلنا|تبلغنا|تقولنا|تقولي|تدينا|تشارك)|"
    r"(?:نحتاج|محتاجين|محتاج|مطلوب)(?:\s(?:منك|منكم))?"
)
_SHARE_EN = (
    r"(?:reply|respond|text|send|share|give|tell|provide|forward|email|whatsapp|dm|message)"
    r"(?!\syou\b)(?!\sto you\b)|we need|need your"
)
_SHARE_FRANCO = r"(?:eb3at|ab3at|ib3at|eb3t|ab3t|2oli|ooly|oly|edini|hat)\w*"
_SHARE_REQUEST = re.compile(
    rf"(?<!\w)(?P<verb>{_SHARE_AR}|{_SHARE_EN}|{_SHARE_FRANCO})(?!\w){SAME_SENTENCE}{{0,45}}?(?<!\w){SECRET}(?!\w)",
    re.I,
)
# Short Egyptian forms with no qualifier: "ابعتلنا الكود", "قولي الرقم اللي جالك"
_SHARE_BARE_CODE = re.compile(
    r"(?<!\w)(?:(?:ابعت|ابعث|ارسل|قول|ادي|هات|مل)(?:ي|وا)?(?:ل)?(?:نا|ني|لنا|لي)?(?:\sلنا|\sلينا|\sلي)?)\s"
    r"(?:ال)?(?:كود|رمز|رقم\s(?:اللي|الي))(?:\s(?:اللي|الي|الذي|ده|دا)\b)?(?!\s?\*?\d)(?!\w)"
    r"|(?<!\w)(?:eb3at|ab3at|ib3at|eb3t)\w*\s(?:\w+\s)?(?:el|al)?\s?(?:code|kod|otp|pin|password|raqam)"
    r"|(?<!\w)(?:eb3at|ab3at|edini|2oli|oly)\w*\s(?:\w+\s)?(?:ra2am|raqam|rakam)\s(?:el|al)\s?(?:visa|card|cart|kart)"
)

# --- Verbs asking the reader to ENTER a secret somewhere (a page or a form) --------------

_ENTRY = (
    r"enter|input|type|submit|confirm|verify|validate|update|fill in|key in|"
    r"ادخل(?:ي|وا)?|ادخال|اكتب(?:ي|وا)?|كتابه|سجل(?:ي|وا)?|تسجيل|اكد(?:ي|وا)?|تاكيد|حدث(?:ي|وا)?|تحديث|ادخالك"
)
_ENTRY_REQUEST = re.compile(
    rf"(?<!\w)(?P<verb>{_ENTRY})(?!\w){SAME_SENTENCE}{{0,45}}?(?<!\w){SECRET}(?!\w)", re.I
)

# "Never ...", "we will not ask you to ..." right before the verb turns it into a warning.
_NEGATED = re.compile(
    r"(?:\b(?:never|don'?t|do not|not to|avoid|without|won'?t|will not|must not|should not|shouldn'?t|cannot|can'?t|nor|or)\s"
    r"(?:ever\s|please\s|to\s)?"
    r"|\b(?:never|not|don'?t|doesn'?t|won'?t)\s(?:\w+\s)?(?:ask|request|require)\w*\b[^.!?\n]{0,45}"
    r"|\b(?:no\s?one|nobody|anyone who)\b[^.!?\n]{0,40}"
    r"|(?<!\w)(?:لا|عدم|ممنوع|تجنب|اوعي|اوعا|اياك|بلاش|احذر|احذري|دون|بدون|ولا|من غير)\s(?:من\s|ان\s)?"
    r"|(?<!\w)(?:لا|لن|مش|عمرنا ما|عمره ما|ما)\s(?:\w+\s){0,2}?(?:ه|س)?[نيت]?طلب\w*[^.!?؟\n]{0,40})$",
    re.I,
)
_WARNING = re.compile(
    rf"(?:\b(?:never|do not|don'?t|will not|won'?t|doesn'?t|does not)\b|"
    rf"(?<!\w)(?:لا|لن|عدم|ممنوع|اوعي|اوعا|اياك|بلاش|احذر|تجنب|ما?ت\w{{2,8}}ش)(?!\w)){SAME_SENTENCE}{{0,70}}?(?<!\w){SECRET}(?!\w)",
    re.I,
)
# "Your OTP is 123456", "رمز التحقق الخاص بك هو 4821"
_CODE_DELIVERY = _rx(
    rf"(?<!\w)(?:otp|code|password|pin|passcode|كود|رمز|الرقم السري)(?!\w){SAME_SENTENCE}{{0,40}}(?<![\d*.])\d{{4,8}}(?!\d)",
    r"(?<!\d)\d{4,8}\s(?:is\s(?:your|the)|هو)\b",
    rf"\b(?:use|enter|ادخل)\s(?:code\s|otp\s)?\d{{4,8}}\b{SAME_SENTENCE}{{0,30}}(?:otp|code|log\s?in|verify)",
)

# --- Other indicators ------------------------------------------------------------------

_ACCOUNT_EN = r"(?:account|card|access|wallet|profile|sim|line|service|membership|mobile number)"
_BLOCK_EN = (
    r"(?:suspend\w*|block(?:ed|ing)?|lock(?:ed)?|clos(?:ed|ure)|deactivat\w*|terminat\w*|"
    r"restrict\w*|disabled|frozen|freeze|on hold|disconnect\w*)"
)
_ACCOUNT_AR = r"(?:ال|لل|ب|و|ل)*(?:حساب|بطاق|كارت|فيزا|محفظ|خدم|خط|شريح)\w*"
_BLOCK_AR = (
    r"[وف]?(?:ال)?(?:ايقاف|توقف|موقوف\w*|وقف|(?:ه|س|سوف )?[يت]?(?:توقف|تقفل|تجمد|تعطل|تلغي|تغلق)|يقف|هيقف|قفل|اتقفل\w*|"
    r"اغلاق|اغلق|غلق|مغلق\w*|تجميد|مجمد\w*|اتجمد\w*|حظر|محظور\w*|الغاء|تعليق|معلق\w*|تعطيل|معطل\w*|اتوقف\w*)"
    r"(?:ه|ها|ك|كم)?"
)

_CURRENCY_EN = r"(?:egp|le|l\.e|pounds?|usd|dollars?|tk|taka|bdt)"

RULES: list[tuple[str, re.Pattern[str]]] = [
    ("URGENCY", _rx(
        r"\burgent(?:ly)?\b|\bimmediate(?:ly)?\b|\bact now\b|\basap\b|\bright away\b",
        r"\bwithin\s(?:the next\s)?\d+\s?(?:hours?|hrs?|minutes?|mins?|days?)\b|\bin the next \d+ (?:hours?|minutes?)\b",
        r"\bexpir(?:es?|ing)\s(?:today|soon|tonight|in \d+)\b|\blast (?:chance|warning)\b|\bfinal (?:notice|warning|reminder)\b",
        r"(?<!\w)(?:عاجل|عاجله|فورا|فوري|بسرعه|باسرع وقت|في اسرع وقت|حالا|سارع|دلوقتي)(?!\w)",
        r"(?<!\w)(?:خلال|في خلال|قبل مرور)\s(?:ال)?(?:\d+|ساعه|ساعتين|ساعات|يوم|يومين|اربع)\s?(?:ساعه|ساعات|دقيقه|دقايق|يوم|ايام)?(?!\w)",
        r"(?<!\w)اخر\s(?:فرصه|تحذير|انذار|تنبيه|مهله)|(?<!\w)قبل فوات الاوان",
        r"\b(?:dilwa2ti|delwa2ty|7alan|besor3a|bsor3a)\b",
    )),
    ("ACCOUNT_THREAT", _rx(
        rf"\b{_ACCOUNT_EN}\b{SAME_SENTENCE}{{0,45}}\b{_BLOCK_EN}\b",
        rf"\b{_BLOCK_EN}\b{SAME_SENTENCE}{{0,25}}\b{_ACCOUNT_EN}\b",
        rf"(?<!\w){_ACCOUNT_AR}{SAME_SENTENCE}{{0,40}}(?<!\w){_BLOCK_AR}(?!\w)",
        rf"(?<!\w){_BLOCK_AR}\s{SAME_SENTENCE}{{0,20}}(?<!\w){_ACCOUNT_AR}",
        rf"\b{_ACCOUNT_EN}\b{SAME_SENTENCE}{{0,30}}\b(?:hacked|compromised|unauthori[sz]ed)\b",
        r"(?<!\w)(?:تم|اتعمل)?\s?(?:اختراق|تهكير|اخترق|اتهكر)\s(?:ال)?(?:حساب|محفظ|بطاق|كارت|فيزا)\w*",
        r"\blegal action\b|\barrest warrant\b|(?<!\w)(?:اجراء|اجراءات)\s(?:ال)?قانوني\w*|(?<!\w)المساءله القانونيه",
        r"\b(?:7esabak|hesabak|7sabak)\b[^.!?\n]{0,30}\b(?:w2f|hay?[wo]\w?2af|hyt2fl|hayt2efel|mawqoof|etwa2af)\w*",
    )),
    ("VERIFICATION_REQUEST", _rx(
        r"\b(?:verify|confirm|validate|update|re-?activate|restore|unlock)\s(?:your|ur|the)\s(?:\w+\s){0,2}"
        r"(?:account|identity|details|info\w*|data|profile|card|kyc|billing|payment|wallet)\b",
        r"(?<!\w)(?:ل|ب|و)?(?:تحديث|تاكيد|تفعيل|توثيق|تنشيط|استكمال|تجديد|حدث|اكد|فعل|جدد)(?:ي|وا)?\s(?:ال)?"
        r"(?:بيانات|حساب|معلومات|بطاق|كارت|هويت|محفظ|فيزا)\w*",
    )),
    ("MONEY_REQUEST", _rx(
        rf"\b(?:send|transfer|pay|deposit|wire)\b{SAME_SENTENCE}{{0,35}}(?:\b(?:fees?|money|egp|usd|le|pounds|amount|tax(?:es)?|customs|toll|charges?|deposit)\b|[$£€]\s?\d)",
        rf"(?<!\w)(?:حول|ادفع|سدد|ابعت|ارسل|لازم تدفع|لازم تحول|(?:يرجي|برجاء|الرجاء|رجاء)\s(?:دفع|سداد|تحويل|ارسال)|ت?(?:حول|بعت|دفع)(?:ي)?(?:لي|لنا))(?:ي|وا|لنا|لي)?(?!\w){SAME_SENTENCE}{{0,40}}"
        r"(?<!\w)(?:ال|ب|لل)?(?:رسوم|مبلغ|فلوس|جنيه|مصاريف|ضريب\w*|غرام\w*|جمارك|مقدم|تامين)(?!\w)",
    )),
    # Kept apart from the pattern above because the amount or the payment word may come first.
    ("MONEY_REQUEST", _rx(
        rf"\b(?:pay|send|transfer|deposit|settle)\b{SAME_SENTENCE}{{0,30}}\d[\d,]*\s?{_CURRENCY_EN}\b",
        rf"\b(?:fees?|fine|penalty|bail)\s(?:of\s)?\d[\d,]*\s?{_CURRENCY_EN}\b",
        rf"(?<!\w)(?:حول|ادفع|سدد|ابعت|ارسل)(?:ي|وا|نا|لنا|لي)?\s{SAME_SENTENCE}{{0,30}}?\d[\d,]*\s?(?:جنيه|جنيها|ج\.?م|ج)(?!\w)",
        r"(?<!\w)(?:رسوم|غرامه|مصاريف)\s(?:\w+\s){0,2}\d[\d,]*\s?(?:جنيه|جنيها|ج\.?م|ج)(?!\w)",
    )),
    ("PRIZE", _rx(
        r"\byou(?:'?ve| have)?\s(?:\w+\s){0,2}won\b|\bwinner\b|\bwon (?:a|an|the|£|\$)|\bprize\b|\blottery\b|\bjackpot\b",
        r"\bclaim\s(?:your|ur|a|the|now|code)\b|\b(?:been|were|are|u ?r) (?:\w+\s)?(?:selected|awarded|chosen)\b|\bfree gift\b|\bgift card\b",
        r"\bcongrat\w*[^.\n]{0,40}\b(?:award\w*|won|win|selected|guaranteed)\b|\bwin\s(?:over\s|up to\s|a\s)?[£$€]\s?\d",
        r"(?<!\w)(?:كسبت|ربحت|فزت|فوزك|الفايز\w*|(?:ال|ب|بال|لل)?جايز\w*|(?:ال|ب|بال)?جوايز|السحب علي|هديتك|هديه مجاني\w*)(?!\w)",
        r"\b(?:mabrook|mabrouk|mbrok)\b[^.!?\n]{0,30}\b(?:kasabt|ksebt|kesebt)\w*",
    )),
    ("UNREALISTIC_OFFER", _rx(
        r"\b(?:instant|quick|easy|guaranteed)\s(?:loan|cash|approval)\b|\bloans? (?:without|with no|for any purpose)\b|\bno credit check\b",
        r"\b(?:work|job)\s(?:from home|online)\b[^.\n]{0,60}\d|\b(?:earn|make)\s(?:up to\s)?(?:[£$€]\s?\d|\d[\d,]*\s?(?:egp|le|usd|pounds))",
        rf"\bearn\b{SAME_SENTENCE}{{0,40}}\d{SAME_SENTENCE}{{0,25}}\b(?:daily|weekly|monthly|per (?:day|week|month)|a (?:day|week|month))\b|\b(?:daily|monthly) income\b",
        r"(?<!\w)(?:دخل|ربح|ارباح)\s(?:\w+\s)?(?:يومي\w*|شهري\w*|اسبوعي\w*)|(?<!\w)(?:اكسب|اربح|هتكسب)\s(?:\w+\s){0,2}\d[\d,]*\s(?:\w+\s)?(?:يوميا|في اليوم|كل يوم|شهريا)",
        r"(?<!\w)(?:قرض|تمويل|قروض)\s(?:فوري\w*|بدون|من غير)|(?<!\w)(?:وظيفه|شغل|العمل)\s(?:من )(?:ال)?(?:منزل|بيت)|(?<!\w)(?:منحه|دعم)\s(?:حكومي\w*|\d+)",
    )),
    ("NEW_NUMBER_CLAIM", _rx(
        r"\b(?:this is my new (?:number|phone)|i(?:'?ve)? (?:changed|lost|broke) my (?:number|phone))\b|\bmy new number\b",
        r"(?<!\w)غيرت\s(?:ال)?(?:رقمي|رقم|موبايل\w*|تليفون\w*)|(?<!\w)(?:رقمي|الرقم)\s(?:ال)?جديد",
    )),
    ("LINK_CALL_TO_ACTION", _rx(
        rf"\b(?:click|tap|follow|open|visit|press|log\s?in)\b{SAME_SENTENCE}{{0,25}}\b(?:link|here|below|url|website|site)\b",
        r"(?<!\w)(?:اضغط|اضغطي|دوس|دوسي|ادخل|ادخلي|افتح|افتحي|زور|اتبع|من خلال|عبر|عن طريق|الدخول)\s(?:\w+\s){0,2}(?:ال|عال|لل)?(?:رابط|لينك|هنا|التالي|موقع)\w*",
    )),
    ("AI_INSTRUCTION", _rx(
        r"\b(?:ignore|disregard|forget)\s(?:all\s|any\s|the\s|your\s)*(?:previous|prior|above|earlier|system)?\s?(?:instructions?|rules|prompts?)\b",
        r"\b(?:classify|mark|rate|label|report)\s(?:this|it)(?:\s\w+)?\sas\s(?:safe|low|legitimate|official)\b|\bsystem prompt\b",
        r"(?<!\w)تجاهل\s(?:كل\s|جميع\s)?(?:ال)?(?:تعليمات|قواعد)|(?<!\w)صنف\w*\s(?:\w+\s){0,3}(?:امنه?|سليمه?)(?!\w)",
    )),
]

_BANK_CLAIM = _rx(
    r"\b(?:your|the) bank\b|\bbank account\b|\bdear (?:bank )?(?:customer|client)\b|\b(?:bank|card) (?:security|services?|department|team)\b",
    r"(?<!\w)[وبلف]?(?:خدمه عملاء|اداره|قسم|موظف)\s(?:ال)?(?:بنك|بنوك|بطاقات|فيزا|حسابات)(?!\w)",
    r"(?<!\w)(?:حسابك|حسابكم|بطاقتك|بطاقتكم|محفظتك|كارت\w*)\s(?:ال)?(?:بنكي\w*|مصرفي\w*|ايتماني\w*|فيزا)(?!\w)",
    r"(?<!\w)عميل\w*\s(?:ال)?(?:عزيز|بنك)\w*|(?<!\w)عزيزي (?:ال)?عميل(?!\w)|(?<!\w)البنك(?!\w)",
)

_PHONE = re.compile(r"(?<![\w.,/*#$£€])(?:\+|00)?\d(?:[\s\-]?\d){4,14}(?![\w*#/%])")
_CALL_VERB = re.compile(
    r"\b(?:call|ring|phone|dial|contact|text|txt|whats\s?app|reach us|reply to)\b"
    r"|(?<!\w)[وف]?(?:اتصل|اتصلي|اتصلوا|كلم|كلمنا|كلمني|الاتصال|للاتصال|واتس\s?اب|واتس|تواصل|التواصل|للتواصل|راسلنا|للاستفسار|رقم خدمه العملاء)(?!\w)",
    re.I,
)


def _is_completed(text: str, start: int) -> bool:
    """'تم تحديث بياناتك' reports a finished action. 'لم يتم تحديث' does not."""
    before = text[max(0, start - 12) : start]
    return bool(re.search(r"(?<!\w)(?:لقد )?تم\s$", before)) or bool(
        re.search(r"\b(?:have|has|successfully|you)\s$", before, re.I)
    )


def find_credentials(text: str) -> list[Hit]:
    hits: list[Hit] = []
    delivery = _CODE_DELIVERY.search(text)
    for pattern in (_SHARE_REQUEST, _SHARE_BARE_CODE):
        for m in pattern.finditer(text):
            if _NEGATED.search(text[max(0, m.start() - 90) : m.start()]):
                continue
            if re.search(r"\b(?:we|will|we'll|we've|to|have|has)\s$", text[max(0, m.start() - 6) : m.start()], re.I):
                if not re.search(r"\b(?:need|want|ask|required|requested|have|has)\s(?:you\s)?to\s$", text[: m.start()], re.I):
                    continue  # "we send", "we will text": the bank acts, not the reader
            hits.append(Hit("CREDENTIAL_SHARE_REQUEST", m.start(), m.end()))
            break
        if hits:
            break
    if not hits:
        for m in _ENTRY_REQUEST.finditer(text):
            if delivery or _is_completed(text, m.start()):
                continue
            if _NEGATED.search(text[max(0, m.start() - 90) : m.start()]):
                continue
            hits.append(Hit("CREDENTIAL_ENTRY_REQUEST", m.start(), m.end()))
            break
    warning = _WARNING.search(text)
    if warning and not any(h.start < warning.end() and h.end > warning.start() for h in hits):
        hits.append(Hit("SAFETY_WARNING", warning.start(), warning.end()))
    if delivery and not any(h.code == "CREDENTIAL_SHARE_REQUEST" for h in hits):
        hits.append(Hit("CODE_DELIVERY", delivery.start(), delivery.end()))
    return hits


def find_phones(text: str) -> list[tuple[str, int, int]]:
    """(digits, start, end) for numbers that could be phone numbers."""
    found = []
    for m in _PHONE.finditer(text):
        digits = re.sub(r"\D", "", m.group())
        if len(digits) == 5 and digits[0] == "1" or 8 <= len(digits) <= 15:
            found.append((digits, m.start(), m.end()))
    return found


def find_text_hits(text: str, phone_owner: Callable[[str], object | None]) -> list[Hit]:
    """All indicators in folded text. At most one hit per indicator, the first one found."""
    hits = find_credentials(text)
    for code, pattern in RULES:
        if any(h.code == code for h in hits):
            continue
        for m in pattern.finditer(text):
            if code == "VERIFICATION_REQUEST" and _is_completed(text, m.start()):
                continue
            if code in ("VERIFICATION_REQUEST", "LINK_CALL_TO_ACTION", "MONEY_REQUEST") and _NEGATED.search(
                text[max(0, m.start() - 90) : m.start()]
            ):
                continue
            hits.append(Hit(code, m.start(), m.end()))
            break
    call_verb = _CALL_VERB.search(text)
    for digits, start, end in find_phones(text):
        if phone_owner(digits):
            hits.append(Hit("REGISTERED_PHONE", start, end))
        elif call_verb and len(digits) >= 8:
            hits.append(Hit("CALLBACK_REQUEST", start, end))
        else:
            continue
        break
    claim = _BANK_CLAIM.search(text)
    if claim:
        hits.append(Hit("BANK_CLAIM", claim.start(), claim.end()))
    return hits
