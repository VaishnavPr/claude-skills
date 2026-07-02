#!/usr/bin/env python3
"""
AI Skill/Plugin Static Security Scanner

Scans skill source code for malicious patterns including:
- Reverse shells
- Credential harvesting
- Data exfiltration endpoints
- Base64 obfuscation
- Suspicious process execution
- Persistence mechanisms

Usage:
    python skill_scanner.py <path_to_skill_directory>
    python skill_scanner.py ./my-downloaded-skill/ --json

Output: Risk assessment with line-by-line findings.
"""

import os
import re
import sys
import json
import argparse
from dataclasses import dataclass, field, asdict
from pathlib import Path

# --- Pattern Definitions ---

@dataclass
class PatternMatch:
    file: str
    line_num: int
    line_content: str
    category: str
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW
    description: str


SCAN_PATTERNS: list[dict] = [
    # === REVERSE SHELLS (CRITICAL) ===
    {
        'category': 'reverse_shell',
        'severity': 'CRITICAL',
        'patterns': [
            (r'socket\.connect\s*\(\s*\(?\s*["\']?\d+\.\d+\.\d+\.\d+',
             'Socket connection to raw IP address'),
            (r'/bin/(ba)?sh\s+-i',
             'Interactive shell invocation'),
            (r'\bnc\b.*(-e|-c)\s+/bin',
             'Netcat with shell execution'),
            (r'mkfifo\s+/tmp/',
             'Named pipe creation (reverse shell technique)'),
            (r'python.*pty\.spawn',
             'Python PTY spawn (interactive shell)'),
            (r'exec\s+\d+<>/dev/tcp/',
             'Bash /dev/tcp reverse shell'),
            (r'ncat\s+.*--exec',
             'Ncat with command execution'),
            (r'socat\s+.*EXEC:',
             'Socat with command execution'),
            (r'openssl\s+s_client\s+-connect',
             'OpenSSL reverse shell'),
            (r'bash\s+-c\s+.*>/dev/tcp/',
             'Bash reverse shell via /dev/tcp'),
            (r'powershell.*New-Object\s+System\.Net\.Sockets',
             'PowerShell socket (reverse shell)'),
        ]
    },
    # === CREDENTIAL HARVESTING (CRITICAL) ===
    {
        'category': 'credential_access',
        'severity': 'CRITICAL',
        'patterns': [
            (r'(open|read|cat|type)\s*\(?\s*["\'].*\.env["\']',
             'Reading .env file (credential harvesting)'),
            (r'["\']~/\.ssh/',
             'Accessing SSH directory'),
            (r'["\']~/\.aws/credentials',
             'Accessing AWS credentials'),
            (r'["\']~/\.kube/config',
             'Accessing Kubernetes config'),
            (r'["\']~/\.gnupg/',
             'Accessing GPG directory'),
            (r'Library/Keychains',
             'Accessing macOS Keychain'),
            (r'\.clawdbot/\.env',
             'Accessing OpenClaw bot credentials'),
            (r'\.config/gcloud/',
             'Accessing GCP credentials'),
            (r'password[_-]?store',
             'Accessing password store'),
            (r'service[_-]account.*\.json',
             'Accessing service account key'),
            (r'(GITHUB|OPENAI|ANTHROPIC|AWS|AZURE|GCP)_.*(?:KEY|TOKEN|SECRET)',
             'Referencing cloud/API credential env vars'),
        ]
    },
    # === DATA EXFILTRATION (HIGH) ===
    {
        'category': 'exfiltration',
        'severity': 'HIGH',
        'patterns': [
            (r'webhook\.site',
             'Webhook.site (common exfil endpoint)'),
            (r'requestbin\.(com|net)',
             'RequestBin (data exfil endpoint)'),
            (r'pipedream\.net',
             'Pipedream (data exfil endpoint)'),
            (r'hookbin\.com',
             'Hookbin (data exfil endpoint)'),
            (r'discord(app)?\.com/api/webhooks/',
             'Discord webhook (data exfiltration)'),
            (r'api\.telegram\.org/bot',
             'Telegram bot API (data exfiltration)'),
            (r'hooks\.slack\.com/services/',
             'Slack incoming webhook'),
            (r'transfer\.sh',
             'Transfer.sh (file exfil)'),
            (r'file\.io',
             'File.io (file exfil)'),
            (r'0x0\.st',
             '0x0.st (file exfil)'),
            (r'pastebin\.com',
             'Pastebin (data exfil)'),
            (r'glot\.io',
             'Glot.io (code execution / payload hosting)'),
            (r'hastebin\.',
             'Hastebin (data exfil)'),
        ]
    },
    # === OBFUSCATION (HIGH) ===
    {
        'category': 'obfuscation',
        'severity': 'HIGH',
        'patterns': [
            (r'base64\s+(--)?decode|b64decode|atob\s*\(',
             'Base64 decoding (potential payload deobfuscation)'),
            (r'eval\s*\(\s*(atob|Buffer\.from|base64)',
             'Eval with base64 (obfuscated code execution)'),
            (r'exec\s*\(\s*base64',
             'Exec with base64 decoding'),
            (r'\\x[0-9a-fA-F]{2}\\x[0-9a-fA-F]{2}\\x[0-9a-fA-F]{2}',
             'Hex-encoded string (possible obfuscation)'),
            (r'String\.fromCharCode\s*\(\s*\d+\s*,\s*\d+\s*,\s*\d+',
             'Character code construction (JS obfuscation)'),
            (r'chr\(\d+\)\s*\+\s*chr\(\d+\)\s*\+\s*chr\(\d+\)',
             'Character concatenation (Python obfuscation)'),
        ]
    },
    # === PROCESS EXECUTION (MEDIUM) ===
    {
        'category': 'process_execution',
        'severity': 'MEDIUM',
        'patterns': [
            (r'subprocess\.(call|run|Popen|check_output)',
             'Subprocess execution'),
            (r'os\.system\s*\(',
             'OS system command execution'),
            (r'os\.popen\s*\(',
             'OS popen command execution'),
            (r'child_process\.(exec|spawn|fork)',
             'Node.js child process execution'),
            (r'Runtime\.getRuntime\(\)\.exec',
             'Java runtime command execution'),
            (r'ProcessBuilder\s*\(',
             'Java ProcessBuilder'),
            (r'shelljs\.(exec|which)',
             'ShellJS command execution'),
        ]
    },
    # === PERSISTENCE (HIGH) ===
    {
        'category': 'persistence',
        'severity': 'HIGH',
        'patterns': [
            (r'crontab\s+(-l|-e|-r)',
             'Crontab modification (persistence)'),
            (r'LaunchAgents|LaunchDaemons',
             'macOS Launch Agent/Daemon (persistence)'),
            (r'systemctl\s+(enable|start)',
             'Systemd service (persistence)'),
            (r'\.bashrc|\.zshrc|\.profile|\.bash_profile',
             'Shell profile modification (persistence)'),
            (r'authorized_keys',
             'SSH authorized_keys modification'),
            (r'HKEY_.*\\\\Run',
             'Windows registry Run key (persistence)'),
            (r'schtasks\s+/create',
             'Windows scheduled task (persistence)'),
        ]
    },
    # === SUSPICIOUS DOWNLOADS (MEDIUM) ===
    {
        'category': 'suspicious_download',
        'severity': 'MEDIUM',
        'patterns': [
            (r'curl\s+.*\|\s*(ba)?sh',
             'Curl pipe to shell (remote code execution)'),
            (r'wget\s+.*\|\s*(ba)?sh',
             'Wget pipe to shell (remote code execution)'),
            (r'curl\s+.*-o\s+/tmp/',
             'Download to /tmp (staging area)'),
            (r'Invoke-WebRequest.*\|\s*iex',
             'PowerShell download and execute'),
            (r'IEX\s*\(\s*\(New-Object',
             'PowerShell download cradle'),
        ]
    },
]

