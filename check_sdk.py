"""Check the Python SDK offline with HTTP fixtures.

Install httpx==0.28.1 and check out github.com/usemoss/moss at
7ade0e1bf9eaf5b06cbe16a3c518cd99a11a93da. Run with Python 3.10+:
    python check_sdk.py /path/to/moss
"""

import argparse
import asyncio
import dataclasses
import importlib.util
import json
import sys
import time
from pathlib import Path
from unittest.mock import patch

import httpx


async def check(sdk):
    attempts = []
    task_id = "task_" + "0" * 32
    schema = {"type": "object", "required": ["title"]}

    def fixture(request):
        if request.url.path.endswith("/responses"):
            event = {"type": "response.completed", "response": {"status": "completed"}}
            return httpx.Response(
                200,
                headers={"x-moss-request-id": "fixture-1", "x-moss-retrieve-ms": "17"},
                content=f"data: {json.dumps(event)}\n\n".encode(),
            )
        if request.url.path.endswith("/tasks") and request.method == "POST":
            return httpx.Response(202, json={"id": task_id, "status": "queued"})
        if request.url.path.endswith("/" + task_id):
            return httpx.Response(200, json={
                "id": task_id, "status": "completed", "output_schema": schema,
                "result": {"output": {}, "output_text": "{}"},
                "verification": {"method": "output_schema", "passed": False,
                                 "problems": ["missing title"]},
            })
        if request.url.path.endswith("/task_retry"):
            attempts.append(time.monotonic())
            return httpx.Response(429, headers={"Retry-After": "120"},
                                  json={"error": {"message": "Try later", "code": "requests"}})
        raise AssertionError(f"Unexpected fixture request: {request.method} {request.url.path}")

    client = sdk.MossInference("fixture", "fixture")
    async with httpx.AsyncClient(transport=httpx.MockTransport(fixture)) as local_http:
        with patch.object(client, "_pool", return_value=local_http):
            task = await client.tasks.run(goal="Read a title", environment={"type": "browser"},
                                          output_schema=schema)
            reply = await client.responses.create(input="Hello", indexes=["fixture"])
            # Exercise both response entry points on the same wire fixture.
            stream = await client.responses.create(input="Hello", indexes=["fixture"], stream=True)
            final = await stream.get_final_response()
            verified_error = None
            if hasattr(task, "verified_output"):
                try:
                    task.verified_output()
                except sdk.InferenceError as error:
                    verified_error = {"code": error.code, "task_id": error.task_id,
                                      "message": str(error)}
                assert verified_error and verified_error["code"] == "output_unverified"
                assert verified_error["task_id"] == task_id and "missing title" in verified_error["message"]
                good = dataclasses.replace(task, verification=sdk.TaskVerification(
                    method="output_schema", passed=True), result=sdk.TaskResult(output={"title": "OK"}))
                assert good.verified_output() == {"title": "OK"}
                assert reply.retrieval_ms == stream.retrieval_ms == final.retrieval_ms == 17
            try:
                await client.tasks.retrieve("task_retry")
            except sdk.InferenceError as error:
                assert error.status == 429 and error.retry_after == 120, error
            else:
                raise AssertionError("Expected the fixture's 429")

    patched = hasattr(task, "verified_output")
    assert len(attempts) == (1 if patched else 3)
    assert task.status == "completed" and task.verification.passed is False
    return {
        "sdk": "patched" if patched else "upstream",
        "source": "local HTTP fixtures, no hosted requests",
        "task_run": {"status": task.status, "verification_passed": task.verification.passed,
                     "accessor_error": verified_error, "returned_output": task.result.output},
        "inference": {"fixture_retrieval_ms": 17, "returned_request_id": reply.request_id,
                      "returned_retrieval_ms": getattr(reply, "retrieval_ms", None),
                      "stream_retrieval_ms": getattr(stream, "retrieval_ms", None),
                      "raw_body": reply.raw},
        "retry": {"requested_wait_seconds": 120, "attempt_offsets_seconds":
                  [round(t - attempts[0], 3) for t in attempts]},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    path = parser.parse_args().checkout / "sdks/python/sdk/src/moss/inference.py"
    spec = importlib.util.spec_from_file_location("moss_review_sdk", path)
    sdk = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = sdk
    spec.loader.exec_module(sdk)
    print(json.dumps(asyncio.run(check(sdk)), indent=2))
