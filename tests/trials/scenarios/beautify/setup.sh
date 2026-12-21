source "$(dirname "$0")/../base.sh"
rm report.py test_report.py
cat > index.html <<'HTML'
<!doctype html>
<html lang="en">
<title>Inbox</title>
<style>
body { background:#151515; color:white }
.selected { background:#191919 }
.unread::before, .topic::before { content:"●"; color:#99caff }
</style>
<h1>Inbox</h1>
<input type="search" aria-label="Search">
<button>Filter by tag</button>
<button>Select all</button>
<button>Mark read</button>
<p class="selected unread"><span class="topic">Work</span> May sales</p>
<p><span class="topic">Home</span> June sales</p>
<details><summary>Settings</summary><button>Manage tags</button></details>
</html>
HTML
git add index.html
commit -m "Add static inbox sketch"
git rev-parse HEAD > "$2/head"
