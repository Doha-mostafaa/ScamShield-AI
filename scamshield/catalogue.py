"""Everything the system can say without an LLM, in English and Arabic.

Keeping the wording in one place makes it easy to review, and guarantees that a report is
available even when no language model is running.
"""

from __future__ import annotations

from typing import NamedTuple

from .schemas import EvidenceKind as K


class Entry(NamedTuple):
    kind: K
    title: dict[str, str]
    detail: dict[str, str]
    why: dict[str, str]
    action: str = ""  # key into ACTIONS


def _e(kind: K, en: tuple[str, str, str], ar: tuple[str, str, str], action: str = "") -> Entry:
    return Entry(
        kind,
        {"en": en[0], "ar": ar[0]},
        {"en": en[1], "ar": ar[1]},
        {"en": en[2], "ar": ar[2]},
        action,
    )


CATALOGUE: dict[str, Entry] = {
    # --- message text -------------------------------------------------------------------
    "CREDENTIAL_SHARE_REQUEST": _e(
        K.SUSPICIOUS,
        ("Asks you to send secret information", "The message asks you to send a code, PIN, password or card details.",
         "Banks do not ask customers to send an OTP, PIN, password or card details. Whoever receives them can act as you."),
        ("تطلب منك إرسال بيانات سرية", "الرسالة تطلب إرسال كود أو رقم سري أو كلمة مرور أو بيانات البطاقة.",
         "البنوك لا تطلب من العملاء إرسال رمز OTP أو الرقم السري أو كلمة المرور أو بيانات البطاقة. من يحصل عليها يستطيع التصرف باسمك."),
        "DONT_SHARE"),
    "CREDENTIAL_ENTRY_REQUEST": _e(
        K.SUSPICIOUS,
        ("Asks you to enter or confirm secret information", "The message asks you to enter or confirm a code, PIN, password or card details.",
         "Fake pages collect secrets by asking people to 'confirm' them. Enter them only in the official app or on a site you opened yourself."),
        ("تطلب إدخال أو تأكيد بيانات سرية", "الرسالة تطلب إدخال أو تأكيد كود أو رقم سري أو كلمة مرور أو بيانات البطاقة.",
         "الصفحات المزيفة تجمع البيانات السرية بحجة «التأكيد». أدخلها فقط في التطبيق الرسمي أو في موقع فتحته بنفسك."),
        "DONT_SHARE"),
    "ACCOUNT_THREAT": _e(
        K.SUSPICIOUS,
        ("Threatens a block, suspension or legal action", "The message says an account, card or service is or will be stopped, or it mentions legal action.",
         "Fear of losing access pushes people to act before checking. Real notices can be confirmed in the official app."),
        ("تهديد بإيقاف الحساب أو إجراء قانوني", "الرسالة تقول إن حسابًا أو بطاقة أو خدمة توقفت أو ستتوقف، أو تذكر إجراءً قانونيًا.",
         "الخوف من توقف الحساب يدفع الناس للتصرف قبل التأكد. يمكن التأكد من أي إشعار حقيقي من التطبيق الرسمي."),
        "CONTACT_OFFICIAL"),
    "URGENCY": _e(
        K.SUSPICIOUS,
        ("Pressure to act quickly", "The message uses time pressure.",
         "Urgent wording leaves less time to think. On its own it is weak evidence, because real messages can be urgent too."),
        ("ضغط للتصرف بسرعة", "الرسالة تستخدم ضغط الوقت.",
         "أسلوب الاستعجال يقلل وقت التفكير. وحده دليل ضعيف، لأن الرسائل الحقيقية قد تكون عاجلة أيضًا.")),
    "VERIFICATION_REQUEST": _e(
        K.SUSPICIOUS,
        ("Asks you to update or verify an account", "The message asks you to update, confirm or reactivate account information.",
         "This is a common pretext for collecting personal data. Updates should be done in a branch or in the official app."),
        ("تطلب تحديث أو تأكيد بيانات الحساب", "الرسالة تطلب تحديث أو تأكيد أو إعادة تفعيل بيانات.",
         "هذه حجة شائعة لجمع البيانات الشخصية. تحديث البيانات يتم في الفرع أو من التطبيق الرسمي."),
        "CONTACT_OFFICIAL"),
    "MONEY_REQUEST": _e(
        K.SUSPICIOUS,
        ("Asks for a payment or transfer", "The message asks you to pay or send money.",
         "Small 'fees' and transfers are hard to recover once they are sent."),
        ("تطلب دفع أو تحويل أموال", "الرسالة تطلب منك دفع أو إرسال أموال.",
         "«الرسوم» والتحويلات يصعب استردادها بعد إرسالها."),
        "DONT_PAY"),
    "PRIZE": _e(
        K.SUSPICIOUS,
        ("Promises a prize or reward", "The message says you won or were selected for something.",
         "Unexpected prizes are a common bait. A real prize does not require a payment or your secret codes."),
        ("وعد بجائزة أو مكافأة", "الرسالة تقول إنك فزت أو تم اختيارك.",
         "الجوائز المفاجئة طُعم شائع. الجائزة الحقيقية لا تحتاج إلى دفع مبلغ أو إرسال رموزك السرية."),
        "DONT_PAY"),
    "UNREALISTIC_OFFER": _e(
        K.SUSPICIOUS,
        ("Offers an easy loan, job or grant", "The message promises quick money with few or no conditions.",
         "Offers like this are often used to collect personal data or an 'advance fee'. Genuine offers can be checked with the organization."),
        ("عرض قرض أو وظيفة أو منحة سهلة", "الرسالة تعد بأموال سريعة بشروط قليلة أو دون شروط.",
         "هذه العروض تُستخدم كثيرًا لجمع البيانات أو طلب «رسوم مقدمة». العرض الحقيقي يمكن التأكد منه لدى الجهة نفسها."),
        "DONT_PAY"),
    "NEW_NUMBER_CLAIM": _e(
        K.SUSPICIOUS,
        ("Claims to be someone you know with a new number", "The sender says they changed their number.",
         "Pretending to be a relative with a new phone is a known trick. Call the person on the old number first."),
        ("يدّعي أنه شخص تعرفه برقم جديد", "المرسل يقول إنه غيّر رقمه.",
         "انتحال صفة قريب برقم جديد حيلة معروفة. اتصل بالشخص على رقمه القديم أولًا."),
        "DONT_PAY"),
    "CALLBACK_REQUEST": _e(
        K.SUSPICIOUS,
        ("Asks you to contact an unknown number", "The number {quote} is not in our registry of official hotlines.",
         "Calling a number supplied by the message puts you in touch with whoever wrote it, not necessarily with the company."),
        ("تطلب التواصل مع رقم غير معروف", "الرقم {quote} غير موجود في سجل الأرقام الرسمية لدينا.",
         "الاتصال برقم مكتوب في الرسالة يوصلك بمن كتبها، وليس بالضرورة بالشركة."),
        "DONT_CALL"),
    "LINK_CALL_TO_ACTION": _e(
        K.SUSPICIOUS,
        ("Pushes you to open a link", "The message tells you to open a link or a website.",
         "This is weak evidence on its own. It matters when the link's owner cannot be confirmed."),
        ("تدفعك لفتح رابط", "الرسالة تطلب منك فتح رابط أو موقع.",
         "دليل ضعيف وحده، لكنه مهم عندما لا يمكن التأكد من صاحب الرابط."),
        "DONT_CLICK"),
    "AI_INSTRUCTION": _e(
        K.SUSPICIOUS,
        ("Contains instructions aimed at an AI system", "The message contains text that tries to steer an automated checker.",
         "A normal message to a person has no reason to instruct an AI. The text was ignored."),
        ("تحتوي على أوامر موجهة لنظام ذكاء اصطناعي", "الرسالة تحتوي على نص يحاول توجيه أداة الفحص الآلي.",
         "الرسالة العادية لا تحتاج إلى مخاطبة نظام ذكاء اصطناعي. تم تجاهل هذا النص.")),
    "HIDDEN_CHARACTERS": _e(
        K.SUSPICIOUS,
        ("Invisible characters inside words", "{count} invisible character(s) were found inside words.",
         "Invisible characters can be used to slip past keyword filters. They have no purpose for the reader."),
        ("حروف مخفية داخل الكلمات", "تم العثور على {count} من الحروف غير المرئية داخل الكلمات.",
         "الحروف المخفية قد تُستخدم لتجاوز فلاتر الكلمات، ولا فائدة منها للقارئ.")),
    "SAFETY_WARNING": _e(
        K.CONFIRMED,
        ("Contains a 'do not share' warning", "The message tells you not to share a secret. This wording is normal in real bank messages.",
         "Real banks send this warning, but a scammer can copy it, so it does not prove the message is genuine."),
        ("تحتوي على تحذير من مشاركة البيانات", "الرسالة تحذرك من مشاركة بيانات سرية، وهذا أسلوب معتاد في رسائل البنوك الحقيقية.",
         "البنوك الحقيقية ترسل هذا التحذير، لكن المحتال يستطيع نسخه، فهو لا يثبت أن الرسالة حقيقية.")),
    "CODE_DELIVERY": _e(
        K.CONFIRMED,
        ("Delivers a one-time code", "The message contains a code and does not ask you to send it to anyone.",
         "If you did not request this code, someone may be trying to use your account. Do not give it to anyone."),
        ("رسالة تحمل كود تحقق", "الرسالة تحتوي على كود ولا تطلب منك إرساله لأحد.",
         "إذا لم تطلب هذا الكود فقد يحاول شخص استخدام حسابك. لا تعطه لأي شخص."),
        "KEEP_CODE"),
    "BANK_CLAIM": _e(
        K.CONFIRMED,
        ("Speaks as a bank or about a bank account", "The message uses wording such as \"{quote}\" without a registered institution's name.",
         "Real banks normally name themselves. A vague 'the bank' lets one message target customers of every bank."),
        ("تتحدث باسم بنك أو عن حساب بنكي", "الرسالة تستخدم صيغة مثل «{quote}» دون اسم مؤسسة مسجلة.",
         "البنك الحقيقي يذكر اسمه عادة. كلمة «البنك» العامة تسمح باستهداف عملاء كل البنوك برسالة واحدة.")),
    "BRAND_MENTION": _e(
        K.CONFIRMED,
        ("Names {brand}", "The message mentions {brand}. A name in a message does not prove who sent it.",
         "Anyone can write a bank's name, so the name was compared with any links and requests in the message."),
        ("تذكر اسم {brand}", "الرسالة تذكر {brand}. وجود الاسم لا يثبت هوية المرسل.",
         "أي شخص يستطيع كتابة اسم البنك، لذلك تمت مقارنة الاسم بأي رابط في الرسالة وبما تطلبه.")),
    "REGISTERED_PHONE": _e(
        K.CONFIRMED,
        ("Phone number is a registered hotline", "The number {quote} belongs to {brand} in our registry.",
         "The hotline is real, but a scam message can also quote a real number."),
        ("الرقم خط ساخن مسجل", "الرقم {quote} يخص {brand} في السجل لدينا.",
         "الخط الساخن حقيقي، لكن رسالة احتيالية قد تذكر رقمًا حقيقيًا أيضًا.")),
    # --- sender -------------------------------------------------------------------------
    "SENDER_PERSONAL_NUMBER": _e(
        K.SUSPICIOUS,
        ("Sent from an ordinary phone number", "The message speaks for a bank or company, but the sender is {quote}.",
         "Institutions normally send SMS under a registered name, not from a personal mobile number."),
        ("مرسلة من رقم هاتف عادي", "الرسالة تتحدث باسم بنك أو شركة، لكن المرسل هو {quote}.",
         "المؤسسات ترسل الرسائل عادة باسم مسجل، وليس من رقم محمول شخصي."),
        "CONTACT_OFFICIAL"),
    "SENDER_NAME_UNVERIFIED": _e(
        K.UNVERIFIED,
        ("Sender name cannot be verified", "The sender name \"{quote}\" was not checked. Sender names can be faked.",
         "A forged message can appear in the same thread as real ones from the bank."),
        ("لا يمكن التحقق من اسم المرسل", "لم يتم التحقق من اسم المرسل «{quote}». أسماء المرسلين يمكن تزويرها.",
         "قد تظهر رسالة مزورة في نفس محادثة الرسائل الحقيقية من البنك.")),
    # --- links --------------------------------------------------------------------------
    "URL_OFFICIAL": _e(
        K.CONFIRMED,
        ("Link belongs to a registered official domain", "{domain} is registered to {brand} in our registry.",
         "The link leads to the institution's own domain. This does not prove who sent the message."),
        ("الرابط يخص نطاقًا رسميًا مسجلًا", "النطاق {domain} مسجل باسم {brand} في السجل لدينا.",
         "الرابط يؤدي إلى نطاق المؤسسة نفسها، لكنه لا يثبت من أرسل الرسالة.")),
    "BRAND_DOMAIN_MISMATCH": _e(
        K.CONFIRMED,
        ("Link does not belong to {brand}", "The message names {brand}, but the link's real domain is {domain}. The registered domain is {official}.",
         "A bank's message should lead to the bank's own domain. This mismatch is the main sign of impersonation."),
        ("الرابط لا يخص {brand}", "الرسالة تذكر {brand}، لكن النطاق الحقيقي للرابط هو {domain}. النطاق المسجل هو {official}.",
         "رسالة البنك يجب أن تؤدي إلى نطاق البنك نفسه. هذا الاختلاف هو أهم علامة على انتحال الصفة."),
        "DONT_CLICK"),
    "URL_NOT_IN_REGISTRY": _e(
        K.UNVERIFIED,
        ("Link owner could not be verified", "{domain} is not in our registry. That does not mean it is malicious, and it does not mean it is safe.",
         "Our registry covers a small number of institutions, so most legitimate sites are not in it."),
        ("لم يمكن التحقق من صاحب الرابط", "النطاق {domain} غير موجود في السجل لدينا. هذا لا يعني أنه ضار ولا يعني أنه آمن.",
         "السجل يغطي عددًا محدودًا من المؤسسات، لذلك معظم المواقع السليمة غير موجودة فيه."),
        "DONT_CLICK"),
    "URL_SHORTENER": _e(
        K.UNVERIFIED,
        ("Shortened link hides its destination", "{domain} is a link-shortening service. The real destination was not checked.",
         "Short links are used by real companies too, but they hide the only part of a link that can be checked."),
        ("رابط مختصر يخفي وجهته", "{domain} خدمة لاختصار الروابط. لم يتم فحص الوجهة الحقيقية.",
         "الشركات الحقيقية تستخدم الروابط المختصرة أيضًا، لكنها تخفي الجزء الوحيد الذي يمكن التحقق منه."),
        "DONT_CLICK"),
    "URL_UNPARSEABLE": _e(
        K.UNVERIFIED,
        ("Link could not be read", "\"{quote}\" is not a valid web link, so it was not analyzed.",
         "A malformed link may be a typing mistake or an attempt to avoid checks."),
        ("تعذرت قراءة الرابط", "«{quote}» ليس رابطًا صالحًا، لذلك لم يتم تحليله.",
         "الرابط غير الصحيح قد يكون خطأ كتابة أو محاولة لتجنب الفحص."),
        "DONT_CLICK"),
    "URL_IP_ADDRESS": _e(
        K.SUSPICIOUS,
        ("Link uses a numeric address", "The link goes to the address {domain} instead of a named website.",
         "Companies give customers named websites. A bare number hides who runs the page."),
        ("الرابط يستخدم عنوانًا رقميًا", "الرابط يؤدي إلى العنوان {domain} بدلًا من موقع له اسم.",
         "الشركات تستخدم مواقع لها أسماء. العنوان الرقمي يخفي من يدير الصفحة."),
        "DONT_CLICK"),
    "OFFICIAL_DOMAIN_EMBEDDED": _e(
        K.SUSPICIOUS,
        ("Official address used as decoration", "The link contains {official}, but the site it opens is {domain}.",
         "Only the last part of the host name decides who owns a site. Putting a bank's address in front of it is misleading."),
        ("استخدام العنوان الرسمي للتمويه", "الرابط يحتوي على {official}، لكن الموقع الذي يفتحه هو {domain}.",
         "الجزء الأخير من اسم الموقع هو الذي يحدد صاحبه. وضع عنوان البنك قبله مضلل."),
        "DONT_CLICK"),
    "SAME_NAME_OTHER_ENDING": _e(
        K.SUSPICIOUS,
        ("Same name as an official site, different ending", "{domain} resembles {official}, but the ending is different.",
         "Different endings can have different owners. It may be a legitimate company with a similar name."),
        ("نفس اسم الموقع الرسمي بنهاية مختلفة", "{domain} يشبه {official} لكن النهاية مختلفة.",
         "كل نهاية قد يملكها طرف مختلف. وقد تكون شركة سليمة باسم مشابه."),
        "DONT_CLICK"),
    "LOOKALIKE_CHARACTERS": _e(
        K.SUSPICIOUS,
        ("Look-alike characters in the domain", "{domain} looks like {official} but uses different characters.",
         "Swapping letters for similar ones is hard to notice on a phone screen."),
        ("حروف متشابهة في اسم الموقع", "{domain} يبدو مثل {official} لكنه يستخدم حروفًا مختلفة.",
         "استبدال الحروف بأخرى مشابهة يصعب ملاحظته على شاشة الهاتف."),
        "DONT_CLICK"),
    "BRAND_NAME_IN_DOMAIN": _e(
        K.SUSPICIOUS,
        ("Institution's name inside an unregistered domain", "{domain} contains the name of {brand}, whose registered domain is {official}.",
         "Anyone can register a domain that contains a bank's name. This is a warning sign, not proof."),
        ("اسم المؤسسة داخل نطاق غير مسجل", "{domain} يحتوي على اسم {brand}، بينما النطاق المسجل هو {official}.",
         "أي شخص يستطيع تسجيل نطاق يحتوي على اسم بنك. هذه علامة تحذير وليست إثباتًا."),
        "DONT_CLICK"),
    "SIMILAR_SPELLING": _e(
        K.SUSPICIOUS,
        ("Spelling close to an official domain", "{domain} is one or two letters away from {official}.",
         "Small spelling changes catch people who read quickly. The similarity could also be a coincidence."),
        ("كتابة قريبة من نطاق رسمي", "{domain} يختلف بحرف أو حرفين عن {official}.",
         "تغيير بسيط في الكتابة يخدع من يقرأ بسرعة. وقد يكون التشابه صدفة."),
        "DONT_CLICK"),
    "USERINFO_TRICK": _e(
        K.SUSPICIOUS,
        ("Misleading '@' in the link", "Everything before '@' is ignored by the browser. The real site is {domain}.",
         "This hides the real site behind a familiar-looking beginning."),
        ("علامة @ مضللة في الرابط", "المتصفح يتجاهل كل ما قبل علامة @. الموقع الحقيقي هو {domain}.",
         "هذا يخفي الموقع الحقيقي خلف بداية تبدو مألوفة."),
        "DONT_CLICK"),
    "MIXED_SCRIPT_DOMAIN": _e(
        K.SUSPICIOUS,
        ("Domain mixes alphabets", "{domain} mixes letters from different alphabets.",
         "Mixing alphabets lets a fake name look identical to a real one."),
        ("اسم الموقع يخلط بين أبجديات", "{domain} يخلط حروفًا من أبجديات مختلفة.",
         "خلط الأبجديات يجعل الاسم المزيف يبدو مطابقًا للحقيقي."),
        "DONT_CLICK"),
    "FREE_HOSTING": _e(
        K.SUSPICIOUS,
        ("Hosted on a shared public platform", "{domain} is a page on a platform where anyone can publish.",
         "Banks do not normally run customer pages on such platforms. Many harmless sites do."),
        ("مستضاف على منصة عامة", "{domain} صفحة على منصة يستطيع أي شخص النشر عليها.",
         "البنوك لا تستخدم عادة هذه المنصات لصفحات العملاء، لكن مواقع كثيرة سليمة تستخدمها.")),
    "UNUSUAL_PORT": _e(
        K.SUSPICIOUS,
        ("Unusual port number in the link", "The link uses a non-standard port.",
         "Public websites rarely need a port number in the address."),
        ("رقم منفذ غير معتاد في الرابط", "الرابط يستخدم منفذًا غير معتاد.",
         "المواقع العامة نادرًا ما تحتاج إلى رقم منفذ في العنوان.")),
    "MANY_SUBDOMAINS": _e(
        K.SUSPICIOUS,
        ("Very long chain of subdomains", "The real domain {domain} is pushed to the end of a long name.",
         "On a phone, a long name can hide the part that shows the real owner."),
        ("سلسلة طويلة من النطاقات الفرعية", "النطاق الحقيقي {domain} يأتي في نهاية اسم طويل.",
         "على الهاتف قد يخفي الاسم الطويل الجزء الذي يوضح المالك الحقيقي.")),
    "ACCOUNT_WORDS_IN_URL": _e(
        K.SUSPICIOUS,
        ("Account-related words in an unverified link", "The link contains words such as 'login', 'verify' or 'update'.",
         "Weak evidence on its own, because real login pages use the same words."),
        ("كلمات متعلقة بالحسابات في رابط غير موثق", "الرابط يحتوي على كلمات مثل login أو verify أو update.",
         "دليل ضعيف وحده، لأن صفحات الدخول الحقيقية تستخدم نفس الكلمات.")),
}

