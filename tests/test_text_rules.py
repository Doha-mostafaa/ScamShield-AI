import re

import pytest

from scamshield import text_rules
from scamshield.normalize import fold


def codes(message, registry):
    return {h.code for h in text_rules.find_text_hits(fold(message).text, registry.lookup_phone)}


def test_arabic_patterns_are_written_in_folded_form():
    """A pattern containing أ إ آ ى ة ؤ ئ could never match folded text."""
    source = open(text_rules.__file__, encoding="utf-8").read()
    code_lines = [line for line in source.splitlines() if "r\"" in line or "rf\"" in line]
    offenders = [line for line in code_lines if re.search("[أإآىةؤئ]", line)]
    assert offenders == []


@pytest.mark.parametrize(
    "message",
    [
        "ابعتلنا الكود اللي وصلك",
        "ابعت رقمك السري",
        "محتاجين الرقم السري بتاع الكارت",
        "أرسل رمز التحقق الذي وصلك",
        "برجاء إرسال كلمة المرور",
        "Reply with your OTP",
        "Please send us your PIN now",
        "You need to send your password to continue",
        "Don't ignore this message: send your OTP to avoid suspension",
        "لا تتجاهل الرسالة، أرسل رمز التحقق فورا",
        "eb3atly el code",
    ],
)
def test_asking_to_send_a_secret(message, registry):
    assert "CREDENTIAL_SHARE_REQUEST" in codes(message, registry)


@pytest.mark.parametrize(
    "message",
    [
        "لا تشارك رمز OTP مع أي شخص",
        "البنك لن يطلب منك إرسال الرقم السري",
        "متشاركش الرقم السري مع حد",
        "Never share your PIN or password",
        "Do not send your OTP to anyone",
        "CIB will never ask you to share your PIN, password or OTP",
        "We will not ask you, by phone or SMS, to provide your password",
        "We will send you a verification code",
        "رمز التحقق الخاص بك هو 482913",
        "ابعتلي رقم الدكتور لو معاك",
        "Can you send me the lecture notes?",
    ],
)
def test_warnings_and_ordinary_messages_are_not_requests(message, registry):
    assert "CREDENTIAL_SHARE_REQUEST" not in codes(message, registry)


def test_finished_update_is_not_a_request(registry):
    assert "VERIFICATION_REQUEST" not in codes("تم تحديث بياناتك بنجاح", registry)
    assert "VERIFICATION_REQUEST" in codes("لم يتم تحديث بياناتك", registry)


def test_registered_hotline_is_not_an_unknown_number(registry):
    found = codes("For support call 19666", registry)
    assert "REGISTERED_PHONE" in found and "CALLBACK_REQUEST" not in found
    assert "CALLBACK_REQUEST" in codes("اتصل على 01012345678", registry)


def test_amounts_are_not_phone_numbers(registry):
    assert text_rules.find_phones(fold("الرصيد 12,345,678.90 جنيه").text) == []


@pytest.mark.parametrize("filler", ["ا" * 2000, "لا تشارك " * 220, "send " * 400, "card " * 400, "1 " * 1000, "account " * 250])
def test_rules_stay_fast_on_hostile_input(filler, registry):
    import time

    begin = time.perf_counter()
    codes(filler, registry)
    assert time.perf_counter() - begin < 2


@pytest.mark.parametrize(
    "message, code",
    [
        ("Pay 25000 EGP now to avoid court", "MONEY_REQUEST"),
        ("ادفع غرامة المرور 350 جنيه", "MONEY_REQUEST"),
        ("Your account has been hacked", "ACCOUNT_THREAT"),
        ("تم اختراق حسابك", "ACCOUNT_THREAT"),
        ("Earn 500 to 5000 daily from your phone", "UNREALISTIC_OFFER"),
        ("اكسب 500 جنيه يوميا من البيت", "UNREALISTIC_OFFER"),
    ],
)
def test_payment_threat_and_income_wording(message, code, registry):
    assert code in codes(message, registry)


@pytest.mark.parametrize(
    "message", ["تم خصم 500 جنيه من بطاقتك", "You paid 250 EGP at Carrefour", "I will pay you back on Sunday"]
)
def test_finished_payments_are_not_requests(message, registry):
    assert "MONEY_REQUEST" not in codes(message, registry)
