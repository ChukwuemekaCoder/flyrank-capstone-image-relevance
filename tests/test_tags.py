import pytest
from conftest import GOOD_TAGS
from pydantic import ValidationError

from app.services.tags import ImageTags


def test_a_good_answer_is_accepted():
    assert ImageTags.model_validate(GOOD_TAGS).subject == "red fox"


@pytest.mark.parametrize(
    "change",
    [
        {"subject": "   "},
        {"category": "mammal"},
        {"attributes": []},
        {"confidence": 1.2},
        {"confidence": "0.9"},
        {"caption": "x" * 301},
        {"extra": "field"},
    ],
)
def test_a_bad_answer_is_refused(change):
    with pytest.raises(ValidationError):
        ImageTags.model_validate(GOOD_TAGS | change)


def test_a_missing_field_is_refused():
    with pytest.raises(ValidationError):
        ImageTags.model_validate({"subject": "red fox"})