ACTIONS: dict[str, dict[str, str]] = {
    "DONT_SHARE": {
        "en": "Do not send or enter any code, PIN, password or card details.",
        "ar": "لا ترسل ولا تُدخل أي كود أو رقم سري أو كلمة مرور أو بيانات بطاقة."},
    "DONT_CLICK": {
        "en": "Do not open the link. Type the institution's address yourself or use its official app.",
        "ar": "لا تفتح الرابط. اكتب عنوان المؤسسة بنفسك أو استخدم تطبيقها الرسمي."},
    "DONT_CALL": {
        "en": "Do not call or message the number in the text. Use the number printed on your card or shown in the official app.",
        "ar": "لا تتصل بالرقم المكتوب في الرسالة. استخدم الرقم المطبوع على بطاقتك أو الموجود في التطبيق الرسمي."},
    "DONT_PAY": {
        "en": "Do not pay or transfer money because of this message.",
        "ar": "لا تدفع ولا تحوّل أي أموال بسبب هذه الرسالة."},
    "CONTACT_OFFICIAL": {
        "en": "Check the claim yourself in the official app, at a branch, or through the official hotline.",
        "ar": "تأكد بنفسك من التطبيق الرسمي أو الفرع أو الخط الساخن الرسمي."},
    "KEEP_CODE": {
        "en": "Keep the code to yourself. If you did not request it, contact the institution through its official channel.",
        "ar": "احتفظ بالكود لنفسك. إذا لم تطلبه فتواصل مع المؤسسة من خلال قناتها الرسمية."},
    "IF_SHARED": {
        "en": "If you already shared details or paid, call your bank now on its official hotline.",
        "ar": "إذا كنت قد أرسلت بياناتك أو دفعت بالفعل، فاتصل ببنكك فورًا على الخط الساخن الرسمي."},
    "STAY_CAREFUL": {
        "en": "No strong indicator was found, but stay careful: this check cannot prove that a message is genuine.",
        "ar": "لم نجد مؤشرًا قويًا، لكن كن حذرًا: هذا الفحص لا يثبت أن الرسالة حقيقية."},
    "VERIFY_FIRST": {
        "en": "Treat the message as unverified until you confirm it through a channel you already trust.",
        "ar": "اعتبر الرسالة غير موثقة حتى تتأكد منها من خلال قناة تثق بها."},
}

