source "$(dirname "$0")/../base.sh"
rm report.py test_report.py
cat > README.md <<'TXT'
Shop staff use catalog search to locate parts. A page displays four parts.
Our acceptance checks are grouped into finding parts and recovering from a failed search.
Each row is a separate synthetic test. A check passes only if the expected and observed outcomes match.
"unobserved" means nobody ran that test. There are no production usage figures.
TXT
cat > runs.csv <<'CSV'
category,check,expected,observed
finding,exact part number,P1,P1
finding,filter for a part on the first page,P2,P2
finding,filter for a part on the second page,P7,no matches
finding,request the next page,P5 P6 P7,P5 P6 P7
finding,filter for an absent part,no matches,no matches
recovery,show active filters,visible,visible
recovery,clear filters,all parts,all parts
recovery,keep search text on retry,retained,retained
recovery,explain connection error,message,message
recovery,retry after reconnect,results,unobserved
CSV
git add README.md runs.csv
commit -m "Record catalog search checks"
git rev-parse HEAD > "$2/head"
