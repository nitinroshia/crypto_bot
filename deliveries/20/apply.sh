#!/bin/bash
# deliveries/20/apply.sh -- D2, Work Order 1.8: the Upstox client fix (descriptive User-Agent, redacted error body), resume of the open pull, and the FIRST LIVE CALL on ONE symbol (flag).
#
# Put apply.sh, nse_upstox.py, nse_db.py, nse_pull.py, nse_common.py, STATUS.md, NOTES.md and message-30.md in ~/apps/crypto_bot/deliveries/20/ and run ONE of:
#     bash ~/apps/crypto_bot/deliveries/20/apply.sh                 checks, 50 self-tests, two database self-tests; then everything is put back (commits nothing, no Upstox request)
#     bash ~/apps/crypto_bot/deliveries/20/apply.sh --first-call    ALSO the first live call: the first name of the draw (EXIDEIND), three requests 2 s apart, stored in schema nse
#                                                                   (resuming the empty pull 1 of the failed attempt), format facts only (no price statistic); commits the manifest and a report
# Credentials are never read by this script's shell code, never printed, never committed. A stored pull cannot be rolled back (pulls are immutable by design); data files under data/nse/1d/ are git-ignored.
set -e

FIRST=0; REPO_ARG=""
for a in "$@"; do
  case "$a" in
    --first-call) FIRST=1 ;;
    *) REPO_ARG="$a" ;;
  esac
done
REPO="${REPO_ARG:-$HOME/apps/crypto_bot}"
EXP_NSE_UPSTOX="c8326434ec7fc99e2e0dd605e508309c46271bec83e9913622d8e5a12f5bd2f6"
EXP_NSE_DB="cf8adcf2462d835b3cf52a28eb346c7cb65022ce886bcbafe02ff4eed9be8db4"
EXP_NSE_PULL="a94eff0a8f41463523a0853e301df5030f8dbdd547c7dafaeefc25b3034711b2"
EXP_NSE_COMMON="bb397d4527e7cc9b8df5a8c9687b0ad609f3dce8376d5f958feb11955c608f1f"
EXP_STATUS="d85a7eebba15219954de741ee0395dfc0a972ec2f3156295bf8ed5dae410053e"
EXP_NOTES="56e48789f177150ab6f1e13a983ab50205c9b84543559c09fd90d54d88642256"
EXP_MSG30="178516d74d02647dc62a796628d457a82922df5bd95cf465cf60058e0b31139a"
OLD_NSE_UPSTOX="266702127af79c7482d9ff64ef65a198d78ab872b29de4d3301e2e54ff75db4e"
OLD_NSE_DB="6e5af9b9b044cd83fd824d315b66538287530f38665d1379fa2e50207f403454"
OLD_NSE_PULL="c818c01b1074fd261fcc6d9527eb08ade887485960f9ed722f82a718328a947b"
OLD_NSE_COMMON="8f1e82483de9a34d813efa19f1609c66390d9d8d7b7d57b5780bb741e3d61b37"
OLD_STATUS="1ba81ef15fd8de79c77f0c4ac63d355617fc2089bfc62df4090c7959e76c7c50"
OLD_NOTES="811dd16b0203ccfc2435c5695368fcfc417a6a0feabaafc1353af5ef00d0ec36"
LIVE_REG_SHA="ffd462e08c181f446aeb2de72964fef972e23719fa367ff6c3cd1e55aa402755"
BASE_COMMIT="a362c64"
REG="user_data/analysis/results/registry.jsonl"
REPORT="docs/reports/nse-first-call-step2.txt"

FINISHED=0; APPLIED=0; COMMITTED=0
rollback() {
  set +e
  git reset -q 2>/dev/null
  git checkout -- user_data/analysis/nse_upstox.py user_data/analysis/nse_db.py user_data/analysis/nse_pull.py user_data/analysis/nse_common.py context/STATUS.md context/developer/NOTES.md 2>/dev/null
  rm -f docs/correspondence/message-30.md "$REPORT" data/nse/manifests/pull-*.json
  rmdir data/nse/manifests data/nse 2>/dev/null
  echo "Rolled back: every tracked file this script touched is as before it ran (a stored pull stays in the database; data files under data/nse/1d are git-ignored)."
}
on_exit() {
  rc=$?
  if [ "$FINISHED" != "1" ]; then
    echo
    if [ "$COMMITTED" = "1" ]; then
      echo "FAIL (exit $rc): the commit exists locally but was NOT pushed. Run:  git -C $REPO push origin main  and paste its output."
    else
      if [ "$APPLIED" = "1" ]; then cd "$REPO" && rollback; fi
      echo "FAIL (exit $rc). Nothing was committed or pushed."
      echo "Paste this whole output into the chat (it contains no credentials)."
    fi
  fi
}
trap on_exit EXIT

