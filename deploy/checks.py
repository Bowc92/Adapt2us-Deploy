"""Execute only reviewed manifest checks in an operator-provided disposable checkout.
No clone, install, push, deployment or automatic agent command execution.
The operator must provide a real isolated, credential-free environment; this is not a sandbox.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PY_DIRS={"tests","deploy/tests","runtime/tests"}
NPM={("npm","test"),("npm","run","lint"),("npm","run","build"),("npm","run","test:data")}
def command(argv):
    if len(argv)==7 and argv[:5]==["python","-m","unittest","discover","-s"] and argv[5] in PY_DIRS and argv[6]=="-v":
        return [sys.executable,*argv[1:]]
    if tuple(argv) in NPM:
        npm=shutil.which("npm")
        if not npm: raise RuntimeError("npm is unavailable")
        return [npm,*argv[1:]]
    raise ValueError("Check command not approved")

def safe_dir(root,cwd):
    p=(root/cwd).resolve()
    if not p.is_relative_to(root) or not p.is_dir():
        raise ValueError("Check directory invalid")
    return p

def execute(manifest,name,checkout,commit,report_dir,*,reviewed=False,timeout=180):
    if reviewed is not True: raise PermissionError("Reviewed isolated checkout required")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*",name) or not re.fullmatch(r"[0-9a-f]{40}",commit):
        raise ValueError("Invalid name or commit")
    entries=[x for x in manifest["repositories"] if x["name"]==name]
    if len(entries)!=1: raise ValueError("Unknown or duplicate repository")
    root=Path(checkout).resolve()
    report_dir=Path(report_dir).resolve()
    if report_dir.is_relative_to(root): raise ValueError("Reports must be outside checkout")
    git=shutil.which("git")
    if not git: raise RuntimeError("git unavailable")
    # Minimal environment reduces accidental secret inheritance, but is not network or filesystem confinement.
    env={k:os.environ[k] for k in ("PATH","SystemRoot","WINDIR","TEMP","TMP","LANG","LC_ALL") if k in os.environ}
    env.update({"GIT_CONFIG_NOSYSTEM":"1","GIT_TERMINAL_PROMPT":"0","PYTHONDONTWRITEBYTECODE":"1"})
    with tempfile.TemporaryDirectory(prefix="adapt2us-check-home-") as home:
        env.update({"HOME":home,"USERPROFILE":home,"XDG_CONFIG_HOME":home})
        def git_read(*args):
            return subprocess.check_output([git,*args],cwd=root,env=env,text=True,timeout=15).strip()
        if Path(git_read("rev-parse","--show-toplevel")).resolve()!=root or git_read("rev-parse","HEAD")!=commit:
            raise ValueError("Checkout or commit mismatch")
        if git_read("status","--porcelain","--untracked-files=all"):
            raise ValueError("Checkout must be clean")
        commands=[(s["argv"],command(s["argv"]),safe_dir(root,s["cwd"])) for s in entries[0]["checks"]]
        report_dir.mkdir(parents=True,exist_ok=False)
        report={"repository":name,"commit":commit,"checks":[],"production_deployed":False,"status":"blocked" if not commands else "passed"}
        for i,(declared,argv,cwd) in enumerate(commands):
            log=report_dir/f"check-{i+1}.log"
            item={"argv":declared,"cwd":str(cwd.relative_to(root)),"log":log.name}
            try:
                with log.open("wb") as out:
                    p=subprocess.run(argv,cwd=cwd,env=env,stdout=out,stderr=subprocess.STDOUT,timeout=timeout,check=False)
                item.update(exit_code=p.returncode,status="passed" if p.returncode==0 else "failed")
            except (subprocess.TimeoutExpired,OSError) as exc:
                item.update(status="failed",error=type(exc).__name__)
            if log.exists():
                with log.open("rb") as src:
                    h=hashlib.sha256()
                    for chunk in iter(lambda:src.read(65536),b""): h.update(chunk)
                item["sha256"]=h.hexdigest()
            report["checks"].append(item)
            if item["status"]!="passed": report["status"]="failed";break
        if git_read("rev-parse","HEAD")!=commit:
            report["status"]="failed"
            report["blocker"]="Check altered commit"
        (report_dir/"CHECK_REPORT.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("manifest",type=Path);p.add_argument("name");p.add_argument("checkout",type=Path);p.add_argument("commit");p.add_argument("report_dir",type=Path)
    p.add_argument("--reviewed-isolated-checkout",action="store_true")
    a=p.parse_args()
    try:
        report=execute(json.loads(a.manifest.read_text(encoding="utf-8")),a.name,a.checkout,a.commit,a.report_dir,reviewed=a.reviewed_isolated_checkout)
    except (ValueError,PermissionError,RuntimeError,OSError,subprocess.SubprocessError) as exc:
        print("Blocked:",exc,file=sys.stderr);return 2
    print(json.dumps(report,indent=2))
    return 0 if report["status"]=="passed" else 2

if __name__=="__main__": sys.exit(main())
