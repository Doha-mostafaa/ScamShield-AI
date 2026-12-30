import pytest

from scamshield.normalize import fold, hidden_splitters, strip_hidden


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("إيقاف الحسابِ", "ايقاف الحساب"),
        ("بطاقة ٢٤ ساعة", "بطاقه 24 ساعه"),
        ("عاااااجل", "عاجل"),
        ("حـســاب", "حساب"),
        ("ＯＴＰ", "otp"),
        ("don’t", "don't"),
        ("a   b\n\n c", "a b\nc"),
    ],
)
def test_fold(raw, expected):
    assert fold(raw).text == expected


def test_match_maps_back_to_the_original_text():
    raw = "تنبيه: تم إيقـاف\u200b حسابَك الآن"
    folded = fold(raw)
    start = folded.text.index("حسابك")
    a, b = folded.original_span(start, start + 5)
    assert raw[a:b] == "حسابَك"


def test_hidden_character_inside_a_word_is_found_and_removed():
    raw = "ح\u200bساب"
    assert hidden_splitters(raw) == [1]
    assert fold(raw).text == "حساب"


def test_hidden_character_between_tokens_becomes_a_space():
    assert hidden_splitters("100\u200bجنيه") == []
    assert fold("100\u200bجنيه").text == "100 جنيه"


def test_arabic_joiner_is_normal_typography():
    raw = "لأ\u200cمره"
    assert hidden_splitters(raw) == []
    assert fold(raw).text == "لامره"


def test_direction_marks_are_not_suspicious():
    raw = "\u200fالبنك\u200f CIB"
    assert hidden_splitters(raw) == []
    assert strip_hidden(raw).text == "البنك CIB"


def test_empty():
    assert fold("").text == ""