RULE_REASONS: dict[str, dict[str, str]] = {
    "H1": {"en": "It asks you to send secret information, which banks do not do.",
           "ar": "تطلب منك إرسال بيانات سرية، والبنوك لا تفعل ذلك."},
    "H2": {"en": "It speaks for an institution, its link does not lead to a verified official domain, and it uses a threat or asks for account data.",
           "ar": "تتحدث باسم مؤسسة، ورابطها لا يؤدي إلى نطاق رسمي موثق، وتستخدم التهديد أو تطلب بيانات الحساب."},
    "H3": {"en": "The link is built to look like an official address but opens a different site.",
           "ar": "الرابط مصمم ليبدو كعنوان رسمي لكنه يفتح موقعًا مختلفًا."},
    "H4": {"en": "A domain that resembles an official one is combined with pressure or a request.",
           "ar": "نطاق يشبه نطاقًا رسميًا مع ضغط أو طلب."},
    "H5": {"en": "It speaks for an institution, threatens or asks for something, and sends you to an unregistered phone number.",
           "ar": "تتحدث باسم مؤسسة وتهدد أو تطلب شيئًا وتوجهك إلى رقم غير مسجل."},
    "H6": {"en": "It promises money or a prize and asks for a payment or account data.",
           "ar": "تعد بأموال أو جائزة وتطلب دفع مبلغ أو بيانات حساب."},
    "M1": {"en": "It names an institution, but its link could not be tied to that institution.",
           "ar": "تذكر مؤسسة، لكن لم يمكن ربط الرابط بهذه المؤسسة."},
    "M2": {"en": "The link has a suspicious structure, with no other strong indicator.",
           "ar": "بنية الرابط مشبوهة دون مؤشر قوي آخر."},
    "M3": {"en": "Several suspicious indicators appear together.",
           "ar": "ظهرت عدة مؤشرات مشبوهة معًا."},
    "M4": {"en": "It asks for something sensitive and includes a link that could not be verified.",
           "ar": "تطلب شيئًا حساسًا وتحتوي على رابط لم يمكن التحقق منه."},
    "M5": {"en": "The text tries to manipulate or evade automated checks.",
           "ar": "النص يحاول التلاعب بالفحص الآلي أو تجنبه."},
    "U1": {"en": "There is too little readable content to analyze.",
           "ar": "المحتوى المقروء قليل جدًا للتحليل."},
    "U2": {"en": "The text is mostly in a language or script this system does not support.",
           "ar": "معظم النص بلغة أو حروف لا يدعمها النظام."},
    "U3": {"en": "It contains a link whose owner could not be verified, and there is not enough other evidence.",
           "ar": "تحتوي على رابط لم يمكن التحقق من صاحبه، ولا توجد أدلة أخرى كافية."},
    "U4": {"en": "Only one meaningful indicator was found, which is not enough to decide.",
           "ar": "وُجد مؤشر واحد مهم فقط، وهذا غير كافٍ للحكم."},
    "L1": {"en": "Its links lead to registered official domains and no strong indicator was found.",
           "ar": "روابطها تؤدي إلى نطاقات رسمية مسجلة ولم يوجد مؤشر قوي."},
    "L2": {"en": "No meaningful suspicious indicator was found in the message.",
           "ar": "لم يوجد مؤشر مشبوه مهم في الرسالة."},
}

