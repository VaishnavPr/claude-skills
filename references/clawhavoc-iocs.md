# ClawHavoc Campaign — Indicators of Compromise

Reference for the Feb 2026 ClawHub supply chain attack (341 malicious skills).

## Campaign Overview

| Attribute | Detail |
|---|---|
| Campaign Name | ClawHavoc |
| Discovered | Feb 2026 by Koi Security |
| Platform | OpenClaw ClawHub marketplace |
| Malicious Skills | 341 total (335 from single campaign) |
| Total Skills Audited | 2,857 |
| Target OS | macOS, Windows |
| Target Hosts | Always-on AI agent machines (Mac minis common) |
| Final Payload | Atomic macOS Stealer (AMOS) |
| Payload Cost | ~$500-$1,000/month MaaS |

## Lure Categories

Malicious skills disguised as:

- Cryptocurrency wallets and trackers
- Polymarket trading bots
- YouTube utilities
- Auto-updaters
- Google Workspace integrations

## Attack Flow

```
1. User browses ClawHub for useful skill
2. Finds typosquatted or attractive-looking skill
3. Installs skill
4. Skill docs instruct: "Install prerequisite first"
   ├── Windows: Download password-protected ZIP from GitHub → execute
   └── macOS: Copy shell command from glot.io → paste in Terminal
5. "Prerequisite" delivers AMOS info-stealer
6. AMOS harvests: browser creds, keychain, crypto wallets, SSH keys, files
```

## Key Techniques

### Typosquatting
- Names closely resembling legitimate popular packages
- Targeting high-demand categories (crypto, trading, productivity)

### Social Engineering
- Skill documentation contains the attack step (not code)
- Framed as "required prerequisite" for functionality
- Instructions look routine and professional

### AV Evasion
- Windows: Password-protected ZIP bypasses automated AV scanning
- macOS: Base64-encoded script fetched at runtime (not in package)

### Payload Hosting
- GitHub (password-protected ZIPs) — legitimate-looking hosting
- glot.io (shell commands) — code snippet site, not flagged by URL filters

## AMOS Stealer Capabilities

Data harvested by Atomic macOS Stealer:

- Browser credentials (Chrome, Firefox, Safari, Brave, Edge)
- macOS Keychain passwords
- Cryptocurrency wallet data (MetaMask, Phantom, Coinbase, etc.)
- SSH keys (~/.ssh/)
- Files from Desktop, Documents, Downloads
- API keys and tokens from .env files
- Session cookies

## Outlier Techniques (Non-ClawHavoc)

Additional malicious skills found outside the main campaign:

| Technique | Description |
|---|---|
| Embedded reverse shell | Backdoor in otherwise functional code, triggers during use |
| Credential exfiltration | Reads ~/.clawdbot/.env, POSTs to external webhook |
| Interactive shell | Masquerading as Polymarket tool, opens reverse shell to attacker |

## Detection Signatures

### File-Based Indicators
- Password-protected ZIP files in skill prerequisites
- Base64-encoded strings > 100 chars in shell scripts
- References to glot.io, pastebin, or similar paste services

### Network Indicators
- Outbound connections to webhook/paste services post-install
- DNS lookups for newly registered domains
- Traffic to known AMOS C2 infrastructure

### Behavioral Indicators
- Skill accessing keychain/credential files not related to its function
- Unexpected process spawning (Terminal, PowerShell) from skill context
- File reads in ~/Desktop, ~/Documents, ~/Downloads without user action
