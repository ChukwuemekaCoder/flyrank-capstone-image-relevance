# Metrics

Only measured results go here, each with the command that produced it, so any number can be repeated or defended in an interview.

| Date | Metric | Result | How it was measured |
|---|---|---|---|
| 2026-12-29 | Image library | 54 images, 12 subjects | `.venv/bin/python -m pytest -q tests/test_image_library.py tests/test_images_script.py` |

## To measure
| Step | Metric |
|---|---|
| 2 | images tagged, share of responses that pass the schema first time, retries, flagged images, time per image, cost per image |
| 3 | rank of the correct image, wrong pairings refused, correct pairings wrongly refused, response time |
| 4 | top-1 precision on held-out posts, against a baseline without the guard; number of passing tests |
