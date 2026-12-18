"""--source, --via and --client for the record-writing scripts (mint.py,
creative.py, venue.py): com.cultureblocs.defs#source, lexicons 1.2.0.

Each flag takes "name|link|type|licence", every part optional:

    --source "Gallery press release|https://gallery.example/press|pressRelease|CC-BY-4.0"
    --via "Gallery mailing list||mailingList"
    --via "Alex|did:plc:abc123|person"
    --via "|at://did:plc:abc/com.cultureblocs.bead/3l2|socialPost"

The link is a web address, or a DID (the account it came from or via), or an
at:// URI (a published record it came from). --source is where the
information originated; --via is who or what passed it on.

--client names the app or service the record was written with (role
`client`, type `app`), once per record, as "name|link":

    --client "Auracles|https://auracles.example"
    --client "Orbal|did:web:orbal.example"

The name is required; the link is a web address or the app's DID. Use it
when a script writes on behalf of an app; the scripts don't add one of their
own. Standard library.

Publishing keeps a person only with a DID, and drops a bare name with no
type or link: "--via Sam" is kept on the String and never published.
"""
from __future__ import annotations


def parse_source(text: str, role: str = "source") -> dict:
    """One "name|link|type|licence" as a defs#source. ValueError if empty."""
    parts = [p.strip() for p in str(text).split("|")]
    if len(parts) > 4:
        raise ValueError(f'too many parts in {text!r}: use "name|link|type|licence"')
    name, link, kind, licence = parts + [""] * (4 - len(parts))
    out: dict = {"role": "via" if role == "via" else "source"}
    if kind:
        out["type"] = kind
    if name:
        out["name"] = name
    if link.startswith("did:"):
        out["did"] = link
    elif link.startswith("at://"):
        out["record"] = {"uri": link}
    elif link:
        out["uri"] = link
    if licence:
        out["license"] = licence
    if not any(k in out for k in ("name", "uri", "did", "record")):
        raise ValueError(f'a source needs a name or a link: {text!r} ("name|link|type|licence")')
    return out


def parse_client(text: str) -> dict:
    """One "name|link" as a defs#source with role client. ValueError if it has no name."""
    parts = [p.strip() for p in str(text).split("|")]
    if len(parts) > 2:
        raise ValueError(f'too many parts in {text!r}: use "name|link"')
    name, link = parts + [""] * (2 - len(parts))
    if not name:
        raise ValueError(f'a client needs a name: {text!r} ("name|link")')
    out: dict = {"role": "client", "type": "app", "name": name}
    if link.startswith("did:"):
        out["did"] = link
    elif link.startswith("at://"):
        raise ValueError(f'a client link is a web address or a DID, not a record: {text!r}')
    elif link:
        out["uri"] = link
    return out


def sources_from_args(sources: list[str] | None, vias: list[str] | None,
                      client: str | None = None) -> list[dict]:
    """--source values, then --via values, then --client, as defs#source entries."""
    return ([parse_source(s, "source") for s in sources or []]
            + [parse_source(v, "via") for v in vias or []]
            + ([parse_client(client)] if client else []))


def add_source_args(parser) -> None:
    help_ = '"name|link|type|licence"; link may be a URL, a DID or an at:// record; repeatable'
    parser.add_argument("--source", action="append", help="where the information came from: " + help_)
    parser.add_argument("--via", action="append", help="who or what passed it on: " + help_)
    parser.add_argument("--client", help='the app this record was written with: "name|link", '
                        "link a URL or a DID; once")
