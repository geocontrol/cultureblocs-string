"""Sources in the String itself (lexicons 1.1.0): the API stores and edits
them, the network import keeps the ones the strip withheld, and the
record-writing scripts take --source and --via."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "string"))
sys.path.insert(0, str(ROOT / "sdk" / "python"))
from app.pds_import import _merged  # noqa: E402
from cultureblocs_sources import parse_source, sources_from_args  # noqa: E402

BEAD = "com.cultureblocs.bead"
PRESS = {"role": "source", "type": "pressRelease", "name": "Gallery press release",
         "uri": "https://gallery.example/press", "license": "CC-BY-4.0",
         "retrievedAt": "2026-12-10T09:00:00Z"}
NEIGHBOUR = {"role": "via", "type": "person", "name": "A neighbour"}
LIST = {"role": "via", "type": "mailingList", "name": "Gallery mailing list"}


def ingest(client, key, **fields):
    body = {"$type": BEAD, "createdAt": "2026-12-11T10:00:00Z", "kind": "visit", "note": "Late opening.", **fields}
    rec = {"dedupeKey": key, "type": BEAD, "sourceApp": "test", "createdAt": body["createdAt"], "body": body}
    return client.post("/records", json={"records": [rec]}).json()["results"][0]


# -- the API -------------------------------------------------------------------

def test_a_bead_with_sources_is_stored_whole_private_ones_included(client):
    result = ingest(client, "s1", sources=[PRESS, NEIGHBOUR])
    assert result["status"] == "created", result
    got = client.get(f"/records/{result['id']}").json()
    assert got["body"]["sources"] == [PRESS, NEIGHBOUR]   # the String keeps what the strip withholds


def test_sources_are_added_replaced_and_removed_by_patch(client):
    rid = ingest(client, "s2")["id"]
    assert client.patch(f"/records/{rid}", json={"fields": {"sources": [LIST]}}).status_code == 200
    assert client.get(f"/records/{rid}").json()["body"]["sources"] == [LIST]
    client.patch(f"/records/{rid}", json={"fields": {"sources": [PRESS, LIST]}})
    assert client.get(f"/records/{rid}").json()["body"]["sources"] == [PRESS, LIST]
    client.patch(f"/records/{rid}", json={"fields": {"sources": None}})
    assert "sources" not in client.get(f"/records/{rid}").json()["body"]


@pytest.mark.parametrize("bad", [
    {"role": "via", "type": "person", "did": "not-a-did"},
    {"role": "source", "name": "x", "retrievedAt": "last Tuesday"},
    {"role": "source", "name": "x" * 301},
])
def test_a_malformed_source_is_refused(client, bad):
    result = ingest(client, "s3", sources=[bad])
    assert result["status"] == "invalid" and result["problems"]
    rid = ingest(client, "s4")["id"]
    assert client.patch(f"/records/{rid}", json={"fields": {"sources": [bad]}}).status_code == 422


def test_twenty_one_sources_are_too_many(client):
    assert ingest(client, "s5", sources=[LIST] * 21)["status"] == "invalid"


# -- the network import ----------------------------------------------------------

def bead(**fields):
    return {"$type": BEAD, "createdAt": "2026-12-11T10:00:00Z", "kind": "visit", "note": "Late opening.", **fields}


def test_import_unchanged_sources_keeps_the_strings_whole_list():
    held = bead(sources=[PRESS, NEIGHBOUR])
    assert _merged(held, bead(sources=[PRESS]))["sources"] == [PRESS, NEIGHBOUR]


def test_import_takes_the_networks_sources_and_keeps_the_withheld_ones():
    held = bead(sources=[PRESS, NEIGHBOUR])
    out = _merged(held, bead(sources=[PRESS, LIST]))    # another app added the mailing list
    assert out["sources"] == [PRESS, LIST, NEIGHBOUR]


def test_import_where_the_network_dropped_sources_keeps_only_the_withheld_ones():
    held = bead(sources=[PRESS, NEIGHBOUR])
    assert _merged(held, bead())["sources"] == [NEIGHBOUR]
    assert "sources" not in _merged(bead(sources=[PRESS]), bead())


def test_import_where_the_network_dropped_refs_keeps_the_private_refs():
    """The same rule for refs. Before, a network copy with no refs at all
    dropped the String's private person refs along with the public ones."""
    public = {"type": "work", "role": "subject", "descriptor": {"label": "Crash"},
              "externalIds": [{"scheme": "wikidata", "id": "Q1"}]}
    private = {"type": "person", "role": "mention", "descriptor": {"label": "My neighbour"}}
    assert _merged(bead(refs=[public, private]), bead())["refs"] == [private]


# -- the scripts -------------------------------------------------------------------

def test_parse_source_reads_name_link_type_licence():
    assert parse_source("Gallery press release|https://gallery.example/press|pressRelease|CC-BY-4.0") == {
        "role": "source", "type": "pressRelease", "name": "Gallery press release",
        "uri": "https://gallery.example/press", "license": "CC-BY-4.0"}
    assert parse_source("Gallery mailing list||mailingList", "via") == LIST
    assert parse_source(" Alex | did:plc:abc | person ", "via") == {"role": "via", "type": "person", "name": "Alex", "did": "did:plc:abc"}
    assert parse_source("|at://did:plc:f/com.cultureblocs.bead/1|socialPost", "via") == {
        "role": "via", "type": "socialPost", "record": {"uri": "at://did:plc:f/com.cultureblocs.bead/1"}}
    assert sources_from_args(["https"], ["Sam"]) == [{"role": "source", "name": "https"}, {"role": "via", "name": "Sam"}]
    for bad in ("", "||website", "a|b|c|d|e"):
        with pytest.raises(ValueError):
            parse_source(bad)


@pytest.mark.parametrize("script", ["mint.py", "creative.py", "venue.py"])
def test_each_script_offers_source_and_via(script):
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / script), "--help"], capture_output=True, text=True)
    assert "--source" in out.stdout and "--via" in out.stdout


def test_venue_refuses_sources_on_an_event():
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "venue.py"), "event", "--title", "x",
                          "--start", "2026-12-12T19:00:00Z", "--via", "List||mailingList"],
                         capture_output=True, text=True)
    assert out.returncode != 0 and "put them on its lineup" in out.stderr
