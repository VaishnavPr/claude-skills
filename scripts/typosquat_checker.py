#!/usr/bin/env python3
"""
Typosquatting Detector for AI Skill/Plugin Marketplaces

Checks a candidate package name against a list of known legitimate packages
and flags potential typosquatting attempts.

Usage:
    python typosquat_checker.py <candidate_name> [--registry <file>]
    python typosquat_checker.py "gogle-drive" --registry known_packages.txt

Output: JSON with risk assessment and matched patterns.
"""

import sys
import json
import re
import argparse
from typing import Optional

# --- Levenshtein Distance ---
def levenshtein(s1: str, s2: str) -> int:
    if len(s1) < len(s2):
        return levenshtein(s2, s1)
    if len(s2) == 0:
        return len(s1)
    prev_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        curr_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = prev_row[j + 1] + 1
            deletions = curr_row[j] + 1
            substitutions = prev_row[j] + (c1 != c2)
            curr_row.append(min(insertions, deletions, substitutions))
        prev_row = curr_row
    return prev_row[-1]


# --- Homoglyph Map (common confusable characters) ---
HOMOGLYPHS = {
    'a': ['а', 'ɑ', 'α'],       # Latin a vs Cyrillic а, etc.
    'c': ['с', 'ϲ'],             # Latin c vs Cyrillic с
    'e': ['е', 'ё', 'ε'],
    'i': ['і', 'ι', 'ɪ'],
    'o': ['о', 'ο', '0'],        # Latin o vs Cyrillic о vs zero
    'p': ['р', 'ρ'],             # Latin p vs Cyrillic р
    's': ['ѕ', 'ꜱ'],
    'x': ['х', 'χ'],             # Latin x vs Cyrillic х
    'y': ['у', 'γ'],
    'l': ['1', 'ɩ', 'ⅼ'],       # Lowercase L vs 1
    'n': ['ո', 'ṇ'],
    'd': ['ԁ', 'ɗ'],
    'g': ['ɡ', 'ɢ'],
    'h': ['һ', 'ḥ'],
    'k': ['κ', 'ḳ'],
    'w': ['ω', 'ẃ'],
}


def contains_homoglyphs(name: str) -> list[str]:
    """Detect non-ASCII characters that visually resemble ASCII."""
    findings = []
    for i, char in enumerate(name):
        if ord(char) > 127:
            for latin, confusables in HOMOGLYPHS.items():
                if char in confusables:
                    findings.append(
                        f"Position {i}: '{char}' (U+{ord(char):04X}) "
                        f"resembles Latin '{latin}'"
                    )
                    break
            else:
                findings.append(
                    f"Position {i}: '{char}' (U+{ord(char):04X}) "
                    f"is non-ASCII (suspicious)"
                )
    return findings


# --- Pattern-Based Detection ---
def detect_patterns(candidate: str, known: list[str]) -> list[dict]:
    """Detect specific typosquatting patterns against known packages."""
    results = []
    candidate_lower = candidate.lower().strip()
    candidate_normalized = re.sub(r'[-_.]', '', candidate_lower)

    for pkg in known:
        pkg_lower = pkg.lower().strip()
        pkg_normalized = re.sub(r'[-_.]', '', pkg_lower)

        if candidate_lower == pkg_lower:
            continue  # Exact match, not typosquatting

        findings = {}

        # 1. Edit distance
        dist = levenshtein(candidate_lower, pkg_lower)
        if dist <= 2:
            findings['edit_distance'] = {
                'distance': dist,
                'technique': 'character_swap_or_typo'
            }

        # 2. Normalized match (separator manipulation)
        if candidate_normalized == pkg_normalized and candidate_lower != pkg_lower:
            findings['separator_manipulation'] = {
                'candidate_normalized': candidate_normalized,
                'technique': 'hyphen_underscore_dot_swap'
            }

        # 3. Prefix/suffix additions
        if (candidate_lower.startswith(pkg_lower + '-') or
            candidate_lower.startswith(pkg_lower + '_') or
            candidate_lower.endswith('-' + pkg_lower) or
            candidate_lower.endswith('_' + pkg_lower)):
            findings['prefix_suffix'] = {
                'base_package': pkg_lower,
                'technique': 'prefix_suffix_addition'
            }

        # 4. Version suffix squatting
        version_pattern = re.compile(
            rf'^{re.escape(pkg_lower)}[-_]?(v?\d+[\d.]*|latest|new|pro|plus|updated)$'
        )
        if version_pattern.match(candidate_lower):
            findings['version_suffix'] = {
                'base_package': pkg_lower,
                'technique': 'version_or_modifier_suffix'
            }

        # 5. Scope squatting (@org/name)
        cand_parts = candidate_lower.split('/')
        pkg_parts = pkg_lower.split('/')
        if (len(cand_parts) == 2 and len(pkg_parts) == 2 and
            cand_parts[1] == pkg_parts[1] and cand_parts[0] != pkg_parts[0]):
            scope_dist = levenshtein(cand_parts[0], pkg_parts[0])
            if scope_dist <= 2:
                findings['scope_squatting'] = {
                    'candidate_scope': cand_parts[0],
                    'legitimate_scope': pkg_parts[0],
                    'technique': 'scope_squatting'
                }

        if findings:
            results.append({
                'legitimate_package': pkg,
                'findings': findings
            })

    return results


