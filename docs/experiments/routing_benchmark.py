"""Write an external team benchmark specification from a frozen routing case file."""
import json
from pathlib import Path

DRIVER = """import json, sys
from codex_team.selection import select_skills
task = json.loads(sys.argv[1])
selected = select_skills(task["title"], requested=task.get("skills"), acceptance=task.get("acceptance", []))
if not isinstance(selected, list) or not all(isinstance(item, str) for item in selected):
    raise TypeError("Expected a list of selected methods")
print(json.dumps(selected))
if sorted(selected) != sorted(json.loads(sys.argv[2])):
    print("CODEX_TEAM_REGRESSION")
    sys.exit(1)
"""


def main():
    folder = Path(__file__).parent
    cases = []
    for name in ("skills.json", "skills-instructions.json"):
        dataset = json.loads((folder / name).read_text(encoding="utf-8"))
        if dataset["split"] != "development":
            raise ValueError(f"{name} must be a development set")
        for case in dataset["cases"]:
            task = {k: case[k] for k in ("title", "acceptance", "skills") if k in case}
            argv = ["python3", "-B", "-c", DRIVER, json.dumps(task), json.dumps(case["expected"])]
            cases.append({"id": case["id"], "argv": argv})
    print(json.dumps({"name": "skill routing development", "cases": cases, "timeout": 10}))


if __name__ == "__main__":
    main()
