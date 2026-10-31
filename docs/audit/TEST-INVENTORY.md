# Full verification: test inventory

Date: 2026-10-31. Branch: `feature/v1.1.0`. Scope: current working tree, including pre-existing uncommitted changes. `PASS` means the stated **method** passed; a synthetic or static PASS does not establish live WoW Forever, staging, or installer compatibility. `BLOCKED` means a required environment/artifact was unavailable. `UNVERIFIED` means the specific behavior was not exercised. `FAIL` records an observed failed gate. Logs are local under `build/audit-20261031/` and are not committed.

| ID | Area and check | Method | Expected | Actual | Status | Deviation / recommended action |
| --- | --- | --- | --- | --- | --- | --- |
| A01 | GUI start and Setup onboarding | Qt unittest with fake backend (`test_qt_client.py`) | Setup opens without writes | Synthetic binding passed in full suite | PASS | Native interactive start still needs A16. |
| A02 | Discord login, logout, session and account view | Qt unittest plus local OAuth workflow | Explicit operations update view | Synthetic tests passed | PASS | Staging account test B01 remains. |
| A03 | Manual WoW installation choice and discovery | Qt/backend and detection unittests | Only validated paths accepted | Synthetic tests passed | PASS | Real installation detection unverified. |
| A04 | SavedVariables selection and character list | Qt/backend unittests with synthetic files | Valid data shown, unknown data refused | Synthetic tests passed | PASS | Real game file layout unverified. |
| A05 | Registration, unregister, five-character cap | Local OAuth/Qt unittests | Ownership and cap enforced | Synthetic tests passed | PASS | Staging confirmation B01 remains. |
| A06 | Manual sync and stable-write autosync | Qt/client and sync unittests | Valid updates only | Synthetic tests passed | PASS | No live background run. |
| A07 | Pause/resume, autostart and tray bindings | Qt/startup unittests | State and UI actions agree | Synthetic tests passed | PASS | Reboot and real tray behavior unverified. |
| A08 | Friendly errors and sensitive detail suppression | Qt error regression unittest | Generic unexpected error; no secret | Synthetic tests passed | PASS | Manual UI review still needed. |
| A09 | Offline and transient retry behavior | Local mocked client/receiver tests | Preserve data and recover | Synthetic tests passed | PASS | Actual staging outage not tested. |
| A10 | Concurrent operations / selection while busy | Qt and OAuth race tests | No conflicting operation | Synthetic tests passed | PASS | Native stress test still needed. |
| A11 | Close GUI during active operation | Static review only | No orphan work/data loss | No native close-under-load test | UNVERIFIED | Add disposable-account interactive test. |
| A12 | Real Discord login/logout and account view | Staging manual | Separate test account only | Staging identity/route not verified | BLOCKED | Provision isolated staging; no production calls. |
| A13 | Real WoW discovery and SavedVariables display | Disposable Windows account | Correct real layout, no writes | No trusted game/test profile available | BLOCKED | Use synthetic copy in disposable VM. |
| A14 | Reboot autostart, tray and background mode | Disposable Windows account | Correct lifecycle | No native test executed | BLOCKED | Run under separate standard account. |
| A15 | Repeated starts, mutex, shutdown during sync | Native executable test | One instance; clean exit | No current-source executable accepted | BLOCKED | Add explicit native checks after new build. |
| A16 | Current-source Qt normal GUI launch | Native interactive run | Opens and exits cleanly | Current build blocked; historical EXE stale | BLOCKED | Restore exact build environment, rebuild. |
| B01 | Staging OAuth2 and PKCE handoff | Real staging + test Discord account | Valid login and logout | No staging access/provisioning verified | BLOCKED | Approve isolated staging topology. |
| B02 | PKCE, state, issuer, callback replay | Local synthetic workflow tests | Reject tampering/replay | Tests passed | PASS | Does not prove provider behavior. |
| B03 | Expiry, logout, rotation, revocation | Local synthetic workflow tests | Old tokens/session rejected | Tests passed | PASS | Staging run needed. |
| B04 | DPAPI token roundtrip | Actual Windows API with synthetic tokens | Per-user encrypted roundtrip | Windows tests passed in interactive account | PASS | Separate test-account roundtrip remains. |
| B05 | Membership denial and five-character ownership | Local fake Discord/SQLite tests | Denied without mutation | Tests passed | PASS | Live Discord membership unverified. |
| B06 | Discord HTTP 403/429/503, timeout and malformed response | Mock transport tests and static review | Fail closed without registration | Mock tests passed for error classes | PASS | Exact live provider conditions not exercised. |
| B07 | Real Discord 403/429/503 and timeout | Staging/manual fault injection | Existing records retained | No staging fault injection | BLOCKED | Inject only against isolated staging. |
| B08 | HTTPS callback certificate and production isolation | Staging network inspection | Separate valid TLS route | No staging host/route checked | BLOCKED | Inspect approved staging route only. |
| C01 | Lua parser/runtime compatibility | Actual Lua runtime | `Tracker.lua` loads and executes | No Lua runtime found; 6 runtime tests skipped | BLOCKED | Run real Lua, then target game. |
| C02 | WoW Forever Lua version/build | Official game evidence | Exact version documented | Repository provides candidate interface 16001 only | UNVERIFIED | Confirm against installed target client or official documentation. |
| C03 | Standard Lua library use | Static review of `Tracker.lua` | Only target-supported functions | 5.1-style constructs observed; target version unknown | UNVERIFIED | Validate in target runtime. |
| C04 | UnitName, GetRealmName, UnitClass, UnitLevel | Actual WoW Forever client | Calls return expected data | Candidate calls only; no target execution | BLOCKED | Inspect in-game API and capture synthetic character. |
| C05 | CreateFrame, RegisterEvent, SetScript | Actual WoW Forever client | Frame and event handlers work | Candidate calls only; no target execution | BLOCKED | In-game event trace. |
| C06 | ADDON_LOADED, PLAYER_LOGIN, PLAYER_ENTERING_WORLD, PLAYER_LEVEL_UP | Actual WoW Forever client | Correct timing and level args | No target execution | BLOCKED | Test each event and repeated/missing/malformed cases. |
| C07 | New/existing database, realms and Unicode | Python fixture simulation | Other records preserved | Fixture tests passed | PASS | Real Lua test C01 remains. |
| C08 | Levels 1, 60, >60, downgrade and duplicates | Python fixture simulation | Reject invalid/regressive data | Fixture tests passed | PASS | Real Lua/game semantics unverified. |
| C09 | Unknown structure, occupied keys, extra fields | Static review and Python fixtures | Preserve unknown data | Guard and fixture tests passed | PASS | Verify with Lua runtime and game. |
| C10 | API errors, repeated events and recovery | Static review plus skipped Lua tests | Preserve last good snapshot | `pcall` present; runtime test skipped | UNVERIFIED | Run Lua harness and in-game tests. |
| C11 | Actual WoW Forever SavedVariables persistence | Real game save/logout/reload | Correct on-disk data | No game run | BLOCKED | Disposable game/test character only. |
| D01 | Installer payload and GuildOS boundary | Installer-safety unittests/static script | Exact app/addon allowlist | Tests passed | PASS | Native installation remains separate. |
| D02 | Per-user install path/no-admin design | Static Inno script review | `{localappdata}` and lowest privileges | Script declares these | PASS | Clean Windows acceptance not run. |
| D03 | Clean Windows 11 install without admin | Disposable VM | Correct files/path | No installer run | BLOCKED | Build approved candidate and test in VM. |
| D04 | Upgrade/reinstall preserves profile, DPAPI, settings | Disposable VM | Existing data remains | No native installer test | BLOCKED | Snapshot VM, use synthetic profile. |
| D05 | Uninstall keep/delete choices and cancel | Qt/Tk synthetic tests | Explicit choices only | Unit tests passed | PASS | Native installer uninstall still needed. |
| D06 | Interrupted install and rollback | Disposable VM | No foreign data loss | No native installer test | BLOCKED | Fault inject in disposable VM. |
| D07 | Modified/unknown file preservation | Installer/addon/profile safety tests | Refuse foreign targets | Synthetic negative tests passed | PASS | Filesystem race requires VM test. |
| D08 | Qt candidate accepted by installer builder | Static builder check | Valid Qt payload accepted | Builder explicitly rejects `client_type=Qt` | FAIL | Separate reviewed Qt installer integration required. |
| E01 | Fresh Qt candidate build from current source | Native build command | Lock passes then PyInstaller/test gates | Failed before build: extra Pillow 11.3.0 | FAIL | Recreate exact 14-package environment; no bypass. |
| E02 | Historical Qt candidate hash/provenance | Read-only local hash and provenance | Historical bytes match evidence | Hash matched recorded historical evidence | PASS | Current source validation failed; do not reuse for acceptance. |
| E03 | Current source vs historical candidate | `qt_provenance.validate_candidate` | Source hashes match | Rejected: Qt source snapshot missing or changed | FAIL | Rebuild from exact current source. |
| E04 | Frozen --version, --check-ui, --check-timezone | Native current-source EXE | Exit 0 and no profile write | 3 of 5 frozen tests skipped; no new EXE | BLOCKED | Run builder native acceptance. |
| E05 | Frozen --onboard and --uninstall-options | Native current-source EXE | UI opens; cancel exits nonzero | 2 of 5 frozen tests skipped | BLOCKED | Run in isolated Windows profile. |
| E06 | --background, normal GUI, repeated start, bad args | Native current-source EXE | Correct lifecycle/error | No native acceptance for these cases | BLOCKED | Add explicit native test cases. |
| E07 | `--timezone` requested command | Source CLI inspection | Requested command recognized | CLI provides `--check-timezone`; `--timezone` rejected | FAIL | Decide contract and align CLI/test documentation. |
| E08 | Missing files/dependencies and SmartScreen | Disposable VM/Defender | Graceful errors and trust review | No such acceptance run; no signed candidate | BLOCKED | Test approved signed candidate in VM. |
| E09 | Single-instance mutex | Source inspection | Only one normal instance | No mutex primitive found in `qt_client.py` | UNVERIFIED | Specify and test product requirement before acceptance. |
| F01 | Staging service, receiver and restart | Read-only staging inspection | Correct unit running | No verified host access | BLOCKED | Inspect approved staging only. |
| F02 | Staging SQLite integrity, registrations and token hashes | Read-only staging SQL | Integrity OK, no plaintext secrets | No staging DB access | BLOCKED | Query metadata/counts only, redact identifiers. |
| F03 | Enrollment authorizations, membership and rate limits | Read-only staging review | Controls active | Only source/synthetic tests available | BLOCKED | Inspect deployed config and synthetic account. |
| F04 | Staging HTTPS, logging and error behavior | Read-only staging inspection | Valid TLS and redacted logs | No staging route/log access | BLOCKED | Inspect approved staging route. |
| F05 | Staging deployment template consistency | Static docs/template review | OAuth service receives required secrets | `QT-STAGING-INVENTORY.md` records missing `LoadCredential` directives | FAIL | Review credential-delivery plan before provisioning. |
| G01 | DPAPI, plaintext refusal and synthetic integration | Windows API/unittest | Encrypted per-user store | Tests passed | PASS | Separate account isolation still needed. |
| G02 | OAuth validation, replay and rate limiting | Local synthetic tests/static review | Reject forged/replayed requests | Tests passed | PASS | Deployed controls unverified. |
| G03 | Path traversal, linked targets, addon ownership | Synthetic safety tests/static review | Refuse unknown or redirected paths | Tests passed | PASS | Native race testing remains. |
| G04 | HMAC and server/database permissions | Staging inspection | Correct key handling and OS ACLs | Deployment not inspected | BLOCKED | Review staging permissions and key model. |
| G05 | TLS and real token leakage in logs | Staging inspection | Valid cert; no secrets logged | No staging logs/cert reviewed | BLOCKED | Redacted staging inspection. |
| G06 | Signed update/installer trust | Artifact review | Independently trusted signature/hash | No signed current candidate/installer | UNVERIFIED | Define signing and independent verification gate. |
| H01 | All Python unittests | `.venv-qt-build` full discovery, isolated LOCALAPPDATA | All runnable tests pass | 416 run; 403 pass; 13 skip; 0 fail/error | PASS | Skips listed below. |
| H02 | Python syntax | AST parse 99 Python files | No syntax errors | 99 parsed | PASS | Does not execute modules. |
| H03 | Dependency consistency | `pip check` | No broken requirements | Passed | PASS | Exact build lock still fails E01. |
| H04 | Version and diff whitespace | Source read; `git diff --check` | Version 0.2.0, clean diff | Both passed | PASS | Existing working changes preserved. |
| H05 | Import coverage | Full unittest discovery | Tested imports resolve | Full discovery passed | PASS | Untested optional modules may remain. |
| H06 | Git accidental-file review | `git status --short` | No accidental distributable content | Untracked build venv, backups and design image present | UNVERIFIED | Review before any commit; preserve design image. |
| H07 | Lua and frozen-test skips | Full suite log | Critical skips investigated | 7 Lua + 6 frozen tests skipped | PASS | Their functional gates remain BLOCKED. |

