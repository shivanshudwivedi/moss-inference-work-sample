"""Report execution and schema outcomes independently for the captured portal runs."""
import json
from pathlib import Path


def summarize(tasks):
    checked = [t for t in tasks if t.get("schema_result") in
               {"Matches the schema", "Doesn't match the schema"}]
    return {
        "execution": {"succeeded": sum(t["portal_status"] == "Succeeded" for t in tasks),
                      "total_runs": len(tasks)},
        "structured_output": {"passed": sum(t["schema_result"] == "Matches the schema" for t in checked),
                              "assessed_runs": len(checked),
                              "unassessed_runs": len(tasks) - len(checked)},
    }


if __name__ == "__main__":
    data = Path(__file__).parent / "evidence" / "hosted.json"
    print(json.dumps(summarize(json.loads(data.read_text())["tasks"]), indent=2))
