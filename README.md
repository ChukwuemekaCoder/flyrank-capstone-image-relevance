# Image understanding and content matching engine

Suggests the right image for a blog post based on what the image shows, and refuses when no image is good enough. A post about red foxes should get a red fox. It should never get a wolf.

> **Status:** step 1 of 4, design. The service starts and reports its health. Tagging, matching and the guard are not built yet.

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
curl http://localhost:8000/health
```

## Image library
The photos in `data/images/` are in the public domain (CC0 or Public Domain Mark) and were found through [Openverse](https://openverse.org). Creator names are listed when Openverse provided them; otherwise the manifest says `Not provided by Openverse`. Licenses and source pages are also listed in `data/images.csv`, with a subject label used only for evaluation.

## Test it
Needs Python 3.12 or newer.

```
pip install -e ".[dev]"
pytest
```

## Results
Top-1 precision: not measured yet. Measured results are recorded in [METRICS.md](METRICS.md).

## Limitations
- Only the health endpoint exists so far.
- Only one of the five gray wolf images is a photo of a live wolf. Two show a museum display and two are illustrations.

## License
The code is under the [MIT License](LICENSE).
