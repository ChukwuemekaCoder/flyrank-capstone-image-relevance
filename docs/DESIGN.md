# Design: image understanding and content matching engine

## Problem
Given a small image library and a set of blog posts, suggest the right image for each post based on what the image shows. A wrong image is worse than no image, so every suggestion passes a **mismatch guard** that can refuse all candidates and say why.

**Non-goal:** this is not an image search engine or a media platform. There is no frontend, no user uploads at scale and no model comparison.

## Flow
```
images ─(batch job)→ vision model → validated tags ─→ embed caption ─→ image vectors ─┐
posts  ─(batch job)→ text model   → expected subject → embed post   ─→ post vectors  ─┤
                                                                                       ▼
GET /posts/{id}/images → rank by cosine similarity → mismatch guard → suggestion | "no confident match"
                                                                          └→ review: approve / reject
```

## Image metadata schema
| Field | Rule |
|---|---|
| `subject` | common English name, 1–80 characters ("red fox", never "Vulpes vulpes") |
| `category` | one of `animal`, `landscape`, `food`, `object`, `other` |
| `attributes` | 1–10 short strings |
| `caption` | one sentence, up to 300 characters |
| `confidence` | number from 0 to 1 |

Unknown fields are refused. `food` includes drinks, and `object` includes buildings and vehicles. An invalid response is retried, then marked `failed` after 4 attempts. A valid response below `MIN_CONFIDENCE` is stored as `flagged` and cannot be suggested.

## Image library
54 public-domain images found through Openverse: red fox, gray wolf, dog, brown bear, deer, coyote (a second fox look-alike), lighthouse, bicycle and coffee, plus a few hard ones that should be flagged. Each was checked by eye. They live in `data/images/` and `data/images.csv` records the creator when supplied by Openverse, license, source page and the subject seen by eye. Missing creator names are marked `Not provided by Openverse`. The subject is for evaluation only; the service never reads it. File names are neutral, so nothing can match on them.

## Matching and guard rules
Each post goes through a similar extraction, giving its expected `subject` and `category`. Rank images by cosine similarity, then check each candidate in this order. The first failure is the stated reason.

1. **Confidence:** the image is `accepted`, not flagged or failed.
2. **Category:** the image and post categories are equal.
3. **Subject:** the subjects are the same name, or their embeddings are similar by at least `MIN_SUBJECT_SIMILARITY` (cosine). This lets different wordings match while wolf and fox stay apart.
4. **Similarity:** caption-to-post similarity is at least `MIN_SIMILARITY`.

If nothing passes, the answer is `no_confident_match` with the reasons. The guard is a pure function with no database or network access, so it can be tested alone. Thresholds start as placeholders and are set from labeled data in step 4. Tuning posts are kept separate from the posts used to report precision.

## Data model (PostgreSQL + pgvector)
| Table | Key columns | Constraints and indexes |
|---|---|---|
| `tenants` | name, api_key_hash | unique `api_key_hash` |
| `images` | tenant_id, file, sha256, status | unique `(tenant_id, sha256)`; index `(tenant_id, status)` |
| `image_tags` | image_id, subject, category, attributes, caption, confidence, model | unique `(image_id, model)` |
| `posts` | tenant_id, title, body, body_sha256, subject, category | unique `(tenant_id, body_sha256)` |
| `embeddings` | tenant_id, owner_type, owner_id, kind, model, vector(768) | unique `(owner_type, owner_id, kind, model)`; index `(tenant_id, kind, model)` |
| `suggestions` | post_id, image_id, rank, similarity, verdict, reason | index `(post_id, rank)` |
| `reviews` | suggestion_id, decision, note, created_at | unique `suggestion_id` |
| `jobs` | tenant_id, kind, target_id, status, attempts, run_after, last_error | unique `(kind, target_id, input_hash)`; index `(status, run_after)` |
| `ai_calls` | tenant_id, job_id, model, purpose, tokens in/out, cost_usd, latency_ms, outcome | index `(tenant_id, created_at)` |

Every query is scoped by tenant. At about 50 images an exact vector scan is fast and always correct, so there is no approximate index.

## API
| Endpoint | Purpose |
|---|---|
| `POST /images/ingest` · `POST /posts` | register work and queue jobs; returns 202 |
| `GET /images` · `GET /jobs` · `GET /jobs/{id}` | tags; overall progress; attempts and last error |
| `POST /jobs/retry-failed` | requeue failed jobs |
| `GET /posts/{id}/images` | ranked suggestions, or `no_confident_match` with reasons |
| `POST /posts/{id}/candidates/{image_id}/check` | run the guard on one forced pairing |
| `GET /suggestions/{id}` · `POST /suggestions/{id}/review` | inspect why; approve or reject |
| `GET /costs` | cost per call and total |

## Layers
`app/http` (routes, validation) → `app/services` (tagging, matching, guard) → `app/data` (SQL). AI clients sit behind an interface so that tests use a fake. A separate worker process claims jobs with `FOR UPDATE SKIP LOCKED`, retries with increasing delays, waits out rate limits without using an attempt, and logs an error alert when a job runs out of attempts.

## Decisions
- **Models:** `gemini-3.5-flash-lite` for tagging and `gemini-embedding-2` at 768 dimensions. Both have a free tier and both are set by environment variables.
- **Cost:** each call records what it would cost on the paid tier, though the free tier charges $0. `DAILY_BUDGET_USD` stops new calls once that figure is reached.
- **Idempotency:** the unique job key means that queuing the same input twice does the work once.
