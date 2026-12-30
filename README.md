# Image understanding and content matching engine

Suggests the right image for a blog post based on what the image shows, and refuses when no image is good enough. A post about red foxes should get a red fox. It should never get a wolf.

> **Status:** step 2 of 4. The service tags the image library in the background. Matching and the guard are not built yet.

## How it will work
```
images ─→ vision model ─→ validated tags ─→ vectors ─┐
posts  ─→ text model   ─→ expected subject → vectors ─┴→ ranking → mismatch guard → suggestion
                                                                                  └→ "no confident match" + reasons
```
The full design is in [docs/DESIGN.md](docs/DESIGN.md).

## Run it
You need Docker and a free Gemini API key from Google AI Studio.

```
cp .env.example .env      # then add your key to .env
docker compose up --build
```

In a second terminal, load the demo data. This registers the 54 images and queues one tagging job for each:

```
docker compose exec api python -m app.seed
```

At the default pace, tagging takes about 5 to 10 minutes. Follow it and see the results:

```
curl -H "X-API-Key: demo-key" http://localhost:8000/jobs
docker compose exec api python -m app.report
```

Every endpoint can be tried at http://localhost:8000/docs.

| Endpoint | Purpose |
|---|---|
| `POST /images/ingest` | queue tagging for the library, or for chosen files |
| `GET /images?status=flagged` | images with their tags |
| `GET /jobs` · `GET /jobs/{id}` | progress; attempts and last error of one job |
| `POST /jobs/retry-failed` | give failed jobs another try |
| `GET /costs` | every AI call with its tokens, cost and outcome |

## How tagging stays reliable
- **Checked:** an answer that does not fit the schema is never saved. It is tried again, up to 4 attempts.
- **Unsure:** below 0.70 confidence, the image is flagged and cannot be suggested.
- **Rate limits:** the worker waits a minute and tries again without using up an attempt.
- **Failures:** a job that runs out of attempts is marked failed and logged as an `ALERT`.
- **Cost:** each call records its tokens and what it would cost on the paid tier. Once that reaches `DAILY_BUDGET_USD`, calls stop for the day.

## Image library
The photos in `data/images/` are in the public domain (CC0 or Public Domain Mark) and were found through [Openverse](https://openverse.org). Creator names are listed when Openverse provided them; otherwise the manifest says `Not provided by Openverse`. Licenses and source pages are also listed in `data/images.csv`, with a subject label used only for evaluation.

## Test it
Needs Python 3.12 or newer, and the database from Docker Compose. The tests use a separate database and never call Gemini.

```
docker compose up -d db
pip install -e ".[dev]"
pytest
```

## Results
Top-1 precision: not measured yet. Measured results are recorded in [METRICS.md](METRICS.md).

## Limitations
- There is no matching yet, only tagging.
- Confidence is the model's own estimate, so it can be wrong while sounding sure.
- One worker handles one image at a time, to stay inside the free limit.
- Only one of the five gray wolf images is a photo of a live wolf. Two show a museum display and two are illustrations.

## License
The code is under the [MIT License](LICENSE).
