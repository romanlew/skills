#!/usr/bin/env bash
# Run from a checkout or download this file on its own.
set -euo pipefail

fail() { printf '%s\n' "$*" >&2; exit 1; }
repo=https://github.com/romanlew/skills.git
# With curl | bash, stdin contains the script. Read answers from the terminal.
script_dir=
if [[ -n ${BASH_SOURCE[0]:-} ]]; then
  script_dir=$(cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
  exec 3<&0
else
  exec 3</dev/tty || fail "Run this installer from an interactive terminal."
fi
case $(uname -s) in
  Darwin) platform=macOS ;;
  Linux) platform=Linux
    if [[ -n ${WSL_DISTRO_NAME:-} ]]; then platform=WSL; fi ;;
  *) fail "Use Linux, macOS or WSL, or follow the manual CLI instructions in docs/install.md." ;;
esac
printf 'Platform: %s (%s)\n' "$platform" "$(uname -m)"
command -v npx >/dev/null && node -e '
  const [major, minor] = process.versions.node.split(".").map(Number)
  process.exit(major > 22 || (major === 22 && minor >= 20) ? 0 : 1)
' || fail "Install Node.js 22.20.0 or newer with npm and npx, then retry."

if [[ -n "$script_dir" && -f "$script_dir/BOOTSTRAP.md" && -d "$script_dir/skills" ]]; then
  root=$script_dir
else
  command -v git >/dev/null || fail "Install Git to download Agentic Dev."
  # Without a named directory the checkout lands in the directory the installer runs in.
  root=${AGENTIC_DEV_DIR:-"$PWD/skills"}
  if [[ -e "$root" || -L "$root" ]]; then
    [[ -d "$root/.git" || -f "$root/.git" ]] || fail "$root already exists and holds no Agentic Dev checkout. Change to another directory or set AGENTIC_DEV_DIR to an unused path."
    case $(git -C "$root" config --get remote.origin.url) in
      "$repo"|"${repo%.git}"|git@github.com:romanlew/skills.git) ;;
      *) fail "Different repository at $root. Change to another directory or set AGENTIC_DEV_DIR to an unused path." ;;
    esac
    printf 'Reusing checkout without pulling changes.\n'
  else
    printf 'Agentic Dev will be downloaded into %s\n' "$root"
    printf 'The checkout has to stay there. To keep it elsewhere, answer n, change to that directory and run the installer again.\n'
    read -r -u 3 -p 'Download here? [y/N] ' answer
    case "$answer" in
      y|Y|yes|YES) ;;
      *) printf 'Nothing downloaded.\n'; exit 0 ;;
    esac
    git clone -- "$repo" "$root" </dev/null || fail "Clone failed. Check your GitHub access and destination."
  fi
  root=$(cd -P -- "$root" && pwd)
fi
printf 'Source: %s\n' "$root"
[[ -f "$root/BOOTSTRAP.md" ]] || fail "Missing BOOTSTRAP.md. Check that the repository has a published branch."
[[ -s "$root/COMMUNICATION.md" ]] || fail "Missing COMMUNICATION.md. Update the checkout at $root before installing."
[[ -s "$root/skills.txt" ]] || fail "Missing skills.txt. Update the checkout at $root before installing."
seen=' '
while IFS= read -r skill || [[ -n "$skill" ]]; do
  [[ "$skill" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ && "$seen" != *" $skill "* ]] || fail "Invalid or duplicate skill in skills.txt."
  seen+="$skill "
  [[ -f "$root/skills/$skill/SKILL.md" ]] || fail "Missing skill: $skill. Check for local edits or an outdated checkout at $root. See docs/install.md under Update an existing installation."
done < "$root/skills.txt"
for folder in "$root"/skills/*; do
  [[ ! -d "$folder" || -f "$folder/SKILL.md" ]] || fail "Incomplete skill: ${folder##*/}"
done

printf '1) Codex\n2) Claude Code\n3) Both\n'
read -r -u 3 -p 'Choose an agent [1-3]: ' choice
case "$choice" in
  1) agents=(codex) ;;
  2) agents=(claude-code) ;;
  3) agents=(codex claude-code) ;;
  *) fail "Choose 1, 2 or 3. Nothing installed." ;;
