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
Photos provided by [Pexels](https://www.pexels.com), used under the [Pexels License](https://www.pexels.com/license/). Photographers and source pages are listed in `data/images.csv`. To download the files:

```
python3 scripts/images.py download
```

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

## License
The code is under the [MIT License](LICENSE).
