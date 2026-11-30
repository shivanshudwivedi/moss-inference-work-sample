# Moss Inference work sample

[Read the one-page assessment (PDF)](Moss-work-sample.pdf).

Two hosted tasks finished successfully according to the dashboard. Only one returned an object that matched its schema. The result view explained the second failure precisely. A production consumer needs that signal before passing an object to its next step.

## Hosted observations

[Recorded inputs, outputs and portal measurements](evidence/hosted.json) cover one Fastlane 1 request grounded in the onboarding index and two Moss Balanced tasks submitted through the signed-in portal. Each task used the same goal, page, two-minute limit and $0.25 model budget. The second schema permitted only the string “Example Orchard”. The detail page showed a null heading and a type error. Spend displayed at completion totaled $0.14 for the tasks. These measurements describe three runs.

The test page had a document title and body copy. The accessibility tree exposed no heading. In the first run the agent used the English body paragraph. A schema can validate the type of that answer without establishing that the page contained a heading. For an extraction workflow I would specify a missing-value policy and use a controlled HTML fixture with an explicit heading and a missing-heading counterpart.

Run `python3 summarize_runs.py` to compute both outcome counts from the saved records. The schema denominator includes only runs with a verification verdict. [Recorded counts](evidence/outcomes.json).

## Python SDK changes

[Review the patch](patches/python-inference.patch). It applies to [Moss commit 7ade0e1](https://github.com/usemoss/moss/tree/7ade0e1bf9eaf5b06cbe16a3c518cd99a11a93da) and contains three changes.

* `task.verified_output()` requires completion and positive schema verification. A rejected result raises the existing typed SDK error with a task ID and validation details. Existing callers can still inspect partial results.
* `response.retrieval_ms` and `stream.retrieval_ms` expose the server timing header. Missing or invalid values yield `None`.
* When a server supplies a numeric retry delay over 60 seconds, return the original error and its retry delay immediately. A local HTTP fixture requesting 120 seconds produced three upstream requests within 1.3 seconds. The patched SDK sent one.

### Reproduce locally

Run these commands from this repository with Python 3.10+ and Git. The checks use mock HTTP and make no requests to the Moss service.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install httpx==0.28.1
git clone https://github.com/usemoss/moss.git upstream
git -C upstream checkout --detach 7ade0e1bf9eaf5b06cbe16a3c518cd99a11a93da
.venv/bin/python check_sdk.py upstream
git -C upstream apply ../patches/python-inference.patch
.venv/bin/python check_sdk.py upstream
```

[Upstream output](evidence/sdk-before.json) · [Patched output](evidence/sdk-after.json). The timing header and retry errors in these files were supplied by a fixture. The hosted measurements are in the separate portal record.

## Budget enforcement

The task form calls the field “Spend limit”. The [Tasks guide](https://docs.moss.dev/docs/inference/tasks.md#set-limits) says it limits model calls and that in-flight calls can still bill. I would first rename the field “Model budget” and show the metered components beside it. A hard total cap would also need the service to reserve funds before dispatch, enforce browser-time and traffic quotas while the task runs, and settle actual usage against the reservation. This is a service design proposal. The public patch is scoped to the Python SDK.

Prepared with Codex assistance. The upstream Python SDK's required notice and license are included in [patches/UPSTREAM-LICENSE.txt](patches/UPSTREAM-LICENSE.txt).
