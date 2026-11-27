import json
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from hypothesis import given, strategies as st

from mergelens.bench.manifest import CaseRecord, append_case, read_manifest


VALID_CASE = {
    "case_id": "case-1",
    "source": "local fixture",
    "source_revision": "dataset revision",
    "project": "example",
    "fixed_commit": "fixed revision",
    "buggy_commit": "buggy revision",
    "python_version": " Python 3.12 preview ",
    "lockfile_hash": "lockfile fingerprint",
    "image_digest": "image identifier",
    "reverse_patch_applies": True,
    "stable_count": 8,
    "flaky_count": 0,
    "baseline_failing_count": 1,
    "preexisting_count": 7,
    "status": "accepted",
    "exclusion_reason": None,
}
IDENTITY_FIELDS = (
    "case_id",
    "source",
    "source_revision",
    "project",
    "fixed_commit",
    "buggy_commit",
)
ENVIRONMENT_FIELDS = ("python_version", "lockfile_hash", "image_digest")
COUNT_FIELDS = ("stable_count", "flaky_count", "baseline_failing_count", "preexisting_count")
NULLABLE_IF_EXCLUDED = (*ENVIRONMENT_FIELDS, "reverse_patch_applies", *COUNT_FIELDS)
EXPECTED_REASONS = (
    "install failed",
    "patch did not apply",
    "no failing test",
    "suite unstable",
    "timeout",
)


def make_case(**changes):
    return CaseRecord(**(VALID_CASE | changes))


def test_valid_accepted_case_has_exact_fields_and_preserves_string_values():
    assert asdict(make_case()) == VALID_CASE


@pytest.mark.parametrize("reason", EXPECTED_REASONS)
def test_allows_each_exclusion_reason(reason):
    assert make_case(status="excluded", exclusion_reason=reason).exclusion_reason == reason


def test_excluded_case_allows_unavailable_environment_and_reproduction_values():
    unavailable = dict.fromkeys(NULLABLE_IF_EXCLUDED)
    case = make_case(status="excluded", exclusion_reason=EXPECTED_REASONS[0], **unavailable)
    assert asdict(case) == VALID_CASE | unavailable | {
        "status": "excluded",
        "exclusion_reason": EXPECTED_REASONS[0],
    }


@pytest.mark.parametrize("reason", [None, "", "unknown reason", False, ["timeout"]])
def test_excluded_case_requires_a_known_reason(reason):
    with pytest.raises(ValueError, match="exclusion_reason"):
        make_case(status="excluded", exclusion_reason=reason)


def test_accepted_case_refuses_an_exclusion_reason():
    with pytest.raises(ValueError, match="exclusion_reason"):
        make_case(exclusion_reason=EXPECTED_REASONS[0])


def test_accepted_case_requires_successful_reverse_patch():
    with pytest.raises(ValueError, match="reverse_patch_applies.*accepted"):
        make_case(reverse_patch_applies=False)


@pytest.mark.parametrize("status", ["pending", "ACCEPTED", 1])
def test_rejects_unknown_status(status):
    with pytest.raises(ValueError, match="status"):
        make_case(status=status)


@pytest.mark.parametrize("field", VALID_CASE)
def test_every_field_is_required(field):
    incomplete = VALID_CASE.copy()
    del incomplete[field]
    with pytest.raises((TypeError, ValueError), match=field):
        CaseRecord(**incomplete)


@pytest.mark.parametrize("field", (*IDENTITY_FIELDS, "status"))
@pytest.mark.parametrize("status", ["accepted", "excluded"])
def test_rejects_null_required_fields(field, status):
    reason = EXPECTED_REASONS[0] if status == "excluded" else None
    changes = {"status": status, "exclusion_reason": reason, field: None}
    with pytest.raises(ValueError, match=field):
        make_case(**changes)


@pytest.mark.parametrize("field", NULLABLE_IF_EXCLUDED)
def test_accepted_case_refuses_unavailable_values(field):
    with pytest.raises(ValueError, match=field):
        make_case(**{field: None})


@pytest.mark.parametrize("field", (*IDENTITY_FIELDS, *ENVIRONMENT_FIELDS))
@pytest.mark.parametrize("value", ["", 123])
def test_strings_must_be_nonempty(field, value):
    with pytest.raises(ValueError, match=field):
        make_case(**{field: value})


@pytest.mark.parametrize("field", COUNT_FIELDS)
@pytest.mark.parametrize("value", [-1, False, True, 1.0, "1"])
def test_counts_must_be_nonnegative_integers(field, value):
    with pytest.raises(ValueError, match=field):
        make_case(**{field: value})


@pytest.mark.parametrize("value", [0, 1, 1.0, "true"])
def test_reverse_patch_applies_must_be_boolean(value):
    with pytest.raises(ValueError, match="reverse_patch_applies"):
        make_case(reverse_patch_applies=value)


@pytest.mark.parametrize(
    ("field", "value"),
    [("python_version", ""), ("image_digest", 123),
     ("stable_count", True), ("reverse_patch_applies", 0)],
)
def test_excluded_case_validates_values_that_are_present(field, value):
    with pytest.raises(ValueError, match=field):
        make_case(status="excluded", exclusion_reason=EXPECTED_REASONS[0], **{field: value})


