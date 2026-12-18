# Changelog: com.cultureblocs lexicons

All notable changes to the lexicon package in this directory. The version is
in `VERSION`; each release is tagged `lexicons-vX.Y.Z` in this repository.

Versioning follows semver, read for schemas:

- **MAJOR**: a change that makes existing valid records invalid, or changes
  what a field means (removing or renaming a field, a new required field,
  narrowing a type, a tighter limit). ATProto lexicons should almost never do
  this; publish a new NSID instead.
- **MINOR**: a new NSID, a new optional field, a new def, a new `knownValues`
  entry, or a deprecation.
- **PATCH**: descriptions and documentation only; no change to what validates.

## [1.2.0] - 2026-12-18

Lets a source name the app a record was written and published with. Minor:
two new `knownValues` entries on `defs#source`; every 1.1.0 record is still
valid.

### Added

- **role `client`** on `com.cultureblocs.defs#source`: the app or service the
  author used to write and publish the record, e.g. Auracles for a creative
  profile, or Orbal for a gig check-in.
  - **It is a claim** made by that app, not proof. The proof of authorship is
    still the author's DID and repo signature.
  - **An app can be both.** If it also supplied the data (a prefilled name,
    bio and profile link), it gets two entries, one `source` and one `client`.
  - **One client at a time.** An app that edits a record replaces any other
    `client` entry with its own; `source` entries stay while their data does.
- **type `app`**: the source is software or a service, normally with role
  `client`.

### Readers and publishers

- **Readers on 1.1.0** treat an unknown role as `source`, so they show
  "source: Auracles". That is close enough to be harmless.
- **The publish strip now lets `client` through.** Before this change,
  `string/app/strip.py` and `sdk/js/strip.js` rewrote any role they did not
  know to `source`. Consumers that vendor `strip.js` (Loom) need the new copy
  as well as the lock bump.
- **Unchanged:** the person rule, and `defs#provenance`, which stays
  local-only. Device ids and mint ids never publish.

## [1.1.0] - 2026-12-11

Adds sources: where a record's information came from, and who or what passed
it on. Minor: one new def and one new optional field; every 1.0.0 record is
still valid.

### Added

- `com.cultureblocs.defs#source`. One source of information:
  - **`role`**: `source` (where it originated: a press release, the venue's own site, a catalogue) or `via` (who or what passed it on: a mailing list, a friend's post, an aggregator). Readers treat any other value as `source`.
  - **`type`**: known values `website`, `publication`, `pressRelease`, `mailingList`, `socialPost`, `broadcast`, `dataset`, `record`, `organisation`, `person`, `firsthand`.
  - **Where it is:** `name`, `uri`, `record` (a `#strongRef` to an ATProto record) and `did`. Give at least one of `uri`, `record`, `did` or `name`.
  - **Terms and context:** `license` (an SPDX id or a URL), `retrievedAt` and `note`.
- **`sources`**: an optional array of up to 20 `#source` entries, on every current record type:
  - `bead`, `annotation` and `strand`;
  - `creative.profile`, `creative.work` and `creative.connection`;
  - `place.profile`, `place.lineup` and `offer`.

  The deprecated `venue.*` types don't get it. Nor does the vendored `community.lexicon.calendar.event`, which this package can't change. An event's sources belong on its `place.lineup`, or on the bead that links to it.

### Publishing rule

A person is named only by DID. The publish strip (`string/app/strip.py` and
`sdk/js/strip.js`) drops two kinds of source:
- a `person` source without a valid DID;
- a bare name with no type, uri or record.

Either may be a private individual. "Via a friend" stays on the author's own
String unless the friend has a public account.

## [1.0.0] - 2026-12-05

First versioned release. Records the lexicons as they stood on `main` after
the 6 November 2026 change (commit 1847555), with no schema changes. Until
now the files were copied into other repos by hand; from this version,
consumers pin a tag and run `scripts/sync_lexicons.py` instead.

### Record types

| NSID | Key | Status |
|---|---|---|
| `com.cultureblocs.bead` | tid | current |
| `com.cultureblocs.annotation` | tid | current |
| `com.cultureblocs.strand` | tid | current |
| `com.cultureblocs.creative.profile` | `self` | current |
| `com.cultureblocs.creative.work` | tid | current |
| `com.cultureblocs.creative.connection` | tid | current |
| `com.cultureblocs.place.profile` | any | current |
| `com.cultureblocs.place.lineup` | tid | current |
| `com.cultureblocs.offer` | tid | current |
| `com.cultureblocs.venue.profile` | `self` | **deprecated**: use `place.profile` with `spaceTypes` including `venue` |
| `com.cultureblocs.venue.lineup` | tid | **deprecated**: use `place.lineup` (`venue` renamed `place`) |
| `com.cultureblocs.venue.listing` | tid | **deprecated** (retired 2026-08-05): publish `community.lexicon.calendar.event` |

Deprecated schemas stay in the package so existing records still resolve and
validate. Do not write new records with them.

### Shared definitions

`com.cultureblocs.defs`: `#ref` (facet-style reference), `#externalId`
(ISNI, ORCID, Wikidata, VIAF, MusicBrainz, ISRC, GSS, LAU and others),
`#areaRef` (a named area, never coordinates), `#placeRef`, `#imageRef`,
`#creditRef`, `#presentation` and the other defs in the file.
`#workRef` is **deprecated**: use `#ref` with type `work`.

### Vendored, not ours

Copied unchanged so records that use them validate. See
`community/README.md`. Do not edit them here.

- `community.lexicon.calendar.event`, `community.lexicon.calendar.rsvp`
- `community.lexicon.location.address`, `.fsq`, `.geo`, `.hthree`
- `com.atproto.repo.strongRef`

### History before versioning

- 2026-11-06: `place.profile`, `place.lineup`, `offer`, `defs#areaRef`,
  `gss`/`lau` external id schemes, `place` ref type, `creative.profile`
  `basedIn`/`activeIn`; `venue.profile` and `venue.lineup` deprecated.
- 2026-10-20: `creative.connection` gains the `curated` relationship.
- 2026-09-14: `defs#ref`, refs on bead, strand and annotation, bead
  presentation; `workRef` deprecated.
- 2026-08-18: `com.atproto.repo.strongRef` vendored so RSVPs validate.
- 2026-08-15: shared `defs#imageRef` with alt text and aspect ratio.
- 2026-08-12: images on `creative.work`.
- 2026-08-05: adopt `community.lexicon.calendar.event`; `venue.listing` retired.
- 2026-07-27: CreativeID (`creative.*`) and `venue.*` lexicons.
- 2026-07-17: first bead, annotation and strand lexicons.
