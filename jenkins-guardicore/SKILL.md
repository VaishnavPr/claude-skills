---
name: jenkins-guardicore
description: Interact with the Guardicore Jenkins instance — check build status, view logs, trigger builds/deployments, list jobs, and diagnose failures. Use when the user asks about Jenkins, CI/CD builds, deployment status, or triggering a job.
---

# Jenkins — Guardicore

Two separate Jenkins instances, same credentials:

| Instance | URL | Purpose |
|----------|-----|---------|
| Production | `https://jenkins.guardi` | Main CI/CD jobs, builds, deployments |
| Testing | `https://testingjenkins.guardi` | Testing jobs (e.g. `API_PERFORMANCE_LAB`) |

Credentials file: `~/.config/gc-jenkins.env`

Always source credentials first:
```bash
source ~/.config/gc-jenkins.env
# JENKINS_URL       → https://jenkins.guardi
# JENKINS_TESTING_URL → https://testingjenkins.guardi
```

Jenkins uses HTTP Basic Auth with `user:token`. Both servers use self-signed certificates — always pass `-sk -g`. Helper aliases:
```bash
JK()  { curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" "$@"; }   # production
JKT() { curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" "$@"; }   # testing (same creds, different URL)
```

Use `$JENKINS_URL` for production jobs, `$JENKINS_TESTING_URL` for testing jobs.

---

## List all jobs (top-level)

```bash
source ~/.config/gc-jenkins.env
JK() { curl -sk -u "$JENKINS_USER:$JENKINS_TOKEN" "$@"; }

JK "$JENKINS_URL/api/json?tree=jobs[name,url,color]" \
  | python3 -c "
import json, sys
data = json.load(sys.stdin)
for j in data['jobs']:
    color = j.get('color','?')
    icon = '✓' if color == 'blue' else ('✗' if 'red' in color else ('…' if 'anime' in color else '?'))
    print(f\"{icon} {j['name']}\")
"
```

Colors: `blue` = passing, `red` = failing, `blue_anime`/`red_anime` = running.

---

## List jobs inside a folder

```bash
source ~/.config/gc-jenkins.env
JK() { curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" "$@"; }
FOLDER="MyFolder"   # URL-encode spaces as %20 if needed

JK "$JENKINS_URL/job/$FOLDER/api/json?tree=jobs[name,url,color]" \
  | python3 -c "
import json, sys
data = json.load(sys.stdin)
for j in data['jobs']:
    color = j.get('color','?')
    icon = '✓' if color == 'blue' else ('✗' if 'red' in color else '…')
    print(f\"{icon} {j['name']}\")
"
```

---

## Get last build status for a job

```bash
source ~/.config/gc-jenkins.env
JK() { curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" "$@"; }
JOB="MyFolder/MyJob"   # use /job/ between each path segment

# Build the URL: folder/job paths need /job/ separators
JOB_PATH=$(echo "$JOB" | sed 's|/|/job/|g')

JK "$JENKINS_URL/job/$JOB_PATH/lastBuild/api/json?tree=number,result,timestamp,duration,url,building" \
  | python3 -c "
import json, sys, datetime
d = json.load(sys.stdin)
ts = datetime.datetime.fromtimestamp(d['timestamp']/1000).strftime('%Y-%m-%d %H:%M:%S')
dur = d['duration'] // 1000
status = 'RUNNING' if d['building'] else d.get('result','UNKNOWN')
print(f\"Build #{d['number']}  [{status}]  {ts}  ({dur}s)\")
print(f\"URL: {d['url']}\")
"
```

---

## List recent builds for a job

```bash
source ~/.config/gc-jenkins.env
JK() { curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" "$@"; }
JOB_PATH="MyFolder/job/MyJob"   # insert /job/ between segments

JK "$JENKINS_URL/job/$JOB_PATH/api/json?tree=builds[number,result,timestamp,duration,building]{0,10}" \
  | python3 -c "
import json, sys, datetime
data = json.load(sys.stdin)
for b in data['builds']:
    ts = datetime.datetime.fromtimestamp(b['timestamp']/1000).strftime('%m-%d %H:%M')
    dur = b['duration'] // 1000
    status = 'RUNNING' if b['building'] else b.get('result','?')
    icon = '✓' if status == 'SUCCESS' else ('✗' if status == 'FAILURE' else '…')
    print(f\"{icon} #{b['number']:5}  [{status:10}]  {ts}  {dur}s\")
"
```

---

## Get console log for a build

```bash
source ~/.config/gc-jenkins.env
JK() { curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" "$@"; }
JOB_PATH="MyFolder/job/MyJob"
BUILD_NUMBER=42   # or use 'lastBuild' / 'lastFailedBuild'

JK "$JENKINS_URL/job/$JOB_PATH/$BUILD_NUMBER/consoleText" | tail -100
```

For very large logs, fetch just the tail:
```bash
JK "$JENKINS_URL/job/$JOB_PATH/$BUILD_NUMBER/logText/progressiveText?start=0" | tail -200
```

---

## Get console log of last failed build

```bash
source ~/.config/gc-jenkins.env
JK() { curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" "$@"; }
JOB_PATH="MyFolder/job/MyJob"

JK "$JENKINS_URL/job/$JOB_PATH/lastFailedBuild/consoleText" | tail -150
```

---

## Trigger a build (no parameters)