def test_jsonl_round_trip_uses_stable_tdd_field_order(tmp_path):
    first_path = tmp_path / "first.jsonl"
    second_path = tmp_path / "second.jsonl"
    case = make_case(source="café\nfixture")

    append_case(first_path, case)
    append_case(second_path, case)

    lines = first_path.read_bytes().splitlines()
    assert len(lines) == 1
    assert list(json.loads(lines[0])) == list(VALID_CASE)
    assert first_path.read_bytes() == second_path.read_bytes()
    assert read_manifest(first_path) == [case]


def test_append_keeps_existing_bytes_and_rejects_duplicate_id(tmp_path):
    path = tmp_path / "manifest.jsonl"
    first = make_case()
    second = make_case(
        case_id="case-2", status="excluded", reverse_patch_applies=False,
        exclusion_reason="patch did not apply",
    )
    append_case(path, first)
    first_line = path.read_bytes()

    append_case(path, second)
    both_lines = path.read_bytes()
    assert both_lines.startswith(first_line)
    assert read_manifest(path) == [first, second]

    with pytest.raises(ValueError, match=f"duplicate.*{first.case_id}"):
        append_case(path, make_case(project="another project"))
    assert path.read_bytes() == both_lines


def test_append_preserves_valid_last_line_without_newline(tmp_path):
    path = tmp_path / "manifest.jsonl"
    original = json.dumps(VALID_CASE).encode("utf-8")
    path.write_bytes(original)
    second = make_case(case_id="case-2")

    append_case(path, second)

    assert path.read_bytes().startswith(original + b"\n")
    assert read_manifest(path) == [make_case(), second]


@pytest.mark.parametrize(
    ("bad_line", "detail"),
    [
        (b"{", ""),
        (b"", ""),
        (b"\xff", ""),
        (b"[]", "object"),
        (json.dumps(VALID_CASE | {"reverse_patch_applies": False}).encode(), "reverse_patch_applies"),
        (b'{"case_id": "case-1",' + json.dumps(VALID_CASE).encode()[1:], "duplicate JSON key.*case_id"),
        (rb'{"case\u005fid": "overridden",' + json.dumps(VALID_CASE).encode()[1:], "duplicate JSON key.*case_id"),
        (json.dumps(VALID_CASE | {"stable_count": True}).encode(), "stable_count"),
        (json.dumps(VALID_CASE | {"extra": 1}).encode(), "extra"),
        (json.dumps({k: v for k, v in VALID_CASE.items() if k != "source"}).encode(), "source"),
    ],
)
def test_invalid_line_reports_its_number_and_prevents_append(tmp_path, bad_line, detail):
    path = tmp_path / "manifest.jsonl"
    good_line = json.dumps(VALID_CASE).encode("utf-8")
    original = b"\n".join((good_line, bad_line, good_line, b""))
    path.write_bytes(original)

    with pytest.raises(ValueError, match=rf"line 2\b.*{detail}"):
        read_manifest(path)
    with pytest.raises(ValueError, match=r"line 2\b"):
        append_case(path, make_case(case_id="case-2"))
    assert path.read_bytes() == original


def test_duplicate_existing_case_id_reports_its_line_and_rejects_append(tmp_path):
    path = tmp_path / "manifest.jsonl"
    rows = [
        VALID_CASE,
        VALID_CASE | {"case_id": "case-2"},
        VALID_CASE | {"project": "another project"},
    ]
    original = "".join(json.dumps(row) + "\n" for row in rows).encode("utf-8")
    path.write_bytes(original)

    detail = r"line 3: duplicate case_id: 'case-1'"
    with pytest.raises(ValueError, match=detail):
        read_manifest(path)
    with pytest.raises(ValueError, match=detail):
        append_case(path, make_case(case_id="case-3"))
    assert path.read_bytes() == original


@st.composite
def valid_cases(draw):
    strings = st.text(min_size=1)
    status = draw(st.sampled_from(("accepted", "excluded")))
    fields = {field: draw(strings) for field in IDENTITY_FIELDS}
    other_values = dict.fromkeys(ENVIRONMENT_FIELDS, strings) | {
        "reverse_patch_applies": st.booleans() if status == "excluded" else st.just(True)
    } | dict.fromkeys(COUNT_FIELDS, st.integers(min_value=0))
    for field, strategy in other_values.items():
        fields[field] = draw(st.none() | strategy if status == "excluded" else strategy)
    fields["status"] = status
    fields["exclusion_reason"] = (
        draw(st.sampled_from(EXPECTED_REASONS)) if status == "excluded" else None
    )
    return CaseRecord(**fields)


@given(case=valid_cases())
def test_any_valid_case_survives_write_and_read(tmp_path_factory, case):
    with TemporaryDirectory(dir=tmp_path_factory.getbasetemp()) as directory:
        path = Path(directory) / "manifest.jsonl"
        append_case(path, case)
        assert read_manifest(path) == [case]