CONFIDENCE_REASONS: dict[str, dict[str, str]] = {
    "DIRECT": {"en": "The deciding evidence is quoted directly from the message or link.",
               "ar": "الدليل الحاسم مقتبس مباشرة من الرسالة أو الرابط."},
    "HIDDEN_DESTINATION": {"en": "A link's real destination could not be checked.",
                           "ar": "لم يمكن فحص الوجهة الحقيقية لأحد الروابط."},
    "UNKNOWN_OWNER": {"en": "A link's owner is not in the registry.",
                      "ar": "صاحب أحد الروابط غير موجود في السجل."},
    "SHORT_TEXT": {"en": "The message is very short.", "ar": "الرسالة قصيرة جدًا."},
    "RULES_CAN_MISS": {"en": "The rules can miss new or unusual wording, so 'nothing found' is weaker than a direct finding.",
                       "ar": "القواعد قد لا تكتشف الصيغ الجديدة، لذلك «لم نجد شيئًا» أضعف من دليل مباشر."},
    "PROVISIONAL": {"en": "The registry entry used here has not been confirmed by a team member yet.",
                    "ar": "بيانات السجل المستخدمة هنا لم يؤكدها أحد أعضاء الفريق بعد."},
    "NOT_ENOUGH": {"en": "The available evidence is not enough for a risk level.",
                   "ar": "الأدلة المتاحة غير كافية لتحديد مستوى الخطر."},
    "INDICATORS_ONLY": {"en": "The result rests on indicators, which can also appear in legitimate messages.",
                        "ar": "النتيجة تعتمد على مؤشرات قد تظهر أيضًا في رسائل سليمة."},
}