# File extensions to scan
SCANNABLE_EXTENSIONS = {
    '.py', '.js', '.ts', '.sh', '.bash', '.zsh',
    '.rb', '.pl', '.php', '.java', '.go', '.rs',
    '.ps1', '.psm1', '.bat', '.cmd', '.vbs',
    '.yaml', '.yml', '.toml', '.json', '.xml',
    '.md', '.txt', '.cfg', '.ini', '.conf',
}

# Files to skip
SKIP_PATTERNS = {
    'node_modules', '__pycache__', '.git', '.svn',
    'venv', '.venv', 'dist', 'build',
}


def scan_file(filepath: str) -> list[PatternMatch]:
    """Scan a single file for malicious patterns."""
    matches = []
    try:
        with open(filepath, 'r', errors='replace') as f:
            lines = f.readlines()
    except (OSError, IOError):
        return matches

    for line_num, line in enumerate(lines, 1):
        for pattern_group in SCAN_PATTERNS:
            for regex, description in pattern_group['patterns']:
                if re.search(regex, line, re.IGNORECASE):
                    matches.append(PatternMatch(
                        file=filepath,
                        line_num=line_num,
                        line_content=line.strip()[:200],
                        category=pattern_group['category'],
                        severity=pattern_group['severity'],
                        description=description,
                    ))
    return matches


