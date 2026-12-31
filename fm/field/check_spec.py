"""Independent PEP 440/508 check for the archived projection."""

import json

from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet

from audit import DATA, allows, read

policies = json.loads((DATA / "policies.json").read_text())
count = 0
for project in policies.values():
    for state in project.values():
        for case in read("wheels"):
            py, v = case["minor"], case["numpy"]
            env = {"python_version": "3." + py}
            reqs = list(map(Requirement, state["numpy"]))
            expected = env["python_version"] in SpecifierSet(state["requires"]) and all(
                v in r.specifier
                for r in reqs
                if r.marker is None or r.marker.evaluate(env)
            )
            assert expected == allows(state, int(py), v)
            count += 1
print(count, "PEP 440/508 projections agree")
