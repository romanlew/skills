#!/usr/bin/env bash
# Install the whole stack: curl -fsSL https://raw.githubusercontent.com/romanlew/skills/main/install.sh | bash
# From a checkout, bash install.sh lets you choose the agent, the scope and the parts.
{ # Bash reads to the closing brace before it runs anything, so a download that breaks off does nothing.
set -euo pipefail

fail() { printf '%s\n' "$*" >&2; exit 1; }
repo=https://github.com/romanlew/skills
cli="$HOME/.local/bin/agentic"
# With curl | bash, stdin contains the script. Read answers from the terminal.
script_dir=
if [[ -n ${BASH_SOURCE[0]:-} ]]; then
  script_dir=$(cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
  exec 3<&0
else
  { exec 3</dev/tty; } 2>/dev/null || fail "Run this installer from an interactive terminal."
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

python_ok() { python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; }

choose_agents() {
  printf '1) Codex\n2) Claude Code\n3) Both\n'
  read -r -u 3 -p 'Choose an agent [1-3]: ' choice
  case "$choice" in
    1) agents=(codex) ;;
    2) agents=(claude-code) ;;
    3) agents=(codex claude-code) ;;
    *) fail "Choose 1, 2 or 3. Nothing installed." ;;
  esac
}

# The global instruction file of each chosen agent.
find_instructions() {
  files=()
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
    files+=("$file")
  done
}

verify_copies() {
  for dir in "${dirs[@]}"; do
    for source in "$root"/skills/*; do
      [[ -f "$source/SKILL.md" ]] || continue
      diff -qr "$source" "$dir/${source##*/}" || fail "Check the installation in $dir."
    done
  done
}

# Without a checkout beside the script: download the shared files and set up everything for this user.
install_download() {
  command -v curl >/dev/null && command -v tar >/dev/null || fail "Install curl and tar, then retry."
  python_ok || fail "Install Python 3.10 or newer, then retry."
  root=${AGENTIC_DEV_DIR:-"${XDG_DATA_HOME:-"$HOME/.local/share"}/agentic-dev"}
  mark=.agentic-dev-download
  [[ "$root" == /* ]] || fail "Set AGENTIC_DEV_DIR to an absolute path."
  if [[ -L "$cli" || -e "$cli" ]]; then
    target=$(readlink "$cli" || true)
    other=${target%/scripts/agentic}
    if [[ "$target" != "$root/scripts/agentic" ]]; then
      [[ "$target" != "$other" && ( -f "$other/RULES.md" || -f "$other/BOOTSTRAP.md" ) ]] || fail "$cli belongs to another program. Move it away, then retry. Nothing installed."
      fail "Agentic Dev is already installed from $other.
To update it, pull the changes there and run: agentic sync
To switch to this installer, run: agentic uninstall --apply
Nothing changed."
    fi
  fi
  for folder in "$root" "$root.previous"; do
    [[ ! -e "$folder" && ! -L "$folder" ]] || [[ -f "$folder/$mark" ]] || fail "$folder exists and was not created by this installer. Move it away or set AGENTIC_DEV_DIR to an unused path. Nothing installed."
  done

  agents=()
  if command -v codex >/dev/null || [[ -d ${CODEX_HOME:-"$HOME/.codex"} ]]; then agents+=(codex); fi
  claude_dir=${CLAUDE_CONFIG_DIR:-"$HOME/.claude"}
  if command -v claude >/dev/null || [[ -d "$claude_dir" ]]; then agents+=(claude-code); fi
  if [[ ${#agents[@]} == 0 ]]; then
    printf 'Found neither Codex nor Claude Code.\n'
    choose_agents
  fi
  find_instructions

  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  printf 'Downloading Agentic Dev...\n'
  curl -fsSL "$repo/archive/refs/heads/main.tar.gz" -o "$work/stack.tar.gz" || fail "Download failed. Check your connection, then retry. Nothing installed."
  mkdir "$work/all" "$work/keep"
  tar -xzf "$work/stack.tar.gz" -C "$work/all" || fail "The download is damaged. Retry. Nothing installed."
  # Only what an agent reads or runs. Tests and project files stay out.
  for item in RULES.md DELEGATION.md WRITING.md GLOSSARY.md LICENSE skills.txt retired.txt install.sh skills agents adapters config scripts; do
    cp -R "$work"/all/*/"$item" "$work/keep/" || fail "The download lacks $item. Nothing installed."
  done
  printf '%s\n' "$repo" > "$work/keep/$mark"
  # Find instruction files that cannot be edited before anything changes.
  python3 -B -c '
import pathlib, sys
sys.path.insert(0, sys.argv[1])
import install_tools
try:
    for page in sys.argv[2:]:
        install_tools.updated(pathlib.Path(page))
except (OSError, ValueError) as error:
    sys.exit(f"{error}. Nothing installed.")
' "$work/keep/scripts" "${files[@]}"

  dirs=()
  for agent in "${agents[@]}"; do
    case "$agent" in
      codex) dirs+=("$HOME/.agents/skills") ;;
      claude-code) dirs+=("$claude_dir/skills") ;;
    esac
  done
  printf '\nThis sets up Agentic Dev for all your projects:\n'
  printf '  Shared rules   %s\n' "$root"
  printf '  Skills         %s\n' "${dirs[@]}"
  printf '  Command        %s\n' "$cli"
  printf '  Instructions   %s\n' "${files[@]}"
  printf 'Your own text in the instruction files stays. One marked block is added or updated.\n'
  stamp=$(date +%Y%m%d-%H%M%S)
  for dir in "${dirs[@]}"; do
    for source in "$work"/keep/skills/*; do
      dest="$dir/${source##*/}"
      if [[ -e "$dest" ]] && ! diff -qr "$source" "$dest" >/dev/null; then
        printf '  Replaces %s\n' "$dest"
      fi
    done
  done
  python3 "$work/keep/scripts/install_tools.py" --retired "${dirs[@]}" | while IFS= read -r dest; do
    printf '  Removes  %s\n' "$dest"
  done
  printf 'Replaced and removed skills are kept in agentic-dev-backup beside the skills folder.\n\n'
  read -r -u 3 -p 'Install? [y/N] ' answer
  case "$answer" in
    y|Y|yes|YES) ;;
    *) printf 'Nothing installed.\n'; return ;;
  esac

  mkdir -p "$(dirname -- "$root")"
  fresh=$(mktemp -d "$root.XXXXXX")
  chmod 755 "$fresh"
  cp -R "$work/keep/." "$fresh/"
  if [[ -d "$root" ]]; then
    rm -rf "$root.previous"
    mv "$root" "$root.previous"
  fi
  mv "$fresh" "$root"
  for dir in "${dirs[@]}"; do
    for source in "$root"/skills/*; do
      dest="$dir/${source##*/}"
      if [[ -e "$dest" ]] && ! diff -qr "$source" "$dest" >/dev/null; then
        mkdir -p "${dir%/skills}/agentic-dev-backup/$stamp"
        cp -RL "$dest" "${dir%/skills}/agentic-dev-backup/$stamp/"
      fi
    done
  done
  printf 'Installing the skills...\n'
  npx -y skills@1.11.0 add "$root" -a "${agents[@]}" --skill '*' --copy -y -g </dev/null >"$work/log" 2>&1 || { cat "$work/log" >&2; fail "The skills were not installed. Run the same command again."; }
  verify_copies
  python3 "$root/scripts/install_tools.py" --apply "${files[@]}"
  # Moves skills away that this version no longer has.
  { "$cli" sync && "$cli" doctor; } >"$work/log" 2>&1 || { cat "$work/log" >&2; fail "Installed, but the check above found a problem."; }
  printf '\nInstalled. Start a fresh session in your project and describe your task.\n'
  printf 'Update: run the same command again. Remove: %s uninstall\n' "$cli"
}

