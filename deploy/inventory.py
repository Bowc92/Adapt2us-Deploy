"""Read-only inventory using fixed official API endpoints.
No raw responses, tokens, environment values or account identifiers in reports.
"""
import argparse
import json
import os
import re
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from pathlib import Path

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def get_json(url, token):
    if not token:
        raise ValueError("Read-only API token required")
    if not url.startswith(("https://api.cloudflare.com/client/v4/", "https://api.github.com/repos/")):
        raise ValueError("Unapproved API endpoint")
    req = Request(url, headers={"Authorization":"Bearer "+token,"Accept":"application/json",
                                "User-Agent":"ADAPT2US-Deploy/0.1"}, method="GET")
    try:
        with build_opener(NoRedirect()).open(req,timeout=20) as response:
            data=response.read(2_000_001)
            if len(data)>2_000_000:
                raise RuntimeError("API response too large")
            return json.loads(data)
    except HTTPError as e:
        raise RuntimeError("API request failed: HTTP "+str(e.code)) from None
    except (URLError,TimeoutError):
        raise RuntimeError("API request unavailable") from None

def github_info(repository, token, transport=get_json):
    if not isinstance(repository,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9][A-Za-z0-9_.-]*",repository):
        raise ValueError("Invalid repository")
    data=transport("https://api.github.com/repos/"+repository,token)
    if data.get("full_name","").lower()!=repository.lower():
        raise RuntimeError("Repository identity mismatch")
    return {"repository":data["full_name"],"default_branch":data.get("default_branch"),
            "archived":data.get("archived"),"private":data.get("private")}

def cloudflare_info(account, project, provider, token, transport=get_json):
    if not isinstance(account,str) or not re.fullmatch(r"[a-fA-F0-9]{32}",account):
        raise ValueError("Invalid Cloudflare account ID")
    if not isinstance(project,str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}",project):
        raise ValueError("Invalid project")
    base="https://api.cloudflare.com/client/v4/accounts/"+account
    def read(path):
        data=transport(base+path,token)
        if data.get("success") is not True:
            raise RuntimeError("Cloudflare request unsuccessful")
        return data.get("result")
    if provider=="pages":
        data=read("/pages/projects/"+project)
        if not isinstance(data,dict) or data.get("name")!=project:
            raise RuntimeError("Cloudflare project identity mismatch")
        source=data.get("source") or {}
        cfg=source.get("config") or {}
        return {"provider":"pages","project":project,"domains":data.get("domains",[]),
                "source_type":source.get("type"),"source_owner":cfg.get("owner"),
                "source_repo":cfg.get("repo_name"),"production_branch":data.get("production_branch"),
                "mapping_verified":False}
    if provider=="workers":
        data=read("/workers/scripts/"+project+"/deployments")
        if not isinstance(data,dict) or not isinstance(data.get("deployments"),list):
            raise RuntimeError("Unexpected Worker deployment response")
        # Deployment list is not proof of a custom-domain or Git mapping.
        deployments=data["deployments"]
        return {"provider":"workers","project":project,
                "deployment_count_returned":len(deployments),
                "deployment_ids":[x.get("id") for x in deployments if isinstance(x,dict)],
                "mapping_verified":False}
    raise ValueError("Unknown provider")

def main():
    p=argparse.ArgumentParser(description="Read-only deployment inventory")
    p.add_argument("manifest",type=Path)
    a=p.parse_args()
    data=json.loads(a.manifest.read_text(encoding="utf-8"))
    rows=[]
    for target in data["targets"]:
        row={"product":target["product"],"host":target["host"],"mapping_verified":False}
        rows.append(row)
        for name,fn in [
          ("github",lambda:github_info(target.get("repository"),os.environ.get("GITHUB_TOKEN"))),
          ("cloudflare",lambda:cloudflare_info(os.environ.get("CLOUDFLARE_ACCOUNT_ID"),target.get("project"),target.get("provider"),os.environ.get("CLOUDFLARE_API_TOKEN")))]:
            try:
                row[name]=fn()
            except (ValueError,RuntimeError,KeyError,TypeError):
                row[name]={"status":"unavailable_or_unconfigured"}
    print(json.dumps({"read_only":True,"targets":rows},indent=2))
    return 2 if any(not row["mapping_verified"] for row in rows) else 0

if __name__=="__main__":
    raise SystemExit(main())