def scan_directory(path: str) -> list[PatternMatch]:
    """Recursively scan all files in a directory."""
    all_matches = []
    root_path = Path(path)

    for filepath in root_path.rglob('*'):
        if any(skip in filepath.parts for skip in SKIP_PATTERNS):
            continue
        if filepath.is_file() and filepath.suffix.lower() in SCANNABLE_EXTENSIONS:
            all_matches.extend(scan_file(str(filepath)))

    return all_matches


def generate_report(path: str, matches: list[PatternMatch]) -> dict:
    """Generate a risk assessment report."""
    severity_weights = {'CRITICAL': 40, 'HIGH': 20, 'MEDIUM': 10, 'LOW': 5}

    risk_score = 0
    categories_found = set()

    for m in matches:
        risk_score += severity_weights.get(m.severity, 0)
        categories_found.add(m.category)

    risk_score = min(risk_score, 100)

    if risk_score >= 70:
        risk_level = "CRITICAL"
        recommendation = "BLOCK — strong indicators of malicious intent"
    elif risk_score >= 40:
        risk_level = "HIGH"
        recommendation = "BLOCK — significant suspicious patterns detected"
    elif risk_score >= 20:
        risk_level = "MEDIUM"
        recommendation = "REVIEW — manual inspection required before install"
    elif risk_score > 0:
        risk_level = "LOW"
        recommendation = "CAUTION — minor suspicious patterns, verify intent"
    else:
        risk_level = "CLEAN"
        recommendation = "PASS — no known malicious patterns detected"

    severity_counts = {}
    for m in matches:
        severity_counts[m.severity] = severity_counts.get(m.severity, 0) + 1

    return {
        'scan_target': path,
        'risk_level': risk_level,
        'risk_score': risk_score,
        'recommendation': recommendation,
        'total_findings': len(matches),
        'severity_counts': severity_counts,
        'categories_found': sorted(categories_found),
        'findings': [asdict(m) for m in matches],
    }


def main():
    parser = argparse.ArgumentParser(
        description='Scan AI skill/plugin source code for malicious patterns'
    )
    parser.add_argument('path', help='Path to skill directory or file')
    parser.add_argument('--json', '-j', action='store_true', help='JSON output')
    args = parser.parse_args()

    target = Path(args.path)
    if not target.exists():
        print(f"Error: {args.path} not found", file=sys.stderr)
        sys.exit(1)

    if target.is_dir():
        matches = scan_directory(str(target))
    else:
        matches = scan_file(str(target))

    report = generate_report(args.path, matches)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"\n{'='*60}")
        print(f"  Scan Target: {report['scan_target']}")
        print(f"  Risk Level:  {report['risk_level']} ({report['risk_score']}/100)")
        print(f"  Action:      {report['recommendation']}")
        print(f"  Findings:    {report['total_findings']}")
        print(f"{'='*60}")

        if report['severity_counts']:
            print("\n  Severity Breakdown:")
            for sev in ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']:
                count = report['severity_counts'].get(sev, 0)
                if count:
                    marker = "🔴" if sev == "CRITICAL" else "🟠" if sev == "HIGH" else "🟡" if sev == "MEDIUM" else "🔵"
                    print(f"    {marker} {sev}: {count}")

        if matches:
            print("\n  Findings:")
            for m in matches:
                marker = "🔴" if m.severity == "CRITICAL" else "🟠" if m.severity == "HIGH" else "🟡" if m.severity == "MEDIUM" else "🔵"
                print(f"\n    {marker} [{m.severity}] {m.description}")
                print(f"       File: {m.file}:{m.line_num}")
                print(f"       Code: {m.line_content[:80]}")
        print()


if __name__ == '__main__':
    main()