if [[ -z "$script_dir" || ! -f "$script_dir/RULES.md" || ! -d "$script_dir/skills" ]]; then
  install_download
  exit 0
fi

root=$script_dir
printf 'Source: %s\n' "$root"
[[ -s "$root/RULES.md" ]] || fail "Missing RULES.md. Update the checkout at $root before installing."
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

choose_agents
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
    python_ok || fail "Install Python 3.10+ or choose skills only."
    printf 'User CLI: %s -> %s/scripts/agentic\n' "$cli" "$root"
    if [[ "$setup" == 2 ]]; then
      printf 'Add or update the Agentic Dev block for ALL projects in:\n'
      find_instructions
      printf '  %s\n' "${files[@]}"
      tools+=("${files[@]}")
    fi
    "${tools[@]}" ;;
  3) ;;
  *) fail "Choose 1, 2 or 3. Nothing installed." ;;
esac
if python_ok; then
  left=$(python3 "$root/scripts/install_tools.py" --retired "${dirs[@]}")
  if [[ -n "$left" ]]; then
    if [[ "$scope" == 2 && "$setup" != 3 ]]; then
      printf 'Moves to agentic-dev-backup, because the stack no longer has them:\n%s\n' "$left"
    else
      printf 'The stack no longer has these skills. They stay until you remove them:\n%s\n' "$left"
    fi
  fi
  if [[ "$setup" != 3 ]]; then
    # An existing installation reads rules from this checkout, so it has to match it.
    stale=$("$root/scripts/agentic" sync --dry-run --max-chars 20000 | grep -o '[^ ]*: would update instruction block' || true)
    if [[ -n "$stale" ]]; then printf 'Also brings existing installations up to date:\n%s\n' "$stale"; fi
  fi
fi
printf 'Matching skills may be replaced. Project installs also update skills-lock.json.\n'
read -r -u 3 -p 'Continue? [y/N] ' answer
case "$answer" in
  y|Y|yes|YES) ;;
  *) printf 'Cancelled.\n'; exit 0 ;;
esac
npx -y skills@1.11.0 "${args[@]}" </dev/null
verify_copies
printf 'Skill files verified.\n'
if [[ "$setup" != 3 ]]; then
  "${tools[@]}" --apply
  "$cli" sync
  "$cli" doctor
  if [[ $(command -v agentic || true) != "$cli" ]]; then
    printf 'Use %s directly or prepend ~/.local/bin to your agent PATH.\n' "$cli"
  fi
fi
printf 'Start a fresh session. Working rules: %s/RULES.md\n' "$root"
exit 0
}