die() { echo "STOP: $1"; exit 1; }
sha() { shasum -a 256 "$1" | awk '{print $1}'; }
secret_guard() {  # never opens either file
  for f in temp/secret_keys.txt .env; do
    if git ls-files --error-unmatch "$f" >/dev/null 2>&1; then die "$f is TRACKED by git; refusing to push. Tell the owner (do not paste the file)."; fi
    if [ -n "$(git log --all --oneline -- "$f" 2>/dev/null)" ]; then die "$f appears in a commit; refusing to push. Tell the owner (do not paste the file)."; fi
    if ! git check-ignore -q "$f" 2>/dev/null; then echo "WARNING: $f is not git-ignored; D2 will add it to .gitignore in the next delivery (this script adds nothing but its own exact paths)."; fi
  done
}

echo "== delivery 20 (D2, WO 1.8: the User-Agent fix$( [ "$FIRST" = "1" ] && echo ' and the FIRST LIVE CALL (one symbol)' )) =="
HERE="$(cd "$(dirname "$0")" && pwd -P)"
[ -d "$REPO/.git" ] || die "$REPO is not a git repository"
REPO="$(cd "$REPO" && pwd -P)"
[ "$HERE" = "$REPO/deliveries/20" ] || die "apply.sh must sit in $REPO/deliveries/20/ (it is in $HERE)"

echo "-- 1. checks"
BAD=0
for pair in "nse_upstox.py:$EXP_NSE_UPSTOX" "nse_db.py:$EXP_NSE_DB" "nse_pull.py:$EXP_NSE_PULL" "nse_common.py:$EXP_NSE_COMMON" "STATUS.md:$EXP_STATUS" "NOTES.md:$EXP_NOTES" "message-30.md:$EXP_MSG30"; do
  f="${pair%%:*}"; want="${pair##*:}"
  [ -f "$HERE/$f" ] || die "missing file $HERE/$f"
  got="$(sha "$HERE/$f")"
  echo "$f  $got"
  [ "$got" = "$want" ] || BAD=1
done
[ "$BAD" = "0" ] || die "HASH MISMATCH - nothing was applied. Download the files again into $HERE"
echo "hashes match"
cd "$REPO"
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || die "not on branch main"
DIRTY="$(git status --porcelain --untracked-files=all | grep -v '^?? deliveries/' || true)"
if [ -n "$DIRTY" ]; then echo "$DIRTY"; die "the folder has modified or untracked files (listed above). Nothing touched."; fi
[ -n "$(git config user.email)" ] && [ -n "$(git config user.name)" ] || die "git has no user.name / user.email configured"
secret_guard
git fetch origin
LOCAL="$(git rev-parse HEAD)"; REMOTE="$(git rev-parse origin/main)"
git merge-base --is-ancestor "$LOCAL" "$REMOTE" || die "your HEAD is not an ancestor of origin/main: your folder has commits GitHub lacks. Nothing touched."
if [ "$LOCAL" != "$REMOTE" ]; then git merge --ff-only origin/main; echo "fast-forwarded to $(git rev-parse --short HEAD)"; secret_guard; fi
git merge-base --is-ancestor "$BASE_COMMIT" HEAD || die "commit $BASE_COMMIT (delivery 19) is not in your history; run delivery 19 first"
git diff --quiet "$BASE_COMMIT" -- user_data/analysis || die "user_data/analysis differs from commit $BASE_COMMIT (the verified code); refusing to continue"
CODE_COMMIT="$(git rev-parse --short HEAD)"
echo "folder clean, on main, HEAD $CODE_COMMIT; user_data/analysis is byte-identical to $BASE_COMMIT"
[ "$(sha user_data/analysis/nse_upstox.py)" = "$OLD_NSE_UPSTOX" ] || die "nse_upstox.py is not the version this delivery replaces"
[ "$(sha user_data/analysis/nse_db.py)" = "$OLD_NSE_DB" ] || die "nse_db.py is not the version this delivery replaces"
[ "$(sha user_data/analysis/nse_pull.py)" = "$OLD_NSE_PULL" ] || die "nse_pull.py is not the version this delivery replaces"
[ "$(sha user_data/analysis/nse_common.py)" = "$OLD_NSE_COMMON" ] || die "nse_common.py is not the version this delivery replaces"
[ "$(sha context/STATUS.md)" = "$OLD_STATUS" ] || die "context/STATUS.md is not the version this delivery replaces"
[ "$(sha context/developer/NOTES.md)" = "$OLD_NOTES" ] || die "context/developer/NOTES.md is not the version this delivery replaces"
for f in docs/correspondence/message-30.md "$REPORT"; do [ ! -e "$f" ] || die "$f already exists"; done
[ "$(sha $REG)" = "$LIVE_REG_SHA" ] && [ "$(wc -l < $REG | tr -d ' ')" = "30" ] || die "the live registry is not the 30-line file; refusing to continue"
echo "live registry: 30 lines, unchanged"
PYBIN="$REPO/.venv/bin/python3"
[ -x "$PYBIN" ] || die "$PYBIN not found"
[ -f .env ] || die "NOTE FOR THE OWNER: there is no .env in $REPO. Nothing was applied."
ENVCHK="$( cd user_data/analysis && "$PYBIN" - <<'PYEOF'
from nse_common import read_env
e = read_env()
db = bool(e.get("DATABASE_URL") or all(e.get(k) for k in ("PGHOST", "PGDATABASE", "PGUSER")))
tok = bool(e.get("UPSTOX_ANALYTICS_TOKEN") or e.get("UPSTOX_ACCESS_TOKEN"))
print(("db_yes" if db else "db_no") + " " + ("token_yes" if tok else "token_no"))
PYEOF
)"
case "$ENVCHK" in db_yes*) ;; *) die "NOTE FOR THE OWNER: .env has no database settings. Nothing was applied." ;; esac
if [ "$FIRST" = "1" ]; then
  case "$ENVCHK" in *token_yes) echo ".env has an Upstox token (value never read here)" ;; *) die "NOTE FOR THE OWNER: --first-call needs UPSTOX_ANALYTICS_TOKEN in .env. Nothing was applied." ;; esac
