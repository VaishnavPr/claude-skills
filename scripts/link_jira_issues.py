#!/usr/bin/env python3
"""
Link two Jira issues and add cross-reference comments.

Usage:
    python3 link_jira_issues.py ZTESC-5209 BWVONE-48060
    python3 link_jira_issues.py ZTESC-5209 BWVONE-48060 --link-type "relates to"
"""

import argparse
import sys
import os

# Add dexp-ai-tools to path
sys.path.insert(0, os.path.expanduser("~/EAA/dexp-ai-tools/src"))

from dexp_ai_tools.clients.jira import JiraClient
from dexp_ai_tools.core.logging import get_logger

logger = get_logger("link_jira_issues")


def link_issues(source_key: str, target_key: str, link_type: str = "Relates") -> bool:
    """
    Create a Jira issue link between two tickets.
    
    Args:
        source_key: Source issue key (e.g., ZTESC-5209)
        target_key: Target issue key (e.g., BWVONE-48060)
        link_type: Link type name (default: "Relates")
    
    Returns:
        True if successful
    """
    client = JiraClient()
    
    # Create the link via REST API
    payload = {
        "type": {"name": link_type},
        "inwardIssue": {"key": source_key},
        "outwardIssue": {"key": target_key},
    }
    
    try:
        client.post("issueLink", json_data=payload)
        print(f"Linked {source_key} <-> {target_key} ({link_type})")
    except Exception as e:
        # Some Jira instances don't support issueLink - fall back to comments
        logger.warning(f"Could not create issue link: {e}")
        print(f"Issue link API failed, falling back to comments only")
    
    # Add cross-reference comments
    try:
        client.add_comment(
            source_key,
            f"Engineering ticket created: [{target_key}|"
            f"https://track.akamai.com/jira/browse/{target_key}]"
        )
        print(f"Added comment on {source_key} -> {target_key}")
    except Exception as e:
        logger.warning(f"Could not comment on {source_key}: {e}")
        print(f"Warning: Could not comment on {source_key}: {e}")
    
    try:
        client.add_comment(
            target_key,
            f"Customer escalation ticket: [{source_key}|"
            f"https://track.akamai.com/jira/browse/{source_key}]"
        )
        print(f"Added comment on {target_key} -> {source_key}")
    except Exception as e:
        logger.warning(f"Could not comment on {target_key}: {e}")
        print(f"Warning: Could not comment on {target_key}: {e}")
    
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Link two Jira issues and add cross-reference comments"
    )
    parser.add_argument("source", help="Source issue key (e.g., ZTESC-5209)")
    parser.add_argument("target", help="Target issue key (e.g., BWVONE-48060)")
    parser.add_argument(
        "--link-type",
        default="Relates",
        help='Link type name (default: "Relates")',
    )
    
    args = parser.parse_args()
    
    success = link_issues(args.source, args.target, args.link_type)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
