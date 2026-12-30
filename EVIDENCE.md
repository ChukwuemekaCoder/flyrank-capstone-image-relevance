# Evidence

One pasted proof for each requirement in the brief. An unticked box means not done.

## AI processing
- [x] Vision output is validated against a schema; invalid responses are never trusted
  Command: `pytest -v tests/test_tags.py tests/test_tagging.py`
  ```
  tests/test_tagging.py::test_an_invalid_answer_is_never_saved_and_is_retried PASSED
  tests/test_tags.py::test_a_good_answer_is_accepted PASSED
  tests/test_tags.py::test_a_bad_answer_is_refused[change0] PASSED
  tests/test_tags.py::test_a_bad_answer_is_refused[change1] PASSED
  tests/test_tags.py::test_a_bad_answer_is_refused[change2] PASSED
  tests/test_tags.py::test_a_bad_answer_is_refused[change3] PASSED
  tests/test_tags.py::test_a_bad_answer_is_refused[change4] PASSED
  tests/test_tags.py::test_a_bad_answer_is_refused[change5] PASSED
  tests/test_tags.py::test_a_bad_answer_is_refused[change6] PASSED
  tests/test_tags.py::test_a_missing_field_is_refused PASSED
  ```
- [ ] Low-confidence classifications are flagged instead of accepted
- [ ] Images are processed by a batch background job with retries
- [ ] Vision and embedding costs are tracked per call

## Matching system
- [ ] Image and post embeddings are stored; posts return ranked suggestions
- [ ] Equivalent concepts match: "red fox" and "Vulpes vulpes"

## Safety layer
- [ ] The guard rejects the wolf on a fox post
- [ ] Rejections include a readable explanation
- [ ] "No confident match" with reasons when no image clears the bar

## Backend
- [ ] Database models for images, tags, embeddings, posts, suggestions and reviews, with indexes
- [ ] Endpoints are validated; approve, reject and inspect-why exist

## Quality and documentation
- [ ] A labeled evaluation set measures top-1 precision, and the number is in the README
- [ ] README with architecture diagram; all required files present

## Image library
- [x] 54 image files match the manifest; all rows have a public-domain license, source URL, and explicit creator metadata.
  - Command: `.venv/bin/python -m pytest -q tests/test_image_library.py tests/test_images_script.py`
  - Output: `4 passed`
