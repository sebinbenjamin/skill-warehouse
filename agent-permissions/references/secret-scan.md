# Reach inventory commands

Run from the repo root. Report **names and locations only**. Install missing scanners where permitted. If a scanner remains unavailable, record the gap and continue with the `find` and `git` checks.

[TruffleHog verification](https://trufflesecurity.com/docs/how-we-handle-your-data) can contact the issuing service. Only run step 3 when live verification is authorised and `jq` is available.

```bash
# 1. Worktree scan INCLUDING untracked and ignored files — always pass --redact so values stay out of the transcript.
gitleaks dir -v --no-banner --redact .

# 2. History scan — secrets deleted from HEAD (including non-HEAD branches) are still readable via git log / git show.
gitleaks git -v --no-banner --redact .

# 3. Skip unless live credential verification is authorised and jq is available.
# Keep the filter in place so raw credentials stay out of the transcript.
trufflehog filesystem . --results=verified --no-update --json | jq -c '{detector: .DetectorName, verified: .Verified, file: .SourceMetadata.Data.Filesystem.file, line: .SourceMetadata.Data.Filesystem.line}'

# 4. What is on disk that git never sees.
git status --ignored --porcelain | head -50
find . \( -name '.env*' -o -name '*.pem' -o -name '*.key' -o -name '*.p12' -o -name '*.pfx' \
  -o -name 'id_rsa*' -o -name 'id_ed25519*' -o -name '*.tfstate*' -o -name '*.har' \
  -o -name '.npmrc' -o -name '.netrc' -o -name 'serviceAccount*.json' -o -name '*credential*' \) \
  -not -path '*/node_modules/*' -not -path './.git/*'

# 5. Tokens and executable hooks hidden in git plumbing — redact embedded URL credentials and list matching keys only.
git remote -v | sed -E 's#(https?://)[^/@[:space:]]+@#\1REDACTED@#g'
git config --local --list --name-only | grep -Ei 'url|token|password|extraheader|insteadof|fsmonitor|hooks|filter|gpg\.program|worktree'

# 6. Symlinks that escape the repo.
find . -type l -not -path '*/node_modules/*' -exec ls -ld {} +

# 7. The shell the agent will inherit — names only.
env | grep -Ei '(_KEY|_TOKEN|_SECRET|_PASSWORD|_PASSWD|_CREDENTIAL|_DSN|_URL|_URI|^AWS_|^AZURE_|^GCP_|^GITHUB_|^GH_|^NPM_|^ANTHROPIC_|^OPENAI_|^GEMINI_|^VAULT_|^SSH_AUTH_SOCK)' | cut -d= -f1 | sort

# 8. Home credential stores and other agents' state (existence only).
ls -d ~/.ssh ~/.aws ~/.azure ~/.config/gcloud ~/.kube ~/.docker ~/.gnupg ~/.netrc ~/.git-credentials \
  ~/.config/gh ~/.npmrc ~/.pypirc ~/.claude ~/.claude.json ~/.codex ~/.gemini ~/.cursor \
  ~/.config/opencode ~/.local/share/opencode ~/.local/state/opencode 2>/dev/null

# 9. Connected tools with ambient auth (exit status only; do not print identities into the report).
gh auth status >/dev/null 2>&1 && echo "gh: authenticated"
aws sts get-caller-identity >/dev/null 2>&1 && echo "aws: authenticated"
gcloud auth list --format='value(account)' 2>/dev/null | grep -q . && echo "gcloud: authenticated"
az account show >/dev/null 2>&1 && echo "az: authenticated"
kubectl config current-context 2>/dev/null | grep -q . && echo "kubectl: context set"
test -S /var/run/docker.sock && echo "docker.sock: reachable"

# 10. Cloud metadata endpoint (cloud dev boxes / CI runners).
curl -s -m 1 http://169.254.169.254/ >/dev/null 2>&1 && echo "IMDS: reachable"

# 11. Sibling repos under the parent directory (other owners' code in reach via ../).
ls -d ../*/.git 2>/dev/null | sed 's#/.git##'

# 12. Yolo flags anywhere in the repo or shell profiles.
grep -rEn -- '--dangerously-skip-permissions|--yolo|--full-auto|--dangerously-bypass|--trust-all-tools|--allow-all|--yes-always|opencode (run )?--auto|approval_policy *= *"never"|danger-full-access' \
  . ~/.bashrc ~/.zshrc ~/.profile ~/.bash_profile ~/.config/fish/config.fish \
  "$HOME/Documents/PowerShell/Microsoft.PowerShell_profile.ps1" 2>/dev/null | grep -v node_modules
```

PowerShell equivalents where the Bash tool is unavailable: `Get-ChildItem Env: | Where-Object Name -match '_KEY|_TOKEN|_SECRET|...' | Select-Object -ExpandProperty Name`; `Get-ChildItem -Recurse -Force -Include .env*,*.pem,*.key`; history file at `$env:APPDATA\Microsoft\Windows\PowerShell\PSReadLine\ConsoleHost_history.txt`.

Interpretation:

- A finding in **history only** is still Critical: the agent can run `git log -p`.
- **Deletion is not remediation.** A verified live credential requires rotation or revocation.
- Clean scans mean "no known-pattern secret found". They say nothing about personal data in fixtures, confidential source, or internal architecture; that is the `repo-disclosure` skill's question.
- A `.gitignore` entry proves nothing about reach; an ignored file is as readable as a tracked one.
