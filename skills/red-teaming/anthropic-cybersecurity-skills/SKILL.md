---
name: anthropic-cybersecurity-skills
description: "Access 754 cybersecurity skills from the Anthropic Cybersecurity Skills library — covers 26 security domains mapped to MITRE ATT&CK, NIST CSF 2.0, MITRE ATLAS, D3FEND, and NIST AI RMF. Use when you need structured security workflows for threat hunting, DFIR, penetration testing, cloud security, malware analysis, etc."
version: 1.0.0
author: mukul975
license: Apache-2.0
metadata:
  hermes:
    tags: [cybersecurity, security-skills, mitre-attack, nist-csf, threat-hunting, dfir, penetration-testing, red-teaming]
    related_skills: [godmode, obscura]
---

# Anthropic Cybersecurity Skills Library

Access the largest open-source cybersecurity skills library for AI agents — 754 structured skills across 26 security domains, each mapped to 5 industry frameworks (MITRE ATT&CK, NIST CSF 2.0, MITRE ATLAS, D3FEND, NIST AI RMF).

**Location:** `~/.hermes/skills/red-teaming/anthropic-cybersecurity-skills/repo/skills/` (cloned repo)

## When to Use This Skill

Trigger when the user:
- Asks for a cybersecurity workflow or procedure
- Needs help with threat hunting, incident response, forensics, or penetration testing
- Wants to map security activities to MITRE ATT&CK, NIST CSF, or other frameworks
- Mentions specific security domains: cloud security, malware analysis, network security, etc.
- Needs structured step-by-step security guidance
- Wants to use security tools (Volatility3, Wireshark, Nmap, Burp Suite, etc.)

## How to Access Skills

Each skill is a directory under `~/.hermes/skills/red-teaming/anthropic-cybersecurity-skills/repo/skills/` containing:
- `SKILL.md` — Skill definition (YAML frontmatter + Markdown workflow)
- `references/` — Framework mappings, technical references
- `scripts/` — Helper scripts
- `assets/` — Templates and checklists

### Method 1: Direct file read (recommended)

```python
import os

# Example: Load the memory forensics skill
skill_path = "~/.hermes/skills/red-teaming/anthropic-cybersecurity-skills/repo/skills/performing-memory-forensics-with-volatility3/SKILL.md"
with open(skill_path, 'r') as f:
    content = f.read()
print(content)
```

### Method 2: Search by domain

Skills are organized by domain in directory names. Browse categories:

```bash
# List all skill directories
ls ~/.hermes/skills/red-teaming/anthropic-cybersecurity-skills/repo/skills/

# Search by keyword
ls ~/.hermes/skills/red-teaming/anthropic-cybersecurity-skills/repo/skills/ | grep -i "forensic"
ls ~/.hermes/skills/red-teaming/anthropic-cybersecurity-skills/repo/skills/ | grep -i "cloud"
ls ~/.hermes/skills/red-teaming/anthropic-cybersecurity-skills/repo/skills/ | grep -i "malware"
```

### Method 3: Use skill frontmatter for discovery

Each SKILL.md has YAML frontmatter with tags, domain, and framework mappings. Search by tags:

```python
import os, yaml

skills_dir = "~/.hermes/skills/red-teaming/anthropic-cybersecurity-skills/repo/skills/"
target_tag = "memory-analysis"

for skill_name in os.listdir(skills_dir):
    skill_file = os.path.join(skills_dir, skill_name, "SKILL.md")
    if os.path.exists(skill_file):
        with open(skill_file, 'r') as f:
            content = f.read()
        # Parse YAML frontmatter
        if content.startswith('---'):
            end = content.find('---', 3)
            frontmatter = yaml.safe_load(content[3:end])
            if target_tag in frontmatter.get('tags', []):
                print(f"Found: {skill_name}")
```

## Example Skills by Domain

### Digital Forensics
- `performing-memory-forensics-with-volatility3` — Memory dump analysis with Volatility3
- `analyzing-disk-image-with-autopsy` — Disk forensics with Autopsy
- `acquiring-disk-image-with-dd-and-dcfldd` — Disk imaging procedures

### Threat Hunting
- `hunting-for-credential-dumping-lsass` — LSASS credential access detection
- `analyzing-windows-event-logs-for-credential-access` — Windows event log analysis
- `detecting-lateral-movement-with-splunk` — Splunk-based lateral movement detection

### Cloud Security
- `analyzing-aws-cloudtrail-logs` — AWS log analysis for threats
- `hardening-aws-iam-policies` — IAM security hardening
- `scanning-container-images-with-trivy` — Container vulnerability scanning

### Web Application Security
- `testing-for-sql-injection` — SQL injection testing methodology
- `testing-for-xss` — Cross-site scripting detection
- `testing-for-ssrf` — Server-side request forgery testing

### Malware Analysis
- `analyzing-malware-with-ghidra` — Reverse engineering with Ghidra
- `analyzing-cobalt-strike-beacon-configuration` — Cobalt Strike analysis
- `analyzing-bootkit-and-rootkit-samples` — Rootkit detection

## Framework Mappings

Every skill maps to 5 frameworks:

| Framework | Example Mapping |
|-----------|-----------------|
| MITRE ATT&CK | T1003 (Credential Dumping) |
| NIST CSF 2.0 | DE.CM-01 (Monitoring) |
| MITRE ATLAS | AML.T0047 (ML Model Extraction) |
| MITRE D3FEND | D3-NTA (Network Traffic Analysis) |
| NIST AI RMF | MEASURE-2.6 (AI Bias Testing) |

## Integrating Skills into Workflows

When solving a security problem:

1. **Identify the domain** — forensics, threat hunting, pentesting, etc.
2. **Find relevant skills** — search by keyword or browse domain directories
3. **Read the SKILL.md** — includes prerequisites, workflow steps, verification
4. **Follow the workflow** — step-by-step instructions with specific commands
5. **Map to frameworks** — reference ATT&CK techniques, NIST categories

## Common Workflows

### Incident Response
```
analyzing-windows-event-logs-for-credential-access
→ hunting-for-credential-dumping-lsass
→ detecting-lateral-movement-with-splunk
→ performing-memory-forensics-with-volatility3
```

### Penetration Testing
```
performing-network-reconnaissance-with-nmap
→ testing-for-sql-injection
→ testing-for-xss
→ exploiting-common-web-vulnerabilities
```

### Cloud Security Assessment
```
analyzing-aws-cloudtrail-logs
→ hardening-aws-iam-policies
→ scanning-container-images-with-trivy
→ auditing-kubernetes-rbac
```

## Pitfalls

1. **Skills are reference material** — They provide structured workflows, not automated scripts
2. **Prerequisites vary** — Each skill lists required tools, access levels, and environment
3. **Framework mappings are current as of v1.0.0** — ATT&CK v19 (April 2026) may update mappings
4. **Skills assume Linux/macOS** — Some commands may need adjustment for Windows
5. **Large library** — 754 skills; use search/filter rather than browsing all
6. **Community project** — Not officially affiliated with Anthropic; verify critical procedures

## Source

- GitHub: [mukul975/Anthropic-Cybersecurity-Skills](https://github.com/mukul975/Anthropic-Cybersecurity-Skills)
- License: Apache-2.0
- Skills count: 754
- Domains: 26
- Frameworks: 5 (MITRE ATT&CK, NIST CSF 2.0, MITRE ATLAS, D3FEND, NIST AI RMF)