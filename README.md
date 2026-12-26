# Blog pagination workflow

A reader opens a blog and gets every post in one response. Replace that endpoint with fixed pages of ten and use the same ticket, diff and HTTP checks through planning, implementation and review. With 23 synthetic posts the last page has three entries, which makes gaps and duplicates easy to spot.

## Run locally

Use Python 3.10 or newer. Everything runs on the standard library, including the HTTP tests. Run these commands in the project directory.

```sh
python workflow.py
python workflow.py --check
python server.py --port 8080
```

Open [page one](http://127.0.0.1:8080/posts), [page two](http://127.0.0.1:8080/posts?page=2), [the last page](http://127.0.0.1:8080/posts?page=3) and [an invalid request](http://127.0.0.1:8080/posts?page=0). Stop the local server with Ctrl+C. The test suite starts its own servers on free loopback ports, so it runs independently.

| GET request | Status | Result |
|---|---|---|
| `/posts` or `/posts?page=1` | 200 | IDs 1–10, next page 2 |
| `/posts?page=2` | 200 | IDs 11–20, next page 3 |
| `/posts?page=3` | 200 | IDs 21–23, no next page |
| `/posts?page=4` | 200 | Empty page |
| `/posts?page=0` or `/posts?page=1&page=2` | 400 | JSON error |
| `/post` | 404 | JSON error |

The response includes `items`, `page`, `page_size`, `total` and `next_page`. Follow `next_page` until it is null. The only optional query parameter is `page`, a positive number with one to nine ASCII digits and no leading zeroes. The example assumes a fixed publication order. A changing feed can shift offset boundaries between requests.

## How the replay works

```mermaid
flowchart LR
    P[Plan from baseline] --> B[Diff and five builder tests]
    B --> R[Review with sixteen more cases]
    B --> H[Local HTTP server]
    R --> H
    H --> A[Paginated records]
    P --> S[(Session)]
    B --> S
    R --> S
    S --> C{Checks pass and sources match?}
    C -->|Yes| V[Verified]
    C -->|No| F[Run again after edits]
```

The offline replay uses a prepared implementation and tests. It measures the original response, computes a real unified diff and runs both suites. It makes no model calls and reports no provider costs. Inspect `run/change.diff` and `run/session.json` for the ticket, source hashes, stage results and individual test names. Use `--out other-folder` on both workflow commands to keep separate runs.

The first five checks cover page boundaries and page zero. Review reruns those checks alongside 16 additional cases, including malformed encodings, duplicate parameters and walking the entire feed. Run the suites directly with `python -m unittest -v test_posts.Builder` and `python -m unittest -v test_posts`. The replay expects exactly 5 and 21 tests. Adjust `STAGES` when intentionally adding tests.

After editing any top-level Python file, `python workflow.py --check` exits with an error until the evidence matches again. The check compares the current files and diff with the local results. Treat those results as an aid for spotting stale work. Anyone with write access can edit them.

## Code map

| File | Responsibility |
|---|---|
| `before.py` | Defines the baseline that returns every post. |
| `posts.py` | Parses the query and calculates the page slice and continuation. |
| `server.py` | Holds 23 synthetic records and serves JSON on loopback using the new implementation. |
| `test_posts.py` | Exercises real HTTP calls in the builder and reviewer suites. |
| `workflow.py` | Compares both implementations, runs the suites, saves one session and checks for stale results. |
| `requirements.txt` | Records the Python requirement and absence of external dependencies. |
| `.gitignore` | Excludes local evidence, generated data and environment files. |

## Optional live exercise with Tirion

[Tirion](https://github.com/tirioncode/tirion) supports multiple [models](https://www.tirioncode.com/docs/models/) and [modes](https://www.tirioncode.com/docs/modes/) in one session. Follow the [setup guide](https://www.tirioncode.com/docs/) to configure a local model or your own provider. Hosted usage can incur charges.

1. In an empty practice folder, copy in `server.py` and a copy of `before.py` named `posts.py`. Open a terminal there, run `tirion` and stay in that session.
2. Use `/model` to select models for planning and building. Enter `/plan Paginate GET /posts by ten in the existing order. Default to page one. Return items, page, page_size, total and next_page. Reject page zero, malformed queries and duplicate fields. Write five HTTP tests including a partial last page and a page beyond the end.`
3. Inspect the plan and choose **Build** to accept it. Check the diff and test output.
4. Pick the reviewer with `/model`. In Build mode, ask it to review the same diff, add 16 distinct edge cases and rerun all tests after the final change. Compare its implementation and coverage with the reference in this project. Live model choices and results vary.