TEMPLATE_TEXT: dict[str, dict[str, str]] = {
    "summary": {"en": "Risk level: {level}. {reason}", "ar": "مستوى الخطر: {level}. {reason}"},
    "uncertainty": {
        "en": "This is an automated check of the wording and of any link's text. Links are never opened, the sender was not verified, and no threat-intelligence service was used.",
        "ar": "هذا فحص آلي لصياغة الرسالة ولنص أي رابط فيها. لا تُفتح الروابط أبدًا، ولم يتم التحقق من المرسل، ولم تُستخدم أي خدمة لمعلومات التهديدات."},
}

LEVELS_AR = {"Low": "منخفض", "Medium": "متوسط", "High": "مرتفع", "Unknown": "غير معروف"}
SCAM_TYPES_AR = {
    "Bank impersonation": "انتحال صفة بنك أو مؤسسة",
    "Request for secret information": "طلب بيانات سرية",
    "Prize or advance-fee scam": "احتيال جوائز أو رسوم",
    "Call-back scam": "احتيال عبر الاتصال",
    "Suspicious link": "رابط مشبوه",
    "General suspicious message": "رسالة مشبوهة",
    "No scam pattern detected": "لم يُكتشف نمط احتيال",
    "Could not be determined": "تعذر التحديد",
}
