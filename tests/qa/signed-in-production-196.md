# Signed-in production QA for drafts and linking

December 4, 2026 UTC. The QA accounts used synthetic data on the production web app and API. Core was at `9b46864`. The published API release was v0.10.1 (`7015556`). Fixture identifiers and object hashes are in the operator's private run record.

## Working drafts

| Operation | Production result |
| --- | --- |
| Sign in and list drafts | Both accounts received 200 and an empty draft list. The anonymous request returned 401. The owner received 401 with the same credential after logout. |
| Submit a signed-in conversion | The converter accepted a small plain-text document with 202. The job succeeded and archive validation passed. |
| Create a draft from that job | The draft API returned 404 with `Conversion job not found`. An operator lookup by the exact job ID and synthetic title confirmed that the converter stored a null owner. Its public capabilities reported `auth_required: false`. |
| Inspect an unknown draft | The second account received byte-identical 404 response bodies for an unknown draft's metadata and archive. The foreign-draft comparison requires a successfully created draft. |
| Clean up the failed run | After exact-ID approval, the operator removed the conversion row, result archive, and v1.0 snapshot. Both objects were 4,894 bytes with matching SHA-256 digests. Readback confirmed all three were absent. The failed draft call created zero registry rows or storage objects. |

Converter PR #334 bound signed conversions to their verified owner. API v0.10.2 distinguished creation from replay under the document's registry lock. On a fresh local Supabase stack, two concurrent calls returned one 201 and one 200 for the same draft, and a later replay returned 200. The production OpenAPI advertised both responses. The registry retained row-level security, and only the service role could execute the new RPC among the application roles.

The first submission on the new converter deployment returned 401 and created no job. After the converter was configured with the production project's public signing-key URL, a fresh session passed verification. One replacement plain-text conversion returned 202, succeeded, validated, and stored the QA owner's verified user ID. Its 4,925-byte archive had manifest version `1.0.0` and current history label `v1.0`. The draft API returned 422 because its registry accepted two-part versions. Exact-ID readback confirmed the rejection created no draft row or archive.

The owner retrieved the completed job. Both an anonymous request and the second QA account received the same 404 body for that job as for an unknown job. The replacement job remains available for the draft retry.

[Converter ownership fix](https://github.com/exegia/corpora-py/pull/334) · [Draft creation status fix](https://github.com/exegia/corpora-api/pull/207)

## Project linking

| Operation | Production result |
| --- | --- |
| Provision fixtures | The QA owner created a dedicated project. Each account created a private managed corpus and imported the released 2,350-byte `tiny.corpus` fixture at version 1. |
| Link and unlink in the web app | After password sign-in, the owner used **Add reference** and **Reference** in the deployed picker. The link request returned 200. The referenced corpus remained visible after reload. **Remove** returned 200 and another reload confirmed it was gone. |
| Refuse a foreign private corpus | The second account's ready corpus was absent from the picker. The owner's direct link request returned 404. The project's linked list remained empty. |
| Preview, import and retry | Owner preview returned `new`. An export before apply returned 404. Apply returned `imported` at version 1. Replaying the identical payload returned `unchanged` at version 1. |
| Export and verify provenance | The export contained the original reference ID, both pinned selections, the importing actor and the original provenance marked as an unverified source claim. |
| Verify non-manager access | The second account, temporarily given ordinary project membership and corpus read access, could export the reference. Import preview and import both returned 404. After access was revoked, export returned 404. |
| Verify cleanup and retention | Both temporary grants and the picker association were absent on readback. The temporary foreign corpus had a completed deletion receipt and returned 404 for its manifest. The dedicated project retains its reference and the private corpus revision required to read that history. The owner re-exported the same reference after cleanup. |

All seven browser preflights from the production web origin passed for the tested draft and linking methods. Anonymous project corpus listing returned 401. Every QA session used for these checks was signed out.

[QA checklist](https://github.com/exegia/corpora-api/issues/196) · [Linking scope](https://github.com/exegia/corpora-core/issues/49) · [QA cleanup guide](https://github.com/exegia/corpora-api/blob/7015556bd71b6bbe7dbb74f3c81714f8389fbd6b/docs/content/core/qa-testing.mdx)
