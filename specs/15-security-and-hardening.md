# Spec 15 — Security and Hardening

**Status:** DONE (built and tested 2026-12-06: response headers, the wrong-token lock, the SSE cap, command log lines and the token rotation text; every criterion re-verified 2026-12-09: the cited tests exist and `make test` (235 tests) and `make check` pass)

## Purpose

Record the threat model of a small operator console that can start paid work, and the controls that keep it safe: who may reach it, what the browser may ask for, what the server may do, and what leaves it. Network and pod controls are in dsm-shai spec 17; this spec covers the application.

## Behavior

**Trust boundaries**
- The realm is reachable only through the Istio ingress gateway (host-local, a port-forward on the owner's machine). Anyone who can open the page can read the snapshot; only someone with the token can submit a command.
- The server pod holds no GitHub, LiteLLM, Claude or cluster credentials. The executor holds the Hermes pod's references and never reads `REALM_TOKEN`.

**Controls (in force)**
- Commands need `X-Realm-Token`, compared in constant time; unset means disabled (403). The token is held in browser memory only, never in storage, a URL or a log.
- POST needs a same-origin `Origin`. Bodies are at most 2048 bytes. At most 20 commands a minute. Unknown verbs and malformed names are 400.
- The server writes only under the spool and never executes. The executor validates again, fail closed (spec 03).
- Static files resolve under `web/` only (traversal is refused) and carry `X-Content-Type-Options: nosniff` and a Content-Security-Policy of `default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:`. API responses carry `Cache-Control: no-store`.

**Controls to add**
- Static responses also send `X-Frame-Options: DENY` and `frame-ancestors 'none'`, `Referrer-Policy: no-referrer` and `Permissions-Policy` with everything off.
- Wrong tokens count separately: after 5 wrong tokens in a minute the server answers 429 to every command for the next minute, so the rate limit cannot be used to guess a token slowly.
- A cap on concurrent SSE connections (default 20); further connections get 503 and the UI polls.
- Every command, accepted or refused, is logged as one line: time, verb, repo, task, outcome. The token and the request body are never logged. A test greps the log for the token.
- A token rotation procedure is written in `docs/operations.md` (spec 17): generate, update the secret, restart the pod, re-enter in the browser.
- No third-party script, font or image is loaded; the CSP is not loosened (`unsafe-inline` for styles is the only exception and is reviewed when the CSS is next changed).

## Acceptance Criteria

- [x] No token configured: 403 and no file. A wrong token: 403 (`test_disabled_without_token`, `test_bad_token`).
- [x] A command writes one spool file and executes nothing (`test_writes_spool_file_only`).
- [x] Bad shapes and oversized bodies are refused (`test_shape_errors`); the rate limit holds (`test_rate_limit`).
- [x] POST needs the token and a same origin (`test_post_requires_token_and_same_origin`).
- [x] Path traversal in static requests is refused and a normal file is served (`test_static_and_traversal`).
- [x] The listed headers are present on every static response, and `Cache-Control: no-store` on every API response (`test_static_responses_carry_the_security_headers_and_api_responses_are_not_cached`).
- [x] Five wrong tokens in a minute lock commands for a minute, and a correct token is also refused during the lock (`HardeningTests`; wrong tokens spread over more than a minute do not lock).
- [x] More than the SSE cap of connections get 503 (`test_event_streams_beyond_the_cap_get_503`; a closed stream now frees its slot at once, found by that test: before, an idle stream was only noticed on its next write, up to 15 s later).
- [x] A command's log line carries verb, repo, task and outcome and never the token or body (`test_command_log_record_has_verb_repo_task_outcome_and_never_the_token_or_body`; text that does not look like a verb, repo or task name is logged as `?`).
- [x] `docs/operations.md` describes token rotation.
