"""Pure deployment planner: no network or execution."""
import argparse
import json
import re
from pathlib import Path, PurePosixPath

GATES = ("mapping_verified", "license_verified", "tests_passed", "security_passed",
         "staging_verified", "identity_verified", "rollback_verified", "cost_verified",
         "release_approved")

def valid_root(root):
    return (isinstance(root, str) and bool(root) and "\\" not in root
            and not PurePosixPath(root).is_absolute() and ".." not in PurePosixPath(root).parts
            and ":" not in root)

def plan(target, evidence=None):
    evidence = evidence or {}
    errors = []
    host = target.get("host")
    if not isinstance(host, str) or not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,63}", host):
        errors.append("invalid_host")
    repo = target.get("repository")
    if not isinstance(repo, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9][A-Za-z0-9_.-]*", repo):
        errors.append("repository_unverified")
    branch = target.get("branch")
    if branch not in ("main", "master"):
        errors.append("branch_unverified")
    if not valid_root(target.get("root")):
        errors.append("root_unverified")
    provider = target.get("provider")
    if provider not in ("workers", "pages"):
        errors.append("provider_unverified")
    project = target.get("project")
    if not isinstance(project, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", project):
        errors.append("project_unverified")
    owner = target.get("owner")
    if owner not in ("cloudflare_git", "github_actions", "wrangler_manual"):
        errors.append("deployment_owner_unverified")
    commit = evidence.get("commit")
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        errors.append("commit_unverified")
    if evidence.get("target") != target:
        errors.append("evidence_target_mismatch")
    for gate in GATES:
        if evidence.get(gate) is not True:
            errors.append(gate)
    if type(evidence.get("additional_cost_cents")) is not int or evidence["additional_cost_cents"] != 0:
        errors.append("zero_cost_unverified")
    rollback = evidence.get("rollback_reference")
    if not isinstance(rollback, str) or not rollback.strip():
        errors.append("rollback_reference_missing")
    # A ready review is not verified approval: evidence is locally supplied and
    # not cryptographically signed. A future executor must independently verify it.
    result = {"product":target.get("product"),"host":host,
              "status":"blocked" if errors else "ready_for_independent_review",
              "blockers":errors,"executed":False,"commit":commit,"commands":[]}
    if not errors:
        if owner == "wrangler_manual" and provider == "workers":
            result["commands"] = [["npx","--no-install","wrangler","deploy","--name",project]]
        elif owner == "wrangler_manual" and provider == "pages":
            output = target.get("output")
            if not valid_root(output) or output == ".":
                result["status"]="blocked"
                result["blockers"].append("pages_output_unverified")
            else:
                result["commands"]=[["npx","--no-install","wrangler","pages","deploy",output,
                                     "--project-name",project,"--branch",branch]]
        else:
            result["next_action"]="Review existing protected Git deployment pipeline; never trigger a duplicate deployment."
    return result

def build_report(config, evidence):
    if config.get("version") != 1 or not isinstance(config.get("targets"),list):
        raise ValueError("Invalid deployment manifest")
    seen = set()
    products = set()
    result = []
    for target in config["targets"]:
        if not isinstance(target,dict):
            raise ValueError("Invalid target")
        host, product = target.get("host"), target.get("product")
        if not isinstance(host,str) or not isinstance(product,str) or host in seen or product in products:
            raise ValueError("Duplicate or invalid target")
        seen.add(host)
        products.add(product)
        result.append(plan(target,evidence.get(product)))
    return {"version":1,"production_deployed":False,"targets":result}

def main():
    parser=argparse.ArgumentParser(description="ADAPT2US Deploy dry-run planner")
    parser.add_argument("manifest",type=Path)
    parser.add_argument("--evidence",type=Path)
    args=parser.parse_args()
    config=json.loads(args.manifest.read_text(encoding="utf-8"))
    evidence=json.loads(args.evidence.read_text(encoding="utf-8")) if args.evidence else {}
    report=build_report(config,evidence)
    print(json.dumps(report,indent=2))
    return 2 if any(t["status"]=="blocked" for t in report["targets"]) else 0

if __name__=="__main__":
    raise SystemExit(main())
