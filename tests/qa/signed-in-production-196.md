# Signed-in production QA for drafts and linking

December 4, 2026 UTC. Two dedicated accounts exercised the production web app and API with synthetic data. QA began on API v0.10.1 (`7015556`). The working-draft lifecycle passed on v0.10.3 (`22b6388`) using the original bytes of the replacement conversion. The Core QA branch started at `9b46864`. The operator's private receipt contains the fixture identifiers and exact object hashes.

## Working drafts

| Operation | Production result |
| --- | --- |
| Sign in and list drafts | Both accounts received 200 and an empty draft list. The anonymous request returned 401. The owner received 401 with the same credential after logout. |
| Submit a signed-in conversion | The replacement plain-text conversion returned 202, succeeded, passed archive validation and stored the verified owner's ID. Anonymous and second-account requests for the job received the same 404 body as an unknown job. |
| Create and retry | On v0.10.3, the first draft request returned 201. Repeating the request with the same job returned 200 with identical document and revision metadata, including manifest version `1.0.0`. |
| Inspect and export | The owner saw one draft in the list. Its detail matched the create response. The 4,925-byte export matched the source archive, the draft registry digest and the recorded source digest by SHA-256. |
| Check the second account | Its draft list stayed empty. For both metadata and archive requests, the foreign draft's 404 matched the status and response bytes for an unknown ID. Both sessions signed out with 204. |

After exact-ID approval, the operator removed the replacement conversion row and draft row in one transaction, then removed the conversion result, its `v1.0` snapshot and the draft archive. All three were 4,925 bytes and matched the recorded digest immediately before deletion. Readback confirmed both rows and all three objects were absent. A fresh owner session received an empty draft list and 404s for the deleted draft's metadata and archive.

### Failures found during QA

The first conversion succeeded with a null owner. Draft creation returned 404. After exact-ID approval, the operator removed that job row and its two identical 4,894-byte archives, then verified all three were absent. The request had created no draft. Converter PR #334 bound signed conversions to their verified owner. The first submission on the new deployment returned 401 and created no job. Configuring the production project's public signing-key URL let the replacement job verify the owner's session.

API v0.10.2 distinguished creation from replay under the registry lock. Concurrent calls on a fresh local Supabase stack returned one 201 and one 200 for the same draft. In production the replacement archive had manifest version `1.0.0` and history label `v1.0`. The two-part version requirement returned 422 and wrote no draft row or archive. API v0.10.3 widened the API and database checks to accept a third numeric component. The deployed constraint was validated with row-level security enabled.

[Converter ownership fix](https://github.com/exegia/corpora-py/pull/334) · [Draft creation status fix](https://github.com/exegia/corpora-api/pull/207) · [Manifest version fix](https://github.com/exegia/corpora-api/pull/212) · [Tested release](https://github.com/exegia/corpora-api/releases/tag/v0.10.3)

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
