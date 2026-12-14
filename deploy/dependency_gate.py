"""Fail-closed review of dependency evidence; does not install or deploy."""
import re

def review(entries):
    blockers = []
    if not isinstance(entries, list) or not entries:
        return {"ready":False,"blockers":["missing component inventory"]}
    for i, item in enumerate(entries):
        if not isinstance(item, dict):
            blockers.append(f"{i}: malformed entry")
            continue
        for key in ("name","version","license","source"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                blockers.append(f"{i}: missing {key}")
        if not re.fullmatch(r"[0-9a-f]{64}", str(item.get("sha256",""))):
            blockers.append(f"{i}: missing artifact SHA256")
        for key in ("license_approved","security_reviewed","sbom_recorded","tests_passed"):
            if item.get(key) is not True:
                blockers.append(f"{i}: {key} not approved")
    return {"ready":not blockers,"blockers":blockers}
