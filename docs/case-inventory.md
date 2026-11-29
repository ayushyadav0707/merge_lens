# BugsInPy case inventory

**Status** AGENT-APPROVED on 29 November 2026. The pin and ordered
candidate queues are recorded for planning. Real-case execution depends on
dataset terms and environment preparation.

Dataset commit: `11c5f1eea954a42132cfd06bf257766a7963e0fd`
Local source: `external/BugsInPy`

## Licence review

**Status** Unverified as of 29 November 2026.

- The pinned tree contains 2,375 tracked paths. The filename search found
  no licence, copying, notice, or copyright files. The pinned README
  returned no matches for licence, copyright, or terms of use.
  [Pinned repository tree](https://github.com/soarsmu/BugsInPy/tree/11c5f1eea954a42132cfd06bf257766a7963e0fd)
- The authors' paper links to the BugsInPy repository. The available copy
  did not identify terms for using or redistributing the dataset.
  [BugsInPy paper](https://ratnadiraw.github.io/assets/pdf/bugsinpy.pdf)
- The upstream licence issue is open. The public thread reviewed contains
  the reporter's suggestions and no maintainer clarification.
  [Upstream issue #94](https://github.com/soarsmu/BugsInPy/issues/94)

Preparation is private and local. A reproducibility package may include
case manifests, hashes and approved retrieval instructions. Keep dataset
content, case patches, and bundled tests private pending applicable terms.
Real-case execution waits for a documented rights basis.
[Dataset decision](decision-log.md#agent-decided-benchmark-dataset-terms)

## Candidate cases

Reverse patch applicability is unverified.

| Project | Bug ID | Queue | Buggy commit | Fixed commit | Python | Test file metadata | Tracked patch files |
| --- | ---: | --- | --- | --- | --- | --- | --- |
| scrapy | 1 | Primary | c57512fa669e6f6b1b766a7639206a380f0d10ce | 9d9dea0d69709ef0f7aef67ddba1bd7bda25d273 | 3.8.3 | tests/test_spidermiddleware_offsite.py | bug_patch.txt |
| scrapy | 2 | Primary | f02c3d1dcf3e4880388d19e961e7911be5dc54ff | 439a3e59b8e858441f8d97dbc32f398db392330d | 3.8.3 | tests/test_utils_datatypes.py | bug_patch.txt |
| scrapy | 3 | Primary | be2e910dd06ba4904e7b10eb5a7e3251e8dab099 | 66cbceeb0a9104fc0fa238898e38d0d9ce9cbcf6 | 3.8.3 | tests/test_downloadermiddleware_redirect.py | bug_patch.txt |
| scrapy | 4 | Primary | c8f3d07e86dd41074971b5423fb932c2eda6db1e | 16dad81715d3970149c0cf7a318e73a0d84be1ff | 3.8.3 | tests/test_contracts.py | bug_patch.txt |
| scrapy | 5 | Primary | 426da0ed07637e7efbcfb0fe49546e187d5d7f67 | acd2b8d43b5ebec7ffd364b6f335427041a0b98d | 3.8.3 | tests/test_http_response.py | bug_patch.txt |
| scrapy | 6 | Reserve | 8aa2e4f9976d31bbe3a0014b4f1f96ace1b87043 | 25f609e2a3c27ca7d7d98dbfddb2c049735935bb | 3.8.3 | tests/test_pipeline_images.py | bug_patch.txt |
| scrapy | 7 | Reserve | e1ceaf3b5fa29326f032c4ed3f50943384b9e63d | 074caf434e255bc96f106e57e3e288028f372485 | 3.8.3 | tests/test_http_request.py | bug_patch.txt |
| scrapy | 8 | Reserve | f2f9350c47db73bdfb60773601b59b0633e1595a | 4e765acaed7a914630ee5320fa6f6523890a2b9d | 3.8.3 | tests/test_item.py | bug_patch.txt |
| scrapy | 9 | Reserve | a9c69458ff1667cc4d20ba25bb6a0dd9a5a08ce6 | ff3aec661355a82a6f77355a95e1f391fa586c2b | 3.8.3 | tests/test_mail.py | bug_patch.txt |
| scrapy | 10 | Reserve | 6cc83c041eac36e7688dbd9c4c55487a43b622e0 | db408528928b2d15043593032913fe40d6eb6783 | 3.8.3 | tests/test_downloadermiddleware_redirect.py | bug_patch.txt |
| fastapi | 1 | Primary | 766157bfb4e7dfccba09ab398e8ec444d14e947c | 3397d4d69a9c2d64c1219fcbf291ea5697a4abb8 | 3.8.3 | tests/test_jsonable_encoder.py | bug_patch.txt |
| fastapi | 2 | Primary | 210af1fd3dc0f612a08fa02a0cb3f5adb81e5bfb | 02441ff0313d5b471b662293244c53e712f1243f | 3.8.3 | tests/test_ws_router.py | bug_patch.txt |
| fastapi | 3 | Primary | 869c7389e22dc9ad659940fa271da76c4f3ba3b1 | aea04ee32ee1942e6e1a904527bb8da6ba76abd9 | 3.8.3 | tests/test_serialize_response_model.py | bug_patch.txt |
| fastapi | 4 | Primary | 7ccd81f70653857bd8f3a15ee946aa3fb0edc2cb | 74c4d1c1dbe6bfdb05d6e4fc767ffe062398f0a3 | 3.8.3 | tests/test_param_in_path_and_dependency.py | bug_patch.txt |
| fastapi | 5 | Primary | 7cea84b74ca3106a7f861b774e9d215e5228728f | 75a07f24bf01a31225ee687f3e2b3fc1981b67ab | 3.8.3 | tests/test_filter_pydantic_sub_model.py | bug_patch.txt |
| fastapi | 6 | Reserve | 5db99a27cf640864b4793807811848698c5ff4a2 | 874d24181e779ebc6e1c52afb7d6598f863fd6a8 | 3.8.3 | tests/test_forms_from_non_typing_sequences.py | bug_patch.txt |
| fastapi | 7 | Reserve | cc4c13e4ae3f65fc76c23962b316df4a60e0c7e0 | 19c77e35bdde33aeec1eb2cfa680f95016492b69 | 3.8.3 | tests/test_multi_body_errors.py | bug_patch.txt |
| fastapi | 8 | Reserve | fdb6d43e103bcf7a7325d796e37c9435c9460e4c | dd963511d699b463b416408a0ad705b3dda0d067 | 3.8.3 | tests/test_custom_route_class.py | bug_patch.txt |
| fastapi | 9 | Reserve | a7a92bc63768ccee3f3afc2b73b2c581928dfe75 | c5817912d2be25bb310bf9da517882f57bbe7bb5 | 3.8.3 | tests/test_request_body_parameters_media_type.py | bug_patch.txt |
| fastapi | 10 | Reserve | b77a43bcac3ec8e7edbe82543e777c60ae85c178 | 38495fffa560fa57a8f0e6437d8e43c36c8e5612 | 3.8.3 | tests/test_skip_defaults.py | bug_patch.txt |