def assess_risk(candidate: str, known: list[str]) -> dict:
    """Full risk assessment for a candidate package name."""
    homoglyphs = contains_homoglyphs(candidate)
    patterns = detect_patterns(candidate, known)

    risk_score = 0
    risk_factors = []

    if homoglyphs:
        risk_score += 90
        risk_factors.append(f"Contains {len(homoglyphs)} homoglyph character(s)")

    for match in patterns:
        for technique, detail in match['findings'].items():
            if technique == 'edit_distance':
                dist = detail['distance']
                risk_score += (3 - dist) * 30  # dist=1 → 60, dist=2 → 30
                risk_factors.append(
                    f"Edit distance {dist} from '{match['legitimate_package']}'"
                )
            elif technique == 'separator_manipulation':
                risk_score += 50
                risk_factors.append(
                    f"Separator variant of '{match['legitimate_package']}'"
                )
            elif technique == 'version_suffix':
                risk_score += 40
                risk_factors.append(
                    f"Version/modifier suffix on '{match['legitimate_package']}'"
                )
            elif technique == 'scope_squatting':
                risk_score += 70
                risk_factors.append(
                    f"Scope squatting '{match['legitimate_package']}'"
                )
            elif technique == 'prefix_suffix':
                risk_score += 30
                risk_factors.append(
                    f"Prefix/suffix of '{match['legitimate_package']}'"
                )

    risk_score = min(risk_score, 100)

    if risk_score >= 70:
        risk_level = "HIGH"
        recommendation = "BLOCK — very likely typosquatting"
    elif risk_score >= 40:
        risk_level = "MEDIUM"
        recommendation = "REVIEW — manual inspection required before install"
    elif risk_score > 0:
        risk_level = "LOW"
        recommendation = "CAUTION — minor similarity detected, verify publisher"
    else:
        risk_level = "NONE"
        recommendation = "PASS — no known typosquatting patterns detected"

    return {
        'candidate': candidate,
        'risk_level': risk_level,
        'risk_score': risk_score,
        'recommendation': recommendation,
        'risk_factors': risk_factors,
        'homoglyph_findings': homoglyphs,
        'pattern_matches': patterns,
    }


# --- Default Known Packages (AI agent ecosystem) ---
DEFAULT_KNOWN_PACKAGES = [
    # Common AI agent skill/plugin names
    "google-drive", "google-docs", "google-sheets", "google-calendar",
    "slack-integration", "discord-bot", "telegram-bot",
    "github-actions", "gitlab-ci", "bitbucket-pipes",
    "aws-s3", "aws-lambda", "azure-functions", "gcp-storage",
    "openai-api", "anthropic-api", "claude-api",
    "crypto-wallet", "bitcoin-tracker", "ethereum-tracker",
    "polymarket-api", "polymarket-bot",
    "youtube-downloader", "youtube-transcript", "youtube-analytics",
    "auto-updater", "system-monitor", "file-manager",
    "web-scraper", "web-search", "browser-automation",
    "database-connector", "redis-cache", "postgres-connector",
    "email-sender", "smtp-client", "calendar-sync",
]


def main():
    parser = argparse.ArgumentParser(
        description='Check package name for typosquatting patterns'
    )
    parser.add_argument('candidate', help='Package name to check')
    parser.add_argument(
        '--registry', '-r',
        help='File with known legitimate package names (one per line)',
        default=None
    )
    parser.add_argument(
        '--json', '-j',
        action='store_true',
        help='Output as JSON'
    )
    args = parser.parse_args()

    if args.registry:
        with open(args.registry) as f:
            known = [line.strip() for line in f if line.strip()]
    else:
        known = DEFAULT_KNOWN_PACKAGES

    result = assess_risk(args.candidate, known)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"\n{'='*60}")
        print(f"  Package: {result['candidate']}")
        print(f"  Risk:    {result['risk_level']} ({result['risk_score']}/100)")
        print(f"  Action:  {result['recommendation']}")
        print(f"{'='*60}")
        if result['risk_factors']:
            print("\n  Risk Factors:")
            for factor in result['risk_factors']:
                print(f"    ⚠  {factor}")
        if result['homoglyph_findings']:
            print("\n  Homoglyph Detections:")
            for finding in result['homoglyph_findings']:
                print(f"    🔍 {finding}")
        print()


if __name__ == '__main__':
    main()