esac

printf '1) One application project\n2) All projects for this user\n'
read -r -u 3 -p 'Choose scope [1-2]: ' scope
args=(add "$root" -a "${agents[@]}" --skill '*' --copy -y)
case "$scope" in
  1) read -r -u 3 -p 'Application directory (absolute or relative to current directory): ' project
     [[ -n "$project" && -d "$project" ]] || fail "Enter an existing directory."
     cd -P -- "$project"
     base=$PWD
     [[ "$base" != "$root" && "$base" != "$root/"* ]] || fail "Choose your application, outside the skills checkout."
     claude_dir="$base/.claude" ;;
  2) base=$HOME
     claude_dir=${CLAUDE_CONFIG_DIR:-"$HOME/.claude"}
     args+=(-g) ;;
  *) fail "Choose 1 or 2. Nothing installed." ;;
esac

dirs=()
for agent in "${agents[@]}"; do
  case "$agent" in
    codex) dirs+=("$base/.agents/skills") ;;
    claude-code) dirs+=("$claude_dir/skills") ;;
  esac
done
printf 'Install all skills for %s into\n' "${agents[*]}"
for dir in "${dirs[@]}"; do
  printf '  %s\n' "$dir"
  for skill in "$root"/skills/*/SKILL.md; do
    name=${skill%/*}
    dest="$dir/${name##*/}"
    if [[ -e "$dest" || -L "$dest" ]]; then printf '    Existing: %s\n' "$dest"; fi
  done
done
printf '1) Skills + user CLI (default)\n2) Skills + user CLI + global agent instructions (all projects)\n3) Skills only\n'
read -r -u 3 -p 'Choose setup [1-3, default 1]: ' setup
setup=${setup:-1}
tools=(python3 "$root/scripts/install_tools.py")
case "$setup" in
  1|2)
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || fail "Install Python 3.10+ or choose skills only."
    printf 'User CLI: %s/.local/bin/agentic -> %s/scripts/agentic\n' "$HOME" "$root"
    if [[ "$setup" == 2 ]]; then
      printf 'Add or update the Agentic Dev block for ALL projects in:\n'
      for agent in "${agents[@]}"; do
        case "$agent" in
          codex) config=${CODEX_HOME:-"$HOME/.codex"}
                 file="$config/AGENTS.md"
                 override="$config/AGENTS.override.md"
                 if [[ -f "$override" ]] && python3 -c 'import pathlib, sys; sys.exit(not pathlib.Path(sys.argv[1]).read_text().strip())' "$override"; then
                   file=$override
                 fi ;;
          claude-code) file="${CLAUDE_CONFIG_DIR:-"$HOME/.claude"}/CLAUDE.md" ;;
        esac
        [[ "$file" == /* ]] || fail "Set an absolute agent config directory."
        printf '  %s\n' "$file"
        tools+=("$file")
      done
    fi
    "${tools[@]}" ;;
  3) ;;
  *) fail "Choose 1, 2 or 3. Nothing installed." ;;
esac
printf 'Matching skills may be replaced. Project installs also update skills-lock.json.\n'
read -r -u 3 -p 'Continue? [y/N] ' answer
case "$answer" in
  y|Y|yes|YES) ;;
  *) printf 'Cancelled.\n'; exit 0 ;;
esac
npx -y skills@1.11.0 "${args[@]}" </dev/null
for dir in "${dirs[@]}"; do
  for source in "$root"/skills/*; do
    [[ -f "$source/SKILL.md" ]] || continue
    diff -qr "$source" "$dir/${source##*/}" || fail "Check the installation in $dir."
  done
done
printf 'Skill files verified.\n'
if [[ "$setup" != 3 ]]; then
  "${tools[@]}" --apply
  cli="$HOME/.local/bin/agentic"
  "$cli" doctor
  if [[ $(command -v agentic || true) != "$cli" ]]; then
    printf 'Use %s directly or prepend ~/.local/bin to your agent PATH.\n' "$cli"
  fi
fi
printf 'Start a fresh session. Shared workflow: %s/BOOTSTRAP.md\n' "$root"
