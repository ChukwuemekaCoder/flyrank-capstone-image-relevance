# Build log

How AI was used, where it was wrong, and what changed.

## Step 1: design (2026-12-28)
- **Who did what:** Claude wrote the design, agent setup and starter code. The owner chose Python, approved the four-step plan and makes the commits.
- **Where AI was wrong:** the first draft of the design described the subject check as embeddings being far "apart" when it meant similar. It was corrected in the same session.
- **What changed:** the image source moved twice. Wikimedia Commons refused the automated download under its robot policy. Pexels, which the brief recommends, had paused new API keys. The project uses public-domain photos found through Openverse, which needs no key.
- **What we learned:** the keyword search returned 112 candidates, and Claude chose 54 by looking at each one. Of the 12 results for "red fox", 4 were balloon displays at the Red Fox Hotel. Of the 12 for "gray wolf", 7 showed no wolf, mostly crews working on the Gray Wolf Trail. This is the mistake the project is meant to prevent.
- **What needed correction:** Openverse had no creator name for 11 selected photos. Those entries say `Not provided by Openverse` rather than guessing, and the library test checks all 54 rows and 12 subjects.

## Step 2: image tagging (2026-12-30)
- **Who did what:** Claude wrote the migration, worker, endpoints, report and tests. The owner runs the tagging with their own key and makes the commits.
- **Where AI was wrong:** the first version could only retry failed jobs one at a time. A trial run without network access made all 54 jobs fail their calls together, so it was replaced with one endpoint that requeues every failed job.
- **What changed:** a rate limit no longer uses up an attempt. Otherwise a used-up free quota would mark good images as failed.
