"""defs#source (lexicons 1.1.0; role client 1.2.0): sources validate on every current record
type, and a malformed one is caught. What publishes is in strip-cases.json."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "string"))
from app.lexicon import LexiconRegistry  # noqa: E402
from app.strip import strip_bead, strip_public  # noqa: E402
CURRENT = ["bead", "annotation", "strand", "creative.profile", "creative.work",
           "creative.connection", "offer", "place.profile", "place.lineup"]

GOOD = [
    {"role": "source", "type": "pressRelease", "name": "Gallery press release",
     "uri": "https://gallery.example/press", "license": "CC-BY-4.0",
     "retrievedAt": "2026-12-10T09:00:00Z"},
    {"role": "via", "type": "socialPost",
     "record": {"uri": "at://did:plc:friend1/com.cultureblocs.bead/3l2", "cid": "bafyrei123"}},
    {"role": "via", "type": "person", "did": "did:plc:alexpublic", "name": "Alex"},
    {"role": "hearsay", "type": "carrierPigeon", "name": "unknown values are advisory"},
]


@pytest.fixture(scope="module")
def reg():
    r = LexiconRegistry()
    r.load_dir(ROOT / "lexicons")
    return r


@pytest.mark.parametrize("short", CURRENT)
def test_every_current_record_type_declares_optional_sources(reg, short):
    main = reg.docs[f"com.cultureblocs.{short}"]["defs"]["main"]["record"]
    assert main["properties"]["sources"]["items"]["ref"] == "com.cultureblocs.defs#source"
    assert "sources" not in main.get("required", [])


@pytest.mark.parametrize("short", ["venue.profile", "venue.lineup", "venue.listing"])
def test_deprecated_types_do_not_grow_sources(reg, short):
    assert "sources" not in reg.docs[f"com.cultureblocs.{short}"]["defs"]["main"]["record"]["properties"]


def bead(**extra):
    return {"$type": "com.cultureblocs.bead", "createdAt": "2026-12-11T10:00:00Z",
            "kind": "visit", "note": "Late opening.", **extra}


def test_sources_validate_and_a_bead_without_them_still_does(reg):
    assert reg.validate_record("com.cultureblocs.bead", bead(sources=GOOD)) == []
    assert reg.validate_record("com.cultureblocs.bead", bead()) == []


# (The validators check only the datetime and did formats, so a bad `uri`
# is not caught here; that is true of every uri field, not just sources.)
@pytest.mark.parametrize("bad", [
    {"did": "not-a-did", "name": "x"},
    {"retrievedAt": "yesterday", "name": "x"},
    {"record": {"cid": "no uri"}},
    {"name": "x" * 301},
])
def test_malformed_sources_are_caught(reg, bad):
    assert reg.validate_record("com.cultureblocs.bead", bead(sources=[bad])) != []


def test_stripped_output_still_validates(reg):
    """What the strip publishes is a valid record: it never adds a field."""
    out = strip_bead(bead(sources=GOOD + [{"role": "via", "name": "a friend"}]))
    assert len(out["sources"]) == len(GOOD)
    assert reg.validate_record("com.cultureblocs.bead", out) == []
    lineup = strip_public({"$type": "com.cultureblocs.place.lineup",
                           "event": {"uri": "at://did:plc:v/community.lexicon.calendar.event/1"},
                           "createdAt": "2026-12-11T10:00:00Z", "sources": GOOD})
    assert lineup["sources"] == strip_bead(bead(sources=GOOD))["sources"]


CLIENT = {"role": "client", "type": "app", "name": "Auracles",
          "uri": "https://auracles.example", "did": "did:web:auracles.example"}


def test_client_role_and_app_type_are_known_values(reg):
    src = reg.docs["com.cultureblocs.defs"]["defs"]["source"]["properties"]
    assert "client" in src["role"]["knownValues"]
    assert "app" in src["type"]["knownValues"]


def test_a_client_source_validates_and_keeps_its_role_through_the_strip(reg):
    profile = {"$type": "com.cultureblocs.creative.profile", "name": "An Artist",
               "createdAt": "2026-12-18T10:00:00Z", "sources": [CLIENT]}
    assert reg.validate_record("com.cultureblocs.creative.profile", profile) == []
    out = strip_public(profile)
    assert out["sources"] == [CLIENT]
    assert reg.validate_record("com.cultureblocs.creative.profile", out) == []
    assert strip_bead(bead(sources=[CLIENT]))["sources"] == [CLIENT]