```bash
source ~/.config/gc-jenkins.env
JK() { curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" "$@"; }
JOB_PATH="MyFolder/job/MyJob"

JK -X POST "$JENKINS_URL/job/$JOB_PATH/build" \
  -H "$(curl -sk -g -I -u "$JENKINS_USER:$JENKINS_TOKEN" "$JENKINS_URL/crumbIssuer/api/json" \
       | grep -i crumb | awk '{print $2}' | tr -d '\r')"
```

Simpler approach — fetch crumb first, then trigger:
```bash
source ~/.config/gc-jenkins.env
JOB_PATH="MyFolder/job/MyJob"

CRUMB=$(curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" \
  "$JENKINS_URL/crumbIssuer/api/json" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['crumbRequestField']+':'+d['crumb'])")

curl -sk -g -X POST -u "$JENKINS_USER:$JENKINS_TOKEN" \
  -H "$CRUMB" \
  "$JENKINS_URL/job/$JOB_PATH/build"
echo "Build triggered."
```

---

## Trigger a build with parameters

```bash
source ~/.config/gc-jenkins.env
JOB_PATH="MyFolder/job/MyJob"

CRUMB=$(curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" \
  "$JENKINS_URL/crumbIssuer/api/json" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['crumbRequestField']+':'+d['crumb'])")

curl -sk -g -X POST -u "$JENKINS_USER:$JENKINS_TOKEN" \
  -H "$CRUMB" \
  "$JENKINS_URL/job/$JOB_PATH/buildWithParameters" \
  --data-urlencode "BRANCH=main" \
  --data-urlencode "ENV=staging" \
  --data-urlencode "DEPLOY=true"
echo "Parameterized build triggered."
```

---

## List parameters for a job

```bash
source ~/.config/gc-jenkins.env
JK() { curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" "$@"; }
JOB_PATH="MyFolder/job/MyJob"

JK "$JENKINS_URL/job/$JOB_PATH/api/json?tree=property[parameterDefinitions[name,type,defaultParameterValue[value],description]]" \
  | python3 -c "
import json, sys
data = json.load(sys.stdin)
for prop in data.get('property', []):
    for p in prop.get('parameterDefinitions', []):
        default = p.get('defaultParameterValue', {}).get('value', '')
        print(f\"  {p['name']:30} [{p['type']:20}]  default={default}\")
        if p.get('description'):
            print(f\"    {p['description']}\")
"
```

---

## Wait for a build to finish and report result

```bash
source ~/.config/gc-jenkins.env
JK() { curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" "$@"; }
JOB_PATH="MyFolder/job/MyJob"
BUILD_NUMBER=lastBuild

echo "Waiting for build to complete..."
while true; do
  RESULT=$(JK "$JENKINS_URL/job/$JOB_PATH/$BUILD_NUMBER/api/json?tree=building,result,number" \
    | python3 -c "import json,sys; d=json.load(sys.stdin); print('RUNNING' if d['building'] else d.get('result','?'))")
  echo "  Status: $RESULT"
  if [ "$RESULT" != "RUNNING" ]; then
    echo "Build finished: $RESULT"
    break
  fi
  sleep 15
done
```

---

## Full deployment workflow: trigger → wait → logs on failure

```bash
source ~/.config/gc-jenkins.env
JOB_PATH="MyFolder/job/Deploy"

# 1. Get CSRF crumb
CRUMB=$(curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" \
  "$JENKINS_URL/crumbIssuer/api/json" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['crumbRequestField']+':'+d['crumb'])")

# 2. Trigger build
curl -sk -g -X POST -u "$JENKINS_USER:$JENKINS_TOKEN" \
  -H "$CRUMB" \
  "$JENKINS_URL/job/$JOB_PATH/buildWithParameters" \
  --data-urlencode "ENV=staging"
echo "Triggered. Waiting..."
sleep 5

# 3. Poll until done
while true; do
  BUILDING=$(curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" \
    "$JENKINS_URL/job/$JOB_PATH/lastBuild/api/json?tree=building,result,number" \
    | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['building'])")
  [ "$BUILDING" = "False" ] && break
  echo "  Still running..."
  sleep 20
done

# 4. Get result
curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" \
  "$JENKINS_URL/job/$JOB_PATH/lastBuild/api/json?tree=number,result,url" \
  | python3 -c "
import json, sys
d = json.load(sys.stdin)
print(f\"Build #{d['number']}: {d['result']}\")
print(f\"URL: {d['url']}\")
if d['result'] != 'SUCCESS':
    print('--- Last 80 lines of console ---')
" 

# 5. On failure, print logs
RESULT=$(curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" \
  "$JENKINS_URL/job/$JOB_PATH/lastBuild/api/json?tree=result" \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['result'])")
if [ "$RESULT" != "SUCCESS" ]; then
  curl -sk -g -u "$JENKINS_USER:$JENKINS_TOKEN" \
    "$JENKINS_URL/job/$JOB_PATH/lastBuild/consoleText" | tail -80
fi
```

---

## Jenkins web UI links

```
# Job page
https://jenkins.guardi/job/<folder>/job/<jobname>/

# Specific build
https://jenkins.guardi/job/<folder>/job/<jobname>/<build_number>/

# Console output
https://jenkins.guardi/job/<folder>/job/<jobname>/<build_number>/console
```

---

## Common path encoding notes

- Nested jobs (folders): replace each `/` separator with `/job/` — e.g. `Folder/SubFolder/Job` → `job/Folder/job/SubFolder/job/Job`
- Spaces in job names: URL-encode as `%20`
- The `lastBuild`, `lastSuccessfulBuild`, `lastFailedBuild` aliases work everywhere a build number is expected