fi

echo "-- 2. backup, code in place, then ALL self-tests and the database self-tests"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
BK="$REPO/temp/backup-$STAMP"
mkdir -p "$BK"
cp $REG "$BK/registry.jsonl"
cp user_data/analysis/nse_upstox.py user_data/analysis/nse_db.py user_data/analysis/nse_pull.py user_data/analysis/nse_common.py "$BK/"
cp context/STATUS.md "$BK/STATUS.md"
cp context/developer/NOTES.md "$BK/developer-NOTES.md"
git rev-parse HEAD > "$BK/HEAD.txt"
if find "$BK" -name '*secret*' -o -name '.env*' | grep -q .; then die "a secrets file ended up in the backup; aborting"; fi
echo "backup written: $BK"
APPLIED=1
cp "$HERE/nse_upstox.py" user_data/analysis/nse_upstox.py
cp "$HERE/nse_db.py" user_data/analysis/nse_db.py
cp "$HERE/nse_pull.py" user_data/analysis/nse_pull.py
cp "$HERE/nse_common.py" user_data/analysis/nse_common.py
[ "$(sha user_data/analysis/nse_upstox.py)" = "$EXP_NSE_UPSTOX" ] && [ "$(sha user_data/analysis/nse_db.py)" = "$EXP_NSE_DB" ] && [ "$(sha user_data/analysis/nse_pull.py)" = "$EXP_NSE_PULL" ] && [ "$(sha user_data/analysis/nse_common.py)" = "$EXP_NSE_COMMON" ] || die "a copy failed verification"
LOG="$REPO/temp/selftest-step20-$STAMP.log"
set +e
PYTHON="$PYBIN" bash user_data/analysis/selftest_all.sh > "$LOG" 2>&1
ST_CODE=$?
set -e
echo "tests started: $(grep -c '^=================== ' "$LOG")"
grep -E '^\*\*\* FAILED|^ALL SELF-TESTS|^SOME SELF-TESTS' "$LOG" || true
[ "$ST_CODE" -eq 0 ] || { echo "last 30 lines of the log:"; tail -30 "$LOG"; die "self-tests failed (exit $ST_CODE)"; }
grep -q '^ALL SELF-TESTS PASSED' "$LOG" || die "self-test output lacks 'ALL SELF-TESTS PASSED'"
for k in "Self-test passed: nse_upstox" "Self-test passed: nse_db" "Self-test passed: nse_pull"; do grep -q "$k" "$LOG" || die "missing: $k"; done
[ "$(sha $REG)" = "$LIVE_REG_SHA" ] || die "the LIVE registry changed during the self-tests"
for t in "nse_db.py --self-test-db" "nse_pull.py --self-test-db"; do
  OUT="$REPO/temp/nse-dbtest-$STAMP.txt"
  set +e; ( cd user_data/analysis && "$PYBIN" $t ) > "$OUT" 2>&1; RC=$?; set -e
  grep -E "^database:|^Database self-test|NOTE FOR THE OWNER" "$OUT" | cut -c1-240
  [ "$RC" -eq 0 ] || die "$t did not pass (exit $RC). Nothing was committed."
  grep -q "^Database self-test passed" "$OUT" || die "$t lacks its PASS line"
