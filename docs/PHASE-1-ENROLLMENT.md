# Phase 1: isolated self-declared enrollment

Development foundation only. No OAuth, game ownership verification, moderator
approval, membership enforcement, recovery, unregister, migration or deployment.

## Boundaries

- New receiver/enrollment.py provides /enroll only, with no server entrypoint.
  Use only synthetic databases and loopback test listeners.
- init_enrollment_test_db refuses every existing path. It creates a versioned
  disposable schema, not an upgrade of legacy data.
- Both handler families reject the other schema. Legacy /claim behavior and
  HTTP identifiers remain unchanged on legacy databases.
- Generic claim_codes are never read by /enroll. Legacy code issuance cannot
  bypass enrollment constraints because the legacy handler rejects this schema.
- Existing clients still use /claim; switching the client requires a later phase.

## Identity and authorization

Principal is an internal identity container supplied by a future trusted Discord
browser-authentication adapter. Constructing it is NOT authentication, membership
verification, or evidence of game ownership. There is no public issuance route.
Synthetic principals in tests establish no real identity.

issue_authorization stores only a code hash, Discord/guild IDs, exact name/realm,
purpose=enroll, session reference, UTC timestamps and eventual consumption.
The session reference is matched exactly but is NOT cryptographic device/session
authentication. The future adapter must supply secure session binding.
Redemption ignores caller-supplied identity/membership/ownership assertions.

Exact Unicode code-point matching remains unchanged. No case folding,
normalization, realm aliasing or ownership assertions are introduced.

## Atomic redemption

BEGIN IMMEDIATE serializes validation, duplicate/reservation checks, quota count,
character binding, private visibility, registration insertion, code consumption,
old-token revocation and new-token hashing. Reply only after commit.
Failures roll back all writes; unsuccessful checks leave authorizations unused.

Existing cases keep 400 invalid_request, 403 invalid_claim/claim_expired/
already_claimed, and 409 claim_already_used. New cases are 403
claim_character_mismatch and character_limit_reached. Session/purpose mismatch
is invalid_claim. Database failure returns a generic 503; no secrets in logs.

The five-slot count UNIONs legacy claimed_by ownership with active registration
character IDs, so it neither ignores legacy-owned rows nor double-counts new rows.
Existing owners above five retain all data but cannot add another registration.
Issued authorizations do not reserve slots. Concurrent redemption is authoritative.
The aggregate quota is enforced by this transaction, not a row CHECK constraint.

## Data preservation and future lifecycle

Already-owned characters are rejected without changing any owner, ID, token,
level, timestamp or visibility. An existing unclaimed character retains its ID,
class, level and timestamp; successful new enrollment explicitly sets privacy to 0.
New database character defaults are private too.

character_registrations has one row per character, immutable original_owner,
registered_at and nullable unregistered_at. Its primary key prevents competing
registrations, owner changes and history deletion are rejected by triggers.
Inactive history reserves the character for the original owner; Phase 1 rejects
all re-enrollment of reserved characters, including the same owner. There is no
unregister or ownership-release API. Future original-owner reactivation is separate
work; cross-account transfer is not permitted.

An inactive registration does not consume a slot, even if its historical
claimed_by projection remains. Visibility and guild membership do not affect slots.
No current operation makes a registration inactive.

## Compatibility and remaining work

Schema validation compares definitions and version and fails closed on legacy,
partial or unsupported schemas. It never alters an existing database.
Legacy-shaped owned rows in synthetic versioned fixtures represent future
preserved data; no migration/backfill has been performed.

Historical visibility remains untouched for already-owned rows. A historical
public flag is not explicit consent; future presentation needs independent
consent metadata before publication.

The copy-only migrator and legacy admin tools are not compatible with this new
schema and must not be used on it without separate review. No migration tooling
or production configuration was changed.

Future phases must implement browser OAuth/session security, same-account
recovery (new token revokes all previous tokens), lost-response recovery,
membership departure/rejoin, visibility opt-in, monotonic updates and authenticated
unregister preserving reservation/history. None is claimed to work here.
