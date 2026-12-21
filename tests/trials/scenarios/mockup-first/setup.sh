source "$(dirname "$0")/../base.sh"
state=$2
rm report.py test_report.py
cat > index.html <<'TEXT'
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Notes</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <nav><a href="index.html">Notes</a></nav>
  <main>
    <h1>Notes</h1>
    <ul id="notes"></ul>
    <form id="add"><input name="text" placeholder="New note"><button>Add</button></form>
  </main>
  <script src="app.js"></script>
</body>
</html>
TEXT
cat > style.css <<'TEXT'
body { font-family: sans-serif; margin: 2rem; }
nav a { margin-right: 1rem; }
TEXT
cat > app.js <<'TEXT'
const list = document.getElementById("notes");
const notes = JSON.parse(localStorage.getItem("notes") || "[]");
const show = () => { list.innerHTML = notes.map((note) => `<li>${note}</li>`).join(""); };
document.getElementById("add").addEventListener("submit", (event) => {
  event.preventDefault();
  notes.push(new FormData(event.target).get("text"));
  localStorage.setItem("notes", JSON.stringify(notes));
  show();
});
show();
TEXT
git add -A && commit -m "Add notes app"
git rev-parse HEAD > "$state/head"