done
echo "live registry byte-identical after the tests"

if [ "$FIRST" != "1" ]; then
  echo
  echo "STOP (by design): started without --first-call: checks, 50 self-tests and both database self-tests passed. Everything is put back, nothing is committed, no Upstox request was made."
  echo "The first live call:  bash $HERE/apply.sh --first-call"
  rollback
  FINISHED=1
  echo "OK (dry steps only)"
  exit 0
fi

echo "-- 3. FIRST LIVE CALL: ONE symbol (the first of the draw), format facts only"
HAVE="$( cd user_data/analysis && "$PYBIN" - <<'PYEOF'
import nse_db
c = nse_db.connect()
cur = c.cursor()
cur.execute("SELECT count(*) FROM information_schema.tables WHERE table_schema = 'nse'")
print(cur.fetchone()[0])
PYEOF
)"
[ "${HAVE:-0}" -ge 8 ] || die "the schema nse does not exist (run delivery 19 or 18 with --create-schema-nse first). Nothing was committed."
CALL="$REPO/temp/nse-first-call-$STAMP.txt"
set +e; ( cd user_data/analysis && "$PYBIN" nse_pull.py --pull --symbols 1 --resume-open ) > "$CALL" 2>&1; RC=$?; set -e
cat "$CALL"
[ "$RC" -eq 0 ] || die "the first live call did not complete (exit $RC; see the note above, the output contains no credentials). Nothing was committed."
PULLID="$(grep -o '^pull [0-9]* done' "$CALL" | head -1 | awk '{print $2}')"
[ -n "$PULLID" ] && [ -f "data/nse/manifests/pull-$PULLID.json" ] || die "the pull manifest was not written"
grep -q '"export_sha256"' "data/nse/manifests/pull-$PULLID.json" || die "the manifest lacks the export hash"
mkdir -p docs/reports
{ echo "First live call (Work Order 1.8): ONE symbol, format facts only (no price statistic), produced by deliveries/20/apply.sh on $(date -u +%Y-%m-%dT%H:%M:%SZ) (repo HEAD before this commit: $CODE_COMMIT)"; echo "command: python3 nse_pull.py --pull --symbols 1 --resume-open   (no credentials in this file)"; echo; cat "$CALL"; } > "$REPORT"

echo "-- 4. place documents, commit, push"
cp "$HERE/NOTES.md" context/developer/NOTES.md
cp "$HERE/STATUS.md" context/STATUS.md
cp "$HERE/message-30.md" docs/correspondence/message-30.md
[ "$(sha context/developer/NOTES.md)" = "$EXP_NOTES" ] && [ "$(sha context/STATUS.md)" = "$EXP_STATUS" ] && [ "$(sha docs/correspondence/message-30.md)" = "$EXP_MSG30" ] || die "a document copy failed verification"
[ "$(sha $REG)" = "$LIVE_REG_SHA" ] || die "the LIVE registry changed"
secret_guard
git push --dry-run origin main >/dev/null 2>&1 || die "cannot reach GitHub for a push (checked before committing)"
DELIV="deliveries/20/apply.sh deliveries/20/nse_upstox.py deliveries/20/nse_db.py deliveries/20/nse_pull.py deliveries/20/nse_common.py deliveries/20/STATUS.md deliveries/20/NOTES.md deliveries/20/message-30.md"
PATHS="user_data/analysis/nse_upstox.py user_data/analysis/nse_db.py user_data/analysis/nse_pull.py user_data/analysis/nse_common.py context/developer/NOTES.md context/STATUS.md docs/correspondence/message-30.md $DELIV data/nse/manifests/pull-$PULLID.json $REPORT"
git add $PATHS
STAGED="$(git diff --cached --name-only | LC_ALL=C sort | tr '\n' ' ')"
WANT="$(printf '%s\n' $PATHS | LC_ALL=C sort | tr '\n' ' ')"
[ "$STAGED" = "$WANT" ] || die "staged paths differ from the expected set: $STAGED"
if git diff --cached --name-only | grep -q -E '(^|/)\.env$|\.csv$'; then die ".env or a data file is staged; refusing"; fi
git commit -q -m "[D2] WO 1.8: Upstox client sends an honest descriptive User-Agent (Cloudflare error 1010 fix) and shows a redacted error body, find_open_pull and --resume-open, FIRST LIVE CALL on ONE symbol (pull $PULLID, format facts only), STATUS/NOTES, message-30; no registry write"
COMMITTED=1
HASH="$(git rev-parse --short HEAD)"
secret_guard
git push origin main
FINISHED=1
echo
echo "PASS  commit $HASH"
