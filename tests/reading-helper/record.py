"""Records GitHub's answers to the reading helper's requests for one thread, as test data.

    python3 -I tests/reading-helper/record.py OWNER/REPO NUMBER OUT.json

Runs the helper's own requests through gh (logged in, read access only; it writes nothing on
GitHub) and saves each request's operation, variables and answer. tests/test_reading_helper.py
plays them back. See NOTE.md in this folder for what each file is.
"""

import importlib.machinery
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HELPER = os.path.join(os.path.dirname(os.path.dirname(HERE)), "enrolment", "reading-helper", "werkstatt-read")


def load():
    loader = importlib.machinery.SourceFileLoader("werkstatt_read", HELPER)
    spec = importlib.util.spec_from_loader("werkstatt_read", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def main(argv):
    repo, number, out = argv
    helper = load()
    owner, name = repo.split("/")
    calls = []

    def graphql(query, variables):
        answer = helper.gh_graphql(query, variables)
        calls.append(
            {"operation": re.match(r"query (\w+)", query).group(1), "variables": variables, "answer": answer}
        )
        return answer

    helper.fetch_thread(owner, name, int(number), graphql)
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"recorded": f"{repo} {number}", "calls": calls}, f, indent=1, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    main(sys.argv[1:])