## Skip accounting

The 13 skips are six Lua runtime tests in `test_addon_beta.py`, one Lua client-flow test in `test_addon_client_flow.py`, five native Qt command tests in `test_frozen_qt_commands.py`, and one legacy frozen Windows test in `test_frozen_windows.py`. They are **not** counted as functional PASS. The full suite used an explicitly isolated `LOCALAPPDATA` under `build/audit-20261031/`; the DPAPI tests still exercised the current interactive Windows identity with synthetic credentials. No separate Windows test account, real game, staging service or Discord provider was contacted.

## Individual unittest case IDs

These IDs enumerate every case in the 2026-10-31 full-suite run. PASS means executed and passed in that run; BLOCKED means unittest reported skipped for the stated missing runtime/artifact. The source log is uild/audit-20261031/full-unittest.log. This appendix is an execution index, separate from the 70 functional audit checks above.

| ID | Python unittest ID | Result |
| --- | --- | --- |
| U001 | test_addon_beta.AddonBetaTests.test_actual_lua_event_failure_survives_status_refresh | BLOCKED |
| U002 | test_addon_beta.AddonBetaTests.test_actual_lua_login_levels_and_unicode | BLOCKED |
| U003 | test_addon_beta.AddonBetaTests.test_actual_lua_preserves_legacy_key_extra_fields_and_other_characters | BLOCKED |
| U004 | test_addon_beta.AddonBetaTests.test_actual_lua_preserves_malformed_or_occupied_records | BLOCKED |
| U005 | test_addon_beta.AddonBetaTests.test_actual_lua_refuses_duplicates_in_both_serialization_orders | BLOCKED |
| U006 | test_addon_beta.AddonBetaTests.test_actual_lua_validates_historical_levels_and_progression | BLOCKED |
| U007 | test_addon_beta.AddonBetaTests.test_allowlisted_package_and_checksum_are_reproducible | PASS |
| U008 | test_addon_beta.AddonBetaTests.test_candidate_events_and_commands_are_declared | PASS |
| U009 | test_addon_beta.AddonBetaTests.test_duplicate_fixtures_are_rejected_in_both_orders | PASS |
| U010 | test_addon_beta.AddonBetaTests.test_login_and_level_up_fixture_contract | PASS |
| U011 | test_addon_beta.AddonBetaTests.test_malformed_fixture_is_rejected | PASS |
| U012 | test_addon_beta.AddonBetaTests.test_manifest_references_and_unverified_interface | PASS |
| U013 | test_addon_beta.AddonBetaTests.test_multiple_unicode_characters_and_no_claims | PASS |
| U014 | test_addon_client_flow.AddonClientFlow.test_actual_addon_snapshot_two_characters_enrollment_sync_and_duplicate_refusal | BLOCKED |
| U015 | test_addon_manager.AddonTransactions.test_external_change_during_failure_is_preserved_and_backup_retained | PASS |
| U016 | test_addon_manager.AddonTransactions.test_fresh_install_verified_update_and_confirmed_uninstall_preserve_foreign_data | PASS |
| U017 | test_addon_manager.AddonTransactions.test_locked_uninstall_restores_files | PASS |
| U018 | test_addon_manager.AddonTransactions.test_locked_update_restores_previous_bytes_and_keeps_backup | PASS |
| U019 | test_addon_manager.AddonTransactions.test_manifest_trust_and_path_allowlist | PASS |
| U020 | test_addon_manager.AddonTransactions.test_symlink_target_and_payload_refused | PASS |
| U021 | test_addon_manager.AddonTransactions.test_unknown_modified_and_payload_tampering_refused_without_writes | PASS |
| U022 | test_character_admin.CharacterAdminTests.test_cancel_makes_no_change | PASS |
| U023 | test_character_admin.CharacterAdminTests.test_delete_only_selected_id | PASS |
| U024 | test_character_admin.CharacterAdminTests.test_reset_keeps_level_and_id_revokes_token | PASS |
| U025 | test_character_admin.CharacterAdminTests.test_unique_random_ids_and_realm_filter | PASS |
| U026 | test_check_installation.PreviewTests.test_preview_accepts_an_exact_file_from_another_install | PASS |
| U027 | test_check_installation.PreviewTests.test_preview_reports_expected_path_when_missing | PASS |
| U028 | test_check_installation.PreviewTests.test_preview_uses_forever_root_and_prints_no_file_contents | PASS |
| U029 | test_claim_issuer.ClaimIssuerTests.test_discord_failure_denied | PASS |
| U030 | test_claim_issuer.ClaimIssuerTests.test_dm_denied | PASS |
| U031 | test_claim_issuer.ClaimIssuerTests.test_invalid_ttl_denied | PASS |
| U032 | test_claim_issuer.ClaimIssuerTests.test_issued_code_hashed_and_bound_to_user | PASS |
| U033 | test_claim_issuer.ClaimIssuerTests.test_two_codes_unique | PASS |
| U034 | test_claim_issuer.ClaimIssuerTests.test_unverified_denied | PASS |
| U035 | test_claim_issuer.ClaimIssuerTests.test_wrong_guild_denied_without_writes | PASS |
| U036 | test_credential_vault.CredentialVaultTests.test_missing_vault | PASS |
| U037 | test_credential_vault.CredentialVaultTests.test_rejects_non_string_credentials | PASS |
| U038 | test_credential_vault.CredentialVaultTests.test_rejects_plaintext | PASS |
| U039 | test_credential_vault.CredentialVaultTests.test_windows_roundtrip | PASS |
| U040 | test_discord_publisher.PublisherTests.test_new_message_then_update_existing_message | PASS |
| U041 | test_discord_publisher.PublisherTests.test_private_by_default_and_public_payload_contains_only_character_fields | PASS |
| U042 | test_discord_publisher.PublisherTests.test_webhook_destination_is_narrowly_validated | PASS |
| U043 | test_discord_publisher.PublisherTests.test_webhook_redirect_is_not_followed | PASS |
| U044 | test_e2e_code_claim.CodeOnlyEndToEnd.test_claim_once_and_update_twice_without_server_secret | PASS |
| U045 | test_enrollment.EnrollmentTests.test_bound_private_enrollment_ignores_request_identity | PASS |
| U046 | test_enrollment.EnrollmentTests.test_concurrent_fifth_slot | PASS |
| U047 | test_enrollment.EnrollmentTests.test_concurrent_same_authorization | PASS |
| U048 | test_enrollment.EnrollmentTests.test_concurrent_same_character | PASS |
| U049 | test_enrollment.EnrollmentTests.test_duplicate_same_or_other_owner_changes_nothing | PASS |
| U050 | test_enrollment.EnrollmentTests.test_five_then_sixth_and_no_double_count | PASS |
| U051 | test_enrollment.EnrollmentTests.test_http_route_is_separate_and_errors_closed | PASS |
| U052 | test_enrollment.EnrollmentTests.test_invalid_expired_reused_and_malformed | PASS |
| U053 | test_enrollment.EnrollmentTests.test_legacy_over_limit_preserved | PASS |
| U054 | test_enrollment.EnrollmentTests.test_legacy_slots_and_owned_records_preserved | PASS |
| U055 | test_enrollment.EnrollmentTests.test_original_owner_reservation_constraints | PASS |
| U056 | test_enrollment.EnrollmentTests.test_principal_validation_and_lifetime | PASS |
| U057 | test_enrollment.EnrollmentTests.test_rollback_after_character_registration_consumption_and_revocation | PASS |
| U058 | test_enrollment.EnrollmentTests.test_schema_boundaries_and_generic_codes | PASS |
| U059 | test_enrollment.EnrollmentTests.test_substitution_and_session_purpose_rejected_without_consumption | PASS |
| U060 | test_enrollment.EnrollmentTests.test_unclaimed_identity_data_preserved_and_old_tokens_revoked | PASS |
| U061 | test_frozen_qt_commands.FrozenQtCommands.test_offline_timezone | BLOCKED |
| U062 | test_frozen_qt_commands.FrozenQtCommands.test_offline_ui | BLOCKED |
| U063 | test_frozen_qt_commands.FrozenQtCommands.test_onboard_opens_without_profile_write | BLOCKED |
| U064 | test_frozen_qt_commands.FrozenQtCommands.test_uninstall_cancel | BLOCKED |
| U065 | test_frozen_qt_commands.FrozenQtCommands.test_version | BLOCKED |
| U066 | test_frozen_windows.FrozenWindowsAcceptance.test_exe_runtime_enrollment_updates_rotation_revocation_and_logout | BLOCKED |
| U067 | test_gui_client.AutoSyncRecoveryTests.test_bounded_retry_recovery_deduplication_and_busy | PASS |
| U068 | test_gui_client.AutoSyncRecoveryTests.test_sync_completion_does_not_require_or_refresh_discord_session | PASS |
| U069 | test_gui_client.GuiTests.test_action_flow_uses_measured_button_sizes | PASS |
| U070 | test_gui_client.GuiTests.test_auto_sync_accepts_expired_discord_session_with_character_token | PASS |
| U071 | test_gui_client.GuiTests.test_auto_sync_needs_file_rows_and_enrollment_not_discord_session | PASS |
| U072 | test_gui_client.GuiTests.test_browse_starts_at_forever_account_directory_for_custom_root | PASS |
| U073 | test_gui_client.GuiTests.test_choose_persists_before_switching_and_resets_visibility | PASS |
| U074 | test_gui_client.GuiTests.test_close_cancels_scheduled_callbacks_before_destroy | PASS |
| U075 | test_gui_client.GuiTests.test_copy_uses_displayed_edit_not_saved_address | PASS |
| U076 | test_gui_client.GuiTests.test_empty_refresh_disables_file_actions_without_demo_rows | PASS |
| U077 | test_gui_client.GuiTests.test_flow_keeps_three_columns_when_only_one_caption_is_long | PASS |
| U078 | test_gui_client.GuiTests.test_help_and_status_wrap_to_actual_width | PASS |
| U079 | test_gui_client.GuiTests.test_inline_receiver_toggle_preserves_configuration | PASS |
| U080 | test_gui_client.GuiTests.test_invalid_file_content_not_persisted | PASS |
| U081 | test_gui_client.GuiTests.test_json_cache_contract | PASS |
| U082 | test_gui_client.GuiTests.test_missing_saved_file_requests_explicit_selection | PASS |
| U083 | test_gui_client.GuiTests.test_native_layout_components | PASS |
| U084 | test_gui_client.GuiTests.test_receiver_dialog_blocked_while_busy | PASS |
| U085 | test_gui_client.GuiTests.test_receiver_save_uses_existing_security_boundary | PASS |
| U086 | test_gui_client.GuiTests.test_revoke_requires_explicit_confirmation | PASS |
| U087 | test_gui_client.GuiTests.test_status_failure_never_uses_cache_or_persists | PASS |
| U088 | test_gui_client.GuiTests.test_status_success_persists_json_string | PASS |
| U089 | test_gui_client.GuiTests.test_status_success_survives_cache_failure | PASS |
| U090 | test_gui_client.GuiTests.test_toggle_reads_server_before_mutation | PASS |
| U091 | test_gui_client.GuiTests.test_watcher_validates_content_before_change_detection | PASS |
| U092 | test_gui_client.GuiTests.test_worker_failure_queued_and_busy_prevents_second_job | PASS |
| U093 | test_gui_preferences.PreferencesTests.test_automatic_sync_survives_restart_and_file_changes | PASS |
| U094 | test_gui_preferences.PreferencesTests.test_change_file_and_user_isolation | PASS |
| U095 | test_gui_preferences.PreferencesTests.test_first_start_is_empty_and_writes_nothing | PASS |
| U096 | test_gui_preferences.PreferencesTests.test_invalid_selection_preserves_previous | PASS |
| U097 | test_gui_preferences.PreferencesTests.test_missing_file_is_retained_without_fallback_and_can_be_replaced | PASS |
| U098 | test_gui_preferences.PreferencesTests.test_selection_and_restart | PASS |
| U099 | test_guild_access.GuildAccessTests.test_boolean_ids_denied | PASS |
| U100 | test_guild_access.GuildAccessTests.test_dm_denied | PASS |
| U101 | test_guild_access.GuildAccessTests.test_failed_lookup_denied | PASS |
| U102 | test_guild_access.GuildAccessTests.test_missing_identity_denied | PASS |
| U103 | test_guild_access.GuildAccessTests.test_other_guild_denied | PASS |
| U104 | test_guild_access.GuildAccessTests.test_unverified_member_denied | PASS |
| U105 | test_guild_access.GuildAccessTests.test_verified_member_allowed | PASS |
| U106 | test_guild_departure.DepartureTests.test_concurrent_member_updates_remain_monotonic | PASS |
| U107 | test_guild_departure.DepartureTests.test_concurrent_old_token_update_cannot_survive_departure_then_rejoin | PASS |
| U108 | test_guild_departure.DepartureTests.test_departure_does_not_hide_or_revoke_another_owner | PASS |
| U109 | test_guild_departure.DepartureTests.test_departure_hides_all_owned_characters_revokes_tokens_preserves_registrations | PASS |
| U110 | test_guild_departure.DepartureTests.test_enrollment_freshness_checked_inside_transaction_and_rolls_back | PASS |
| U111 | test_guild_departure.DepartureTests.test_every_update_rechecks_member_with_no_positive_cache | PASS |
| U112 | test_guild_departure.DepartureTests.test_membership_network_wait_does_not_hold_sqlite_write_lock | PASS |
| U113 | test_guild_departure.DepartureTests.test_missing_bot_configuration_fails_closed_for_existing_tokens | PASS |
| U114 | test_guild_departure.DepartureTests.test_new_enrollment_and_rotation_are_blocked_on_departure | PASS |
| U115 | test_guild_departure.DepartureTests.test_other_discord_identity_cannot_recover_reserved_character | PASS |
| U116 | test_guild_departure.DepartureTests.test_outage_fails_closed_without_revoking_or_hiding_and_retries_are_bounded | PASS |
| U117 | test_guild_departure.DepartureTests.test_predeparture_browser_auth_and_handoff_cannot_recover_after_rejoin | PASS |
| U118 | test_guild_departure.DepartureTests.test_ready_predeparture_handoff_is_not_reusable_after_rejoin | PASS |
| U119 | test_guild_departure.DepartureTests.test_rejoin_requires_fresh_same_owner_login_and_token_rotation_stays_private | PASS |
| U120 | test_guild_departure.DepartureTests.test_restart_cannot_resurrect_predeparture_tokens | PASS |
| U121 | test_guild_departure.DepartureTests.test_revoked_and_invalid_tokens_never_query_discord | PASS |
| U122 | test_guild_departure.DepartureTests.test_slow_positive_result_cannot_authorize | PASS |
| U123 | test_guild_departure.DepartureTests.test_unused_predeparture_enrollment_authorization_is_expired | PASS |
| U124 | test_guild_departure.MembershipTransportTests.test_member_endpoint_bot_header_and_single_request_timeout | PASS |
| U125 | test_guild_departure.MembershipTransportTests.test_network_outage_and_missing_credential_are_not_departure | PASS |
| U126 | test_guild_departure.MembershipTransportTests.test_only_unknown_member_404_is_confirmed_departure | PASS |
| U127 | test_guild_departure.MembershipTransportTests.test_pending_is_denied_and_optional_pending_is_supported | PASS |
| U128 | test_guild_departure.MembershipTransportTests.test_rate_limit_has_bounded_retry_after_no_retry_and_closes_http_error | PASS |
| U129 | test_guild_departure.MembershipTransportTests.test_slow_body_is_rejected | PASS |
| U130 | test_guild_departure.MembershipTransportTests.test_wall_clock_timeout_and_bounded_workers_discard_late_success | PASS |
| U131 | test_immersive_controller.ImmersiveControllerTests.test_close_hides_only_when_tray_is_available | PASS |
| U132 | test_immersive_controller.ImmersiveControllerTests.test_expired_wizard_resume_returns_to_sign_in_and_preserves_selected_file | PASS |
| U133 | test_immersive_controller.ImmersiveControllerTests.test_modal_wizard_selects_character_without_requiring_background_table_click | PASS |
| U134 | test_immersive_controller.ImmersiveControllerTests.test_retry_after_suspends_requests_and_does_not_retry_auth_failures | PASS |
| U135 | test_immersive_controller.ImmersiveControllerTests.test_savedvariables_discovery_requires_account_choice_and_rejects_links | PASS |
| U136 | test_immersive_controller.ImmersiveControllerTests.test_stable_observation_delays_dispatch_and_passes_exact_observed_snapshot | PASS |
| U137 | test_immersive_native.ImmersiveNativeTests.test_credential_manager_roundtrip_and_cleanup_exact_synthetic_target | PASS |
| U138 | test_immersive_native.ImmersiveNativeTests.test_immersive_preview_states_pages_and_high_dpi | PASS |
| U139 | test_immersive_native.ImmersiveNativeTests.test_navigation_and_tray_close_open_exit_in_synthetic_profile | PASS |
| U140 | test_immersive_state.ImmersiveStateTests.test_credential_store_has_no_plaintext_file_and_tombstone_prevents_legacy_revival | PASS |
| U141 | test_immersive_state.ImmersiveStateTests.test_failure_and_skips_never_claim_success_and_history_is_bounded | PASS |
| U142 | test_immersive_state.ImmersiveStateTests.test_stable_snapshot_restarts_after_each_write | PASS |
| U143 | test_install_selection.TestSavedVariablesPaths.test_custom_installation_root_is_supported | PASS |
| U144 | test_install_selection.TestSavedVariablesPaths.test_default_root_is_permanently_forever_install | PASS |
| U145 | test_install_selection.TestSavedVariablesPaths.test_environment_supports_custom_root_and_exact_file | PASS |
| U146 | test_install_selection.TestSavedVariablesPaths.test_explicit_file_wins_and_other_installation_roots_work | PASS |
| U147 | test_install_selection.TestSavedVariablesPaths.test_missing_explicit_file_is_an_actionable_error | PASS |
| U148 | test_install_selection.TestSavedVariablesPaths.test_missing_file_reports_expected_path_and_manual_options | PASS |
| U149 | test_install_selection.TestSavedVariablesPaths.test_multiple_accounts_are_rejected_with_explicit_selection_advice | PASS |
| U150 | test_install_selection.TestSavedVariablesPaths.test_searches_account_savedvariables_under_forever_root | PASS |
| U151 | test_installer_safety.InstallerSafetyTests.test_installer_payload_and_destinations_are_exact_product_allowlists | PASS |
| U152 | test_installer_safety.InstallerSafetyTests.test_permanent_guildos_boundary_exists | PASS |
| U153 | test_installer_safety.InstallerSafetyTests.test_synthetic_fixture_preservation_and_existing_destination_refusal | PASS |
| U154 | test_installer_safety.InstallerSafetyTests.test_unknown_or_redirected_locations_are_rejected_before_install_and_uninstall | PASS |
| U155 | test_installer_safety.InstallerSafetyTests.test_unknown_windows_reparse_point_is_not_a_verified_destination | PASS |
| U156 | test_isolated_receiver.ReceiverTest.test_claim_and_per_character_authorization | PASS |
| U157 | test_isolated_receiver.ReceiverTest.test_claim_without_bearer_token_creates_scoped_token | PASS |
| U158 | test_isolated_receiver.ReceiverTest.test_claimed_character_cannot_reclaim_or_rotate_token | PASS |
| U159 | test_isolated_receiver.ReceiverTest.test_failed_claim_does_not_create_character_or_consume_code | PASS |
| U160 | test_isolated_receiver.ReceiverTest.test_invalid_level_rejected | PASS |
| U161 | test_isolated_receiver.ReceiverTest.test_invalid_or_unclaimed_character | PASS |
| U162 | test_isolated_receiver.ReceiverTest.test_iso8601_expired_claim_is_rejected_without_consuming_code | PASS |
| U163 | test_isolated_receiver.ReceiverTest.test_iso8601_future_claim_is_accepted | PASS |
| U164 | test_isolated_receiver.ReceiverTest.test_new_character_created_only_after_valid_claim | PASS |
| U165 | test_isolated_receiver.ReceiverTest.test_post_closes_http_error_after_parsing | PASS |
| U166 | test_isolated_receiver.ReceiverTest.test_post_closes_http_error_when_json_parsing_raises | PASS |
| U167 | test_isolated_receiver.ReceiverTest.test_rate_limit_returns_429 | PASS |
| U168 | test_isolated_receiver.ReceiverTest.test_revoked_token_is_rejected | PASS |
| U169 | test_isolated_receiver.ReceiverTest.test_second_user_cannot_claim_existing_character | PASS |
| U170 | test_isolated_receiver.ReceiverTest.test_unicode_identity_claim_and_update | PASS |
| U171 | test_isolated_receiver.ReceiverTest.test_unicode_identity_mismatches_do_not_update | PASS |
| U172 | test_isolated_receiver.ReceiverTest.test_unicode_identity_unknown_and_revoked_tokens_rejected | PASS |
| U173 | test_level_client_candidate.ClientTests.test_character_and_claim_parsing | PASS |
| U174 | test_level_client_candidate.ClientTests.test_claim_has_no_authorization_header | PASS |
| U175 | test_level_client_candidate.ClientTests.test_claim_requires_no_shared_token_and_updates_use_per_character_tokens | PASS |
| U176 | test_level_client_candidate.ClientTests.test_incomplete_character_causes_no_requests | PASS |
| U177 | test_level_client_candidate.ClientTests.test_missing_individual_token_skips_character | PASS |
| U178 | test_level_client_candidate.ClientTests.test_no_production_endpoint_by_default | PASS |
| U179 | test_level_client_candidate.ClientTests.test_post_json_closes_http_error_and_reraises_same_exception | PASS |
| U180 | test_level_client_candidate.ClientTests.test_process_closes_http_errors_and_preserves_failure_counts | PASS |
| U181 | test_level_client_candidate.ClientTests.test_token_file_errors_fail_closed | PASS |
| U182 | test_migrate_copy.MigrationTest.test_concurrent_wal_commit_keeps_one_snapshot | PASS |
| U183 | test_migrate_copy.MigrationTest.test_copy_preserves_owner_level_and_privacy | PASS |
| U184 | test_migrate_copy.MigrationTest.test_destination_created_during_copy_is_not_overwritten | PASS |
| U185 | test_migrate_copy.MigrationTest.test_existing_destination_is_never_overwritten | PASS |
| U186 | test_migrate_copy.MigrationTest.test_failure_before_publish_cleans_temp_file | PASS |
| U187 | test_migrate_copy.MigrationTest.test_failure_during_copy_removes_destination | PASS |
| U188 | test_migrate_copy.MigrationTest.test_new_schema_preserves_existing_id | PASS |
| U189 | test_migrate_copy.MigrationTest.test_source_replaced_during_copy_is_rejected | PASS |
| U190 | test_migrate_copy.MigrationTest.test_source_symlink_is_rejected | PASS |
| U191 | test_migrate_copy.MigrationTest.test_sqlite_sidecar_blocks_publication_and_is_cleaned | PASS |
| U192 | test_migrate_copy.MigrationTest.test_unknown_column_fails_closed | PASS |
| U193 | test_oauth_verification_race.VerificationRaceTests.test_departure_during_verification_blocks_old_login | PASS |
| U194 | test_oauth_verification_race.VerificationRaceTests.test_failed_callback_is_terminal | PASS |
| U195 | test_oauth_verification_race.VerificationRaceTests.test_handoff_waits_while_callback_verifies | PASS |
| U196 | test_oauth_workflow.ProviderTransportTests.test_http_error_closed_no_redirect_following | PASS |
| U197 | test_oauth_workflow.ProviderTransportTests.test_identity_membership_endpoints_and_bearer | PASS |
| U198 | test_oauth_workflow.ProviderTransportTests.test_malformed_oversized_and_unavailable_discord | PASS |
| U199 | test_oauth_workflow.ProviderTransportTests.test_revoke_uses_form_and_does_not_print_token | PASS |
| U200 | test_oauth_workflow.ProviderTransportTests.test_token_exchange_form_pkce_and_configured_redirect | PASS |
| U201 | test_oauth_workflow.WorkflowTests.test_actual_windows_dpapi_login_enroll_sync | PASS |
| U202 | test_oauth_workflow.WorkflowTests.test_bad_browser_redirect_and_profile_origin_refused | PASS |
| U203 | test_oauth_workflow.WorkflowTests.test_bad_state_cookie_issuer_and_callback_replay | PASS |
| U204 | test_oauth_workflow.WorkflowTests.test_client_enrollment_does_not_automatically_claim_other_records | PASS |
| U205 | test_oauth_workflow.WorkflowTests.test_client_malformed_data_sends_nothing | PASS |
| U206 | test_oauth_workflow.WorkflowTests.test_client_save_failure_sends_no_character_update | PASS |
| U207 | test_oauth_workflow.WorkflowTests.test_existing_schema_data_and_legacy_database_are_preserved | PASS |
| U208 | test_oauth_workflow.WorkflowTests.test_five_limit_duplicate_ownership_and_no_transfer | PASS |
| U209 | test_oauth_workflow.WorkflowTests.test_handoff_requires_both_originating_client_secrets | PASS |
| U210 | test_oauth_workflow.WorkflowTests.test_http_browser_enroll_sync_monotonic_and_private | PASS |
| U211 | test_oauth_workflow.WorkflowTests.test_http_rejects_host_origin_duplicate_state_and_plain_claim | PASS |
| U212 | test_oauth_workflow.WorkflowTests.test_inactive_registration_stays_reserved_and_cannot_rotate | PASS |
| U213 | test_oauth_workflow.WorkflowTests.test_invalid_and_cross_character_tokens_preserve_rows | PASS |
| U214 | test_oauth_workflow.WorkflowTests.test_login_expiry_session_expiry_and_logout | PASS |
| U215 | test_oauth_workflow.WorkflowTests.test_malformed_provider_shapes_missing_scope_and_denial_fail_closed | PASS |
| U216 | test_oauth_workflow.WorkflowTests.test_nonmember_pending_and_identity_substitution_denied | PASS |
| U217 | test_oauth_workflow.WorkflowTests.test_only_one_concurrent_handoff_succeeds | PASS |
| U218 | test_oauth_workflow.WorkflowTests.test_optional_pending_field_with_verified_member_is_supported | PASS |
| U219 | test_oauth_workflow.WorkflowTests.test_provider_authentication_failures_no_session_or_character | PASS |
| U220 | test_oauth_workflow.WorkflowTests.test_racing_level_updates_never_decrease | PASS |
| U221 | test_oauth_workflow.WorkflowTests.test_rate_limit_and_session_capacity_fail_closed | PASS |
| U222 | test_oauth_workflow.WorkflowTests.test_redirect_configuration_is_exact_and_secret_not_repr | PASS |
| U223 | test_oauth_workflow.WorkflowTests.test_request_identity_assertions_cannot_override_discord_owner | PASS |
| U224 | test_oauth_workflow.WorkflowTests.test_rotation_revocation_recovery_keep_owner_and_level | PASS |
| U225 | test_oauth_workflow.WorkflowTests.test_visibility_is_explicit_owner_bound_and_private_by_default | PASS |
| U226 | test_oauth_workflow.WorkflowTests.test_visibility_status_http_rejects_missing_invalid_auth_and_bad_params_without_writes | PASS |
| U227 | test_oauth_workflow.WorkflowTests.test_visibility_status_http_rejects_other_authenticated_owner | PASS |
| U228 | test_oauth_workflow.WorkflowTests.test_visibility_status_is_owner_only_and_read_only | PASS |
| U229 | test_oauth_workflow.WorkflowTests.test_visibility_status_rejects_another_owner | PASS |
| U230 | test_panel_renderer.PanelRendererTests.test_duplicate_owner_ids_rejected | PASS |
| U231 | test_panel_renderer.PanelRendererTests.test_empty_input_renders_empty_panel | PASS |
| U232 | test_panel_renderer.PanelRendererTests.test_five_owners_and_eight_characters | PASS |
| U233 | test_panel_renderer.PanelRendererTests.test_invalid_level_rejected | PASS |
| U234 | test_panel_renderer.PanelRendererTests.test_long_names_do_not_crash | PASS |
| U235 | test_panel_renderer.PanelRendererTests.test_naive_timestamp_rejected | PASS |
| U236 | test_panel_renderer.PanelRendererTests.test_rendered_footer_contains_stockholm_timestamp | PASS |
| U237 | test_panel_renderer.PanelRendererTests.test_summer_timestamp_uses_stockholm_time | PASS |
| U238 | test_panel_renderer.PanelRendererTests.test_too_many_characters_rejected | PASS |
| U239 | test_panel_renderer.PanelRendererTests.test_winter_timestamp_uses_stockholm_time | PASS |
| U240 | test_prepare_beta_release.ReleaseAssemblyTests.test_both_archives_reproducible_allowlisted_and_checksummed | PASS |
| U241 | test_prepare_beta_release.ReleaseAssemblyTests.test_credential_pattern_and_unfinished_docs_block | PASS |
| U242 | test_prepare_beta_release.ReleaseAssemblyTests.test_exact_project_owner_runtime_waiver_is_limited_to_addon_target | PASS |
| U243 | test_prepare_beta_release.ReleaseAssemblyTests.test_missing_exe_and_missing_interface_are_blockers | PASS |
| U244 | test_prepare_beta_release.ReleaseAssemblyTests.test_missing_gate_prevents_either_zip_and_creates_nothing | PASS |
| U245 | test_prepare_beta_release.ReleaseAssemblyTests.test_refuses_output_outside_dedicated_tree | PASS |
| U246 | test_prepare_beta_release.ReleaseAssemblyTests.test_refuses_overwrite | PASS |
| U247 | test_prepare_beta_release.ReleaseAssemblyTests.test_runtime_waiver_requires_exact_scope_and_evidence | PASS |
| U248 | test_prepare_beta_release.ReleaseAssemblyTests.test_stale_source_hash_blocks_assembly | PASS |
| U249 | test_prepare_beta_release.ReleaseAssemblyTests.test_symlink_input_refused_even_with_matching_bytes | PASS |
| U250 | test_preview_windows_gui.PreviewTests.test_actions_cannot_run_operations | PASS |
| U251 | test_preview_windows_gui.PreviewTests.test_empty_missing_and_memory_file | PASS |
| U252 | test_preview_windows_gui.PreviewTests.test_fixture_and_real_parser | PASS |
| U253 | test_preview_windows_gui.PreviewTests.test_native_states_sizes_and_dpi | PASS |
| U254 | test_preview_windows_gui.PreviewTests.test_network_and_production_boundaries_blocked_and_restored | PASS |
| U255 | test_preview_windows_gui.PreviewTests.test_receiver_expansion_gives_space_back_on_collapse | PASS |
| U256 | test_preview_windows_gui.PreviewTests.test_reuses_production_layout_and_renderer | PASS |
| U257 | test_prod_verification.ProdEvidenceTests.test_read_only_snapshot_masks_only_intended_fields | PASS |
| U258 | test_profile_data.ProfileDataTests.test_cleanup_is_separate_confirmed_and_preserves_unknown_files | PASS |
| U259 | test_profile_data.ProfileDataTests.test_missing_or_foreign_owner_and_wrong_destination_never_delete | PASS |
| U260 | test_profile_data.ProfileDataTests.test_owned_receiver_and_diagnostics_cleanup_and_empty_directories | PASS |
| U261 | test_profile_data.ProfileDataTests.test_trust_pin_matches_exact_bundled_source | PASS |
| U262 | test_profile_paths.Build7ProfilePathTests.test_default_profile_is_separate_from_build6 | PASS |
| U263 | test_profile_paths.Build7ProfilePathTests.test_explicit_absolute_profile_override_is_honored | PASS |
| U264 | test_profile_paths.Build7ProfilePathTests.test_relative_profile_override_is_rejected | PASS |
| U265 | test_qt_client.QtClientTests.test_backend_reads_synthetic_file_and_delegates_sync | PASS |
| U266 | test_qt_client.QtClientTests.test_discord_login_account_page_and_logout_are_delegated | PASS |
| U267 | test_qt_client.QtClientTests.test_explicit_staging_mode_never_selects_production_or_autostart | PASS |
| U268 | test_qt_client.QtClientTests.test_five_character_limit_and_worker_failure | PASS |
| U269 | test_qt_client.QtClientTests.test_incomplete_staging_command_exits_before_gui_or_profile | PASS |
| U270 | test_qt_client.QtClientTests.test_installation_file_preferences_and_receiver_are_delegated | PASS |
| U271 | test_qt_client.QtClientTests.test_live_binding_with_fake_backend | PASS |
| U272 | test_qt_client.QtClientTests.test_normal_and_background_start_keep_existing_visibility | PASS |
| U273 | test_qt_client.QtClientTests.test_onboard_backend_does_not_create_profile_until_explicit_action | PASS |
| U274 | test_qt_client.QtClientTests.test_onboard_existing_owned_profile_is_read_only_and_foreign_profile_refused | PASS |
| U275 | test_qt_client.QtClientTests.test_onboard_redirected_profile_is_refused_without_writes | PASS |
| U276 | test_qt_client.QtClientTests.test_onboard_selects_setup_without_backend_operations | PASS |
| U277 | test_qt_client.QtClientTests.test_profile_selection_is_blocked_while_backend_is_busy | PASS |
| U278 | test_qt_client.QtClientTests.test_registration_and_manual_automatic_sync_are_delegated | PASS |
| U279 | test_qt_client.QtClientTests.test_request_error_is_displayed_but_unknown_exception_is_sanitized | PASS |
| U280 | test_qt_client.QtClientTests.test_setup_step_uses_existing_login_operation | PASS |
| U281 | test_qt_client.QtClientTests.test_staging_receiver_selection_is_local_and_profile_scoped | PASS |
| U282 | test_qt_client.QtClientTests.test_synthetic_qt_to_existing_oauth_client_flow | PASS |
| U283 | test_qt_client.QtClientTests.test_timezone_command_exits_before_gui_or_profile | PASS |
| U284 | test_qt_client.QtClientTests.test_tray_pause_and_resume_use_preference_binding | PASS |
| U285 | test_qt_client.QtClientTests.test_uninstall_argument_dispatches_before_normal_client | PASS |
| U286 | test_qt_client.QtClientTests.test_uninstall_cleanup_only_invokes_explicit_product_choices | PASS |
| U287 | test_qt_client.QtClientTests.test_uninstall_dialog_requires_explicit_acceptance_and_cleanup_success | PASS |
| U288 | test_qt_provenance.QtProvenanceTests.test_builder_native_gate_uses_real_runner_and_no_skips | PASS |
| U289 | test_qt_provenance.QtProvenanceTests.test_exact_hash_locked_wheels_and_complete_versions | PASS |
| U290 | test_qt_provenance.QtProvenanceTests.test_lock_rejects_wrong_hash_missing_package_version_and_extra | PASS |
| U291 | test_qt_provenance.QtProvenanceTests.test_missing_or_failed_tests_and_commands_refused | PASS |
| U292 | test_qt_provenance.QtProvenanceTests.test_missing_or_linked_source_and_candidate_refused | PASS |
| U293 | test_qt_provenance.QtProvenanceTests.test_provenance_rejects_missing_or_wrong_build_distribution | PASS |
| U294 | test_qt_provenance.QtProvenanceTests.test_source_addon_installer_asset_and_log_tampering_refused | PASS |
| U295 | test_qt_provenance.QtProvenanceTests.test_structural_fixture_matches_exact_current_sources | PASS |
| U296 | test_qt_provenance.QtProvenanceTests.test_timezone_collection_and_archive_gate | PASS |
| U297 | test_qt_provenance.QtProvenanceTests.test_wrong_version_hash_type_or_schema_refused | PASS |
| U298 | test_receiver_settings.ReceiverTests.test_default_and_restart_and_isolation | PASS |
| U299 | test_receiver_settings.ReceiverTests.test_deleted_pinned_profile_does_not_silently_create_new_credentials | PASS |
| U300 | test_receiver_settings.ReceiverTests.test_explicit_legacy_folder_is_pinned_on_restart_without_copy | PASS |
| U301 | test_receiver_settings.ReceiverTests.test_failed_save_keeps_setting_and_vaults | PASS |
| U302 | test_receiver_settings.ReceiverTests.test_invalid_and_mismatched_target_rejected_before_save | PASS |
| U303 | test_receiver_settings.ReceiverTests.test_legacy_binding_preserved_without_copy | PASS |
| U304 | test_receiver_settings.ReceiverTests.test_legacy_wrong_receiver_empty_or_account_conflict_cannot_change_selection | PASS |
| U305 | test_receiver_settings.ReceiverTests.test_native_dpapi_profile_restart_and_receiver_switch | PASS |
| U306 | test_receiver_settings.ReceiverTests.test_startup_select_persists_missing_settings_without_credentials | PASS |
| U307 | test_savedvariables.SavedVariablesTests.test_control_and_identity_delimiter_rejected | PASS |
| U308 | test_savedvariables.SavedVariablesTests.test_duplicate_field_and_storage_keys_stop | PASS |
| U309 | test_savedvariables.SavedVariablesTests.test_duplicate_orders_stop_before_any_request | PASS |
| U310 | test_savedvariables.SavedVariablesTests.test_executable_trailing_truncated_and_wrong_root_stop | PASS |
| U311 | test_savedvariables.SavedVariablesTests.test_legacy_addon_shape_fails_closed_on_bad_character_records | PASS |
| U312 | test_savedvariables.SavedVariablesTests.test_legacy_installed_addon_shape_uses_class_token_and_ignores_claim_section | PASS |
| U313 | test_savedvariables.SavedVariablesTests.test_lua_decimal_utf8_escapes_and_comments | PASS |
| U314 | test_savedvariables.SavedVariablesTests.test_malformed_claim_prevents_character_update | PASS |
| U315 | test_savedvariables.SavedVariablesTests.test_nested_extras_do_not_hide_valid_records | PASS |
| U316 | test_savedvariables.SavedVariablesTests.test_numeric_prefixes_and_non_integer_values_stop | PASS |
| U317 | test_savedvariables.SavedVariablesTests.test_one_bad_record_stops_whole_batch | PASS |
| U318 | test_savedvariables.SavedVariablesTests.test_outside_character_table_is_not_uploaded | PASS |
| U319 | test_savedvariables.SavedVariablesTests.test_read_file_is_bounded_and_preserves_bytes | PASS |
| U320 | test_savedvariables.SavedVariablesTests.test_size_depth_and_field_limits | PASS |
| U321 | test_savedvariables.SavedVariablesTests.test_synthetic_addon_contract_shape_with_class_tokens_unicode_and_timestamp | PASS |
| U322 | test_single_user_pilot.PilotAuthorizationTests.test_allowed_account_can_update_rotate_recover_and_logout | PASS |
| U323 | test_single_user_pilot.PilotAuthorizationTests.test_allowed_session_cannot_rotate_or_recover_disallowed_owner_credentials | PASS |
| U324 | test_single_user_pilot.PilotAuthorizationTests.test_concurrent_allowed_and_disallowed_credentials_preserve_other_owner | PASS |
| U325 | test_single_user_pilot.PilotAuthorizationTests.test_disallowed_registered_owner_cannot_be_forged_in_update_payload | PASS |
| U326 | test_single_user_pilot.PilotAuthorizationTests.test_existing_character_token_is_blocked_after_explicit_policy_change | PASS |
| U327 | test_single_user_pilot.PilotAuthorizationTests.test_forged_request_identity_does_not_change_allowed_enrollment_owner | PASS |
| U328 | test_single_user_pilot.PilotAuthorizationTests.test_http_errors_do_not_disclose_configured_id_or_tokens | PASS |
| U329 | test_single_user_pilot.PilotAuthorizationTests.test_preexisting_ready_handoff_for_disallowed_identity_never_issues_session | PASS |
| U330 | test_single_user_pilot.PilotAuthorizationTests.test_revoked_token_cannot_bypass_policy_or_trigger_external_lookup | PASS |
| U331 | test_single_user_pilot.PilotAuthorizationTests.test_stored_session_for_disallowed_or_wrong_guild_principal_is_denied | PASS |
| U332 | test_single_user_pilot.PilotAuthorizationTests.test_verified_disallowed_oauth_identity_is_denied_before_membership_and_handoff | PASS |
| U333 | test_single_user_pilot.PilotConfigTests.test_exactly_one_explicit_canonical_numeric_allowlist_is_accepted | PASS |
| U334 | test_single_user_pilot.PilotConfigTests.test_missing_malformed_duplicate_and_disable_values_fail_closed | PASS |
| U335 | test_single_user_pilot.PilotConfigTests.test_missing_policy_stops_entrypoint_before_database_or_listener | PASS |
| U336 | test_single_user_pilot.PilotConfigTests.test_systemd_credentials_are_read_from_private_directory_only | PASS |
| U337 | test_source_verification_package.VerificationPackageTests.test_missing_inputs_or_existing_output_are_not_overwritten | PASS |
| U338 | test_source_verification_package.VerificationPackageTests.test_private_and_binary_paths_are_omitted_before_read | PASS |
| U339 | test_source_verification_package.VerificationPackageTests.test_source_archive_reproducible_and_manifest_matches_every_member | PASS |
| U340 | test_source_verification_package.VerificationPackageTests.test_token_shaped_literal_is_rejected_without_creating_archive | PASS |
| U341 | test_staging_discord.StagingPanelTests.test_actual_png_from_synthetic_public_character | PASS |
| U342 | test_staging_discord.StagingPanelTests.test_discord_http_rejections_report_only_safe_diagnostics | PASS |
| U343 | test_staging_discord.StagingPanelTests.test_http_post_and_patch_are_confined_to_staging_channel | PASS |
| U344 | test_staging_discord.StagingPanelTests.test_invalid_public_row_stops_before_discord_request | PASS |
| U345 | test_staging_discord.StagingPanelTests.test_malformed_success_response_is_uncertain | PASS |
| U346 | test_staging_discord.StagingPanelTests.test_network_error_after_possible_post_preserves_pending_state | PASS |
| U347 | test_staging_discord.StagingPanelTests.test_only_explicit_public_active_rows_are_rendered | PASS |
| U348 | test_staging_discord.StagingPanelTests.test_private_only_renders_empty_panel | PASS |
| U349 | test_staging_discord.StagingPanelTests.test_rejects_foreign_state_and_database_symlink | PASS |
| U350 | test_staging_discord.StagingPanelTests.test_revoked_public_character_is_not_selected | PASS |
| U351 | test_staging_discord.StagingPanelTests.test_second_run_edits_same_message | PASS |
| U352 | test_staging_discord.StagingPanelTests.test_server_error_after_post_is_uncertain | PASS |
| U353 | test_staging_discord.StagingPanelTests.test_uncertain_first_post_does_not_retry | PASS |
| U354 | test_staging_discord.StagingPanelTests.test_unexpected_discord_channel_blocks_first_message_state | PASS |
| U355 | test_staging_discord.StagingPanelTests.test_unrecognized_discord_error_text_is_not_logged | PASS |
| U356 | test_sync_recovery.SyncRecoveryTests.test_partial_failure_retry_deduplicates_successful_records | PASS |
| U357 | test_uninstall_options.UninstallOptionsTests.test_foreign_or_missing_profile_owner_stops_both_before_addon_removal | PASS |
| U358 | test_uninstall_options.UninstallOptionsTests.test_later_failure_reports_partial_cleanup_without_rollback_claim | PASS |
| U359 | test_uninstall_options.UninstallOptionsTests.test_modified_addon_stops_before_profile_cleanup | PASS |
| U360 | test_uninstall_options.UninstallOptionsTests.test_redirected_addon_target_stops_before_profile_cleanup | PASS |
| U361 | test_uninstall_options.UninstallOptionsTests.test_redirected_profile_file_stops_before_addon_removal | PASS |
| U362 | test_uninstall_options.UninstallOptionsTests.test_tk_dialog_still_calls_shared_cleanup_and_respects_failure | PASS |
| U363 | test_unregister.PermanentSyncFailures.test_auth_error_suppresses_retries_until_token_changes | PASS |
| U364 | test_unregister.PermanentSyncFailures.test_permanent_snapshot_failure_can_recover_on_changed_valid_data | PASS |
| U365 | test_unregister.UnregistrationTests.test_ack_revokes_tokens_hides_character_reserves_owner_and_retries_idempotently | PASS |
| U366 | test_unregister.UnregistrationTests.test_not_owned_refused_and_old_receiver_never_removes_local_credential | PASS |
| U367 | test_windows_beta.ClientBoundaryTests.test_browser_false_and_exception_stop_before_handoff | PASS |
| U368 | test_windows_beta.ClientBoundaryTests.test_default_browser_dispatch_is_runtime_patchable | PASS |
| U369 | test_windows_beta.ClientBoundaryTests.test_expired_remote_session_clears_local_login_only | PASS |
| U370 | test_windows_beta.ClientBoundaryTests.test_offline_logout_clears_local_but_reports_remote_unconfirmed | PASS |
| U371 | test_windows_beta.ClientBoundaryTests.test_remote_logout_failure_is_not_reported_as_success | PASS |
| U372 | test_windows_beta.VaultSafetyTests.test_existing_old_temporary_file_is_preserved | PASS |
| U373 | test_windows_beta.VaultSafetyTests.test_oversized_ciphertext_rejected_before_decryption | PASS |
| U374 | test_windows_beta.VaultSafetyTests.test_replace_failure_preserves_previous_vault_and_cleans_own_temp | PASS |
| U375 | test_windows_beta.VisibilityClientTests.test_missing_status_endpoint_fails_closed_without_retry | PASS |
| U376 | test_windows_beta.VisibilityClientTests.test_status_requires_strict_boolean_and_authenticated_session | PASS |
| U377 | test_windows_beta.WindowsPlatformTests.test_actual_dpapi_update_roundtrip_no_plaintext_and_corruption_rejected | PASS |
| U378 | test_windows_beta.WindowsPlatformTests.test_runtime_check_actual_dpapi_timezone_and_controller_resolution | PASS |
| U379 | test_windows_beta.WindowsPlatformTests.test_windows_browser_controller_dispatches_exact_uri_without_opening_browser | PASS |
| U380 | test_windows_dpapi_client_integration.ReceiverDPAPITests.test_settings_and_json_cache_roundtrip_isolated | PASS |
| U381 | test_windows_dpapi_client_integration.WindowsDPAPIClientIntegration.test_claim_persists_encrypted_token_and_reloads_for_next_update | PASS |
| U382 | test_windows_dpapi_client_integration.WindowsDPAPIClientIntegration.test_legacy_plaintext_file_refused | PASS |
| U383 | test_windows_dpapi_client_integration.WindowsDPAPIClientIntegration.test_save_failure_does_not_update_character_or_mutate_token_map | PASS |
| U384 | test_windows_installer.InstallerTests.test_authoritative_version_used_by_application_and_build | PASS |
| U385 | test_windows_installer.InstallerTests.test_compiler_cannot_write_to_foreign_namespace | PASS |
| U386 | test_windows_installer.InstallerTests.test_installer_policy_has_no_game_or_profile_deletion | PASS |
| U387 | test_windows_installer.InstallerTests.test_invalid_provenance_mapping_is_rejected | PASS |
| U388 | test_windows_installer.InstallerTests.test_linked_addon_source_rejected_before_staging | PASS |
| U389 | test_windows_installer.InstallerTests.test_linux_builder_refuses_without_creating_output | PASS |
| U390 | test_windows_installer.InstallerTests.test_qt_evidence_is_not_yet_accepted_by_installer_builder | PASS |
| U391 | test_windows_installer.InstallerTests.test_reject_tampered_stale_or_untested_candidate | PASS |
| U392 | test_windows_installer.InstallerTests.test_simulated_compiler_keeps_version_checksums_and_old_output | PASS |
| U393 | test_windows_installer.InstallerTests.test_unapproved_compiler_never_creates_output | PASS |
| U394 | test_windows_installer.InstallerTests.test_verified_candidate_matches_current_product_sources | PASS |
| U395 | test_windows_startup.StartupTests.test_background_startup_exact_command_and_argument_allowlist | PASS |
| U396 | test_windows_startup.StartupTests.test_default_product_install_root_is_separate_from_build7 | PASS |
| U397 | test_windows_startup.StartupTests.test_disable_preserves_entry_redirected_to_another_installation | PASS |
| U398 | test_windows_startup.StartupTests.test_enable_repeat_disable_repeat | PASS |
| U399 | test_windows_startup.StartupTests.test_foreign_generic_startup_entry_cannot_be_replaced | PASS |
| U400 | test_windows_startup.StartupTests.test_missing_or_unverified_exe_never_writes | PASS |
| U401 | test_windows_startup.StartupTests.test_moved_installation_replaces_stale_entry | PASS |
| U402 | test_windows_startup.StartupTests.test_native_single_instance_across_processes | PASS |
| U403 | test_windows_startup.StartupTests.test_native_single_instance_release | PASS |
| U404 | test_windows_startup.StartupTests.test_product_autostart_does_not_replace_build7_value | PASS |
| U405 | test_windows_startup.StartupTests.test_temporary_build_path_rejected | PASS |
| U406 | test_windows_test_desktop.DesktopTests.test_change_is_temporary_even_when_test_run_raises | PASS |
| U407 | test_windows_test_desktop.DesktopTests.test_regular_or_self_hosted_machine_is_not_authorized | PASS |
| U408 | test_windows_test_desktop.DesktopTests.test_unsupported_display_is_blocked_without_changing_mode | PASS |
| U409 | test_wow_detection.DetectionTests.test_alternative_drive_and_program_files_hints | PASS |
| U410 | test_wow_detection.DetectionTests.test_linked_directory_rejected_without_host_symlink_privileges | PASS |
| U411 | test_wow_detection.DetectionTests.test_one_installation_selected_without_name_assumption | PASS |
| U412 | test_wow_detection.DetectionTests.test_registry_hints_are_read_only_filtered_and_deduplicated | PASS |
| U413 | test_wow_detection.DetectionTests.test_remembered_alias_is_canonicalized_before_comparing_verified_candidates | PASS |
| U414 | test_wow_detection.DetectionTests.test_remembered_and_manual_path_persistence_preserve_preferences | PASS |
| U415 | test_wow_detection.DetectionTests.test_stale_or_false_candidates_are_not_selected | PASS |
| U416 | test_wow_detection.DetectionTests.test_variants_shared_data_multiple_installations_no_guess | PASS |
