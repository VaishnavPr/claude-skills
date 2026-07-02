#!/usr/bin/env python3
"""
Create a pull request on Bitbucket Server via REST API.

Usage:
    python3 create_bitbucket_pr.py \
        --project CN --repo ng-zt-ui \
        --branch BWVONE-48060-fix-legacy-clients \
        --target develop \
        --title "BWVONE-48060: fix legacy clients filter" \
        --jira BWVONE-48060 \
        --escalation ZTESC-5209 \
        --description "Fixes the version comparison bug"
"""

import argparse
import json
import sys
import os

sys.path.insert(0, os.path.expanduser("~/EAA/dexp-ai-tools/src"))

from dexp_ai_tools.clients.bitbucket import BitbucketClient
from dexp_ai_tools.core.logging import get_logger

logger = get_logger("create_bitbucket_pr")

# Repo-to-project mapping for convenience
REPO_MAP = {
    "ng-zt-ui": {"project": "CN", "target": "develop"},
    "crux": {"project": "CN", "target": "develop"},
    "leo": {"project": "CN", "target": "develop"},
    "zt-core": {"project": "CN", "target": "develop"},
    "zt-ucs": {"project": "CN", "target": "develop"},
    "mgmt-apps": {"project": "EAA", "target": "master"},
    "agent": {"project": "EAA", "target": "master"},
    "configsentry": {"project": "EAA", "target": "master"},
    "hubble": {"project": "EAA", "target": "master"},
    "bigbang": {"project": "EAA", "target": "master"},
    "mgmtorch": {"project": "EAA", "target": "master"},
    "leda": {"project": "EAA", "target": "master"},
}


def create_pr(
    project: str,
    repo: str,
    branch: str,
    target: str,
    title: str,
    description: str,
) -> dict:
    """
    Create a Bitbucket pull request.
    
    Returns:
        Dict with PR metadata including id and URL
    """
    client = BitbucketClient(project, repo)
    
    payload = {
        "title": title,
        "description": description,
        "fromRef": {
            "id": f"refs/heads/{branch}",
            "repository": {
                "slug": repo,
                "project": {"key": project},
            },
        },
        "toRef": {
            "id": f"refs/heads/{target}",
            "repository": {
                "slug": repo,
                "project": {"key": project},
            },
        },
    }
    
    result = client.post("pull-requests", json_data=payload)
    return result


def build_pr_description(
    summary: str,
    jira_key: str,
    escalation_key: str | None = None,
    root_cause: str = "",
    fix: str = "",
    testing: str = "",
    customer: str = "",
) -> str:
    """Build a standardized PR description."""
    lines = ["## Summary", "", summary, ""]
    
    if escalation_key:
        cust = f" ({customer})" if customer else ""
        lines.append(f"**Related escalation:** {escalation_key}{cust}")
    
    lines.append(
        f"**Jira:** [{jira_key}]"
        f"(https://track.akamai.com/jira/browse/{jira_key})"
    )
    lines.append("")
    
    if root_cause:
        lines.extend(["## Root Cause", "", root_cause, ""])
    
    if fix:
        lines.extend(["## Fix", "", fix, ""])
    
    if testing:
        lines.extend(["## Testing", "", testing, ""])
    
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Create a Bitbucket pull request"
    )
    parser.add_argument("--project", "-p", help="Bitbucket project key (e.g., CN)")
    parser.add_argument("--repo", "-r", required=True, help="Repository slug (e.g., ng-zt-ui)")
    parser.add_argument("--branch", "-b", required=True, help="Source branch name")
    parser.add_argument("--target", "-t", help="Target branch (default: auto-detected from repo map)")
    parser.add_argument("--title", required=True, help="PR title")
    parser.add_argument("--description", "-d", default="", help="PR description (markdown)")
    parser.add_argument("--jira", "-j", help="BWVONE Jira ticket key")
    parser.add_argument("--escalation", "-e", help="ZTESC escalation ticket key")
    parser.add_argument("--customer", "-c", help="Customer name")
    
    args = parser.parse_args()
    
    # Auto-detect project and target from repo map
    project = args.project
    target = args.target
    
    if args.repo in REPO_MAP:
        if not project:
            project = REPO_MAP[args.repo]["project"]
        if not target:
            target = REPO_MAP[args.repo]["target"]
    
    if not project:
        print("Error: --project required (could not auto-detect)", file=sys.stderr)
        sys.exit(1)
    if not target:
        print("Error: --target required (could not auto-detect)", file=sys.stderr)
        sys.exit(1)
    
    description = args.description
    
    # If no description but jira/escalation provided, build a template
    if not description and args.jira:
        description = build_pr_description(
            summary=args.title,
            jira_key=args.jira,
            escalation_key=args.escalation,
            customer=args.customer or "",
        )
    
    try:
        result = create_pr(
            project=project,
            repo=args.repo,
            branch=args.branch,
            target=target,
            title=args.title,
            description=description,
        )
        
        pr_id = result.get("id")
        pr_url = (
            f"https://git.source.akamai.com/projects/{project}"
            f"/repos/{args.repo}/pull-requests/{pr_id}"
        )
        
        print(f"PR created successfully!")
        print(f"  ID:  {pr_id}")
        print(f"  URL: {pr_url}")
        print(f"  {args.branch} -> {target}")
        
    except Exception as e:
        print(f"Error creating PR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
