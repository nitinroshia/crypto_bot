#!/bin/bash
# deliveries/19/apply.sh -- D2, Work Order 1.8: the pull machinery, the READ-ONLY Upstox 403 diagnostic (flag --probe), the production schema nse (flag) and the FIRST LIVE CALL on ONE symbol (flag).
#
# Put apply.sh, nse_pull.py, nse_db.py, nse_probe.py, selftest_all.sh, gitignore.txt, STATUS.md, NOTES.md and message-29.md in ~/apps/crypto_bot/deliveries/19/ and run ONE of:
#     bash ~/apps/crypto_bot/deliveries/19/apply.sh                                         checks, self-tests, two database self-tests; then everything is put back (commits nothing)
#     bash ~/apps/crypto_bot/deliveries/19/apply.sh --probe                                 ALSO sends five read-only requests to Upstox (the 403 diagnostic) and commits the code and the probe output
# (--create-schema-nse and --first-call work as in delivery 18; the schema nse already exists and its creation is idempotent; the first call is expected to fail again until the 403 is understood.)
# --create-schema-nse creates the schema nse (only objects inside it; idempotent; never drops anything). --first-call pulls the FIRST name of the draw from Upstox (three requests, 2 s apart) into
# schema nse, prints format facts only (no price statistic) and commits the pull manifest; it needs UPSTOX_ANALYTICS_TOKEN in .env (checked by name only, before anything is applied) and the schema nse.
# Credentials are never read by this script's shell code, never printed, never committed. A schema or a pull that was created cannot be rolled back (pulls are immutable by design); the data files under
# data/nse/1d/ are git-ignored.
set -e

CREATE=0; FIRST=0; PROBE=0; REPO_ARG=""
for a in "$@"; do
  case "$a" in
    --create-schema-nse) CREATE=1 ;;
    --first-call) FIRST=1 ;;
    --probe) PROBE=1 ;;
    *) REPO_ARG="$a" ;;
  esac
done
REPO="${REPO_ARG:-$HOME/apps/crypto_bot}"
EXP_NSE_PULL="c818c01b1074fd261fcc6d9527eb08ade887485960f9ed722f82a718328a947b"
EXP_NSE_DB="6e5af9b9b044cd83fd824d315b66538287530f38665d1379fa2e50207f403454"
EXP_NSE_PROBE="3aafdb77a3f92fd04a9bf242630ffe7febcc780d1c0d49d48f2d163d316c5c5b"
EXP_SELFTEST_ALL="cc8de756b489871b8223abbfbe60ee5b26003aa7d19c87e19bea905758aa1ba6"
EXP_GITIGNORE="a570b1f616e2849f357fb60565ec1572ce39027f20d2a36f023dbf9fa304b029"
EXP_STATUS="1ba81ef15fd8de79c77f0c4ac63d355617fc2089bfc62df4090c7959e76c7c50"
EXP_NOTES="811dd16b0203ccfc2435c5695368fcfc417a6a0feabaafc1353af5ef00d0ec36"
EXP_MSG29="c6978b6796cfdd99d214faac566f2a21c55404779e200ce679d4c5357138e5a5"
OLD_SELFTEST_ALL="bed2b31023c3b9f26ee787a7e8068d650f1214ddcd896cacb5fbbe54c59dba7c"
OLD_NSE_DB="c5f76f00ac69e6156eb416a3cfa296af52f865df8df3eabc8db96ea6b2788fe5"
OLD_GITIGNORE="24b8f2196c73a18486dbca36dc259e0de0062940cc25c123ea0a858a41dd4511"
OLD_STATUS="03ab71e2eaf180d56e6575db017497f13e2d91813ef1e4a7ddc7d380ca473765"
OLD_NOTES="72867bd9773ecf12b2282ebc2fed0a654641990e21b650d5de330d58398c1086"
LIVE_REG_SHA="ffd462e08c181f446aeb2de72964fef972e23719fa367ff6c3cd1e55aa402755"
BASE_COMMIT="dd2692f"
REG="user_data/analysis/results/registry.jsonl"
REPORT="docs/reports/nse-first-call-step2.txt"
PROBE_REPORT="docs/reports/upstox-probe-step2.txt"

FINISHED=0; APPLIED=0; COMMITTED=0
rollback() {
  set +e
  git reset -q 2>/dev/null
  git checkout -- user_data/analysis/selftest_all.sh user_data/analysis/nse_db.py .gitignore context/STATUS.md context/developer/NOTES.md 2>/dev/null
  rm -f user_data/analysis/nse_pull.py user_data/analysis/nse_probe.py docs/correspondence/message-29.md "$REPORT" "$PROBE_REPORT" data/nse/manifests/pull-*.json
  rmdir data/nse/manifests data/nse 2>/dev/null
  echo "Rolled back: every tracked file this script touched is as before it ran (a created schema or a stored pull stays in the database; data files under data/nse/1d are git-ignored)."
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

echo "== delivery 19 (D2, WO 1.8: pull machinery$( [ "$PROBE" = "1" ] && echo ', Upstox 403 PROBE' )$( [ "$CREATE" = "1" ] && echo ', CREATE SCHEMA nse' )$( [ "$FIRST" = "1" ] && echo ', FIRST LIVE CALL (one symbol)' )) =="
HERE="$(cd "$(dirname "$0")" && pwd -P)"
[ -d "$REPO/.git" ] || die "$REPO is not a git repository"
REPO="$(cd "$REPO" && pwd -P)"
[ "$HERE" = "$REPO/deliveries/19" ] || die "apply.sh must sit in $REPO/deliveries/19/ (it is in $HERE)"

echo "-- 1. checks"
BAD=0
for pair in "nse_pull.py:$EXP_NSE_PULL" "nse_db.py:$EXP_NSE_DB" "nse_probe.py:$EXP_NSE_PROBE" "selftest_all.sh:$EXP_SELFTEST_ALL" "gitignore.txt:$EXP_GITIGNORE" "STATUS.md:$EXP_STATUS" "NOTES.md:$EXP_NOTES" "message-29.md:$EXP_MSG29"; do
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
git merge-base --is-ancestor "$BASE_COMMIT" HEAD || die "commit $BASE_COMMIT (delivery 17) is not in your history; run delivery 17 first"
git diff --quiet "$BASE_COMMIT" -- user_data/analysis || die "user_data/analysis differs from commit $BASE_COMMIT (the verified code); refusing to continue"
CODE_COMMIT="$(git rev-parse --short HEAD)"
echo "folder clean, on main, HEAD $CODE_COMMIT; user_data/analysis is byte-identical to $BASE_COMMIT"
[ "$(sha user_data/analysis/selftest_all.sh)" = "$OLD_SELFTEST_ALL" ] || die "selftest_all.sh is not the version this delivery replaces"
[ "$(sha user_data/analysis/nse_db.py)" = "$OLD_NSE_DB" ] || die "nse_db.py is not the version this delivery replaces"
[ "$(sha .gitignore)" = "$OLD_GITIGNORE" ] || die ".gitignore is not the version this delivery replaces"
[ "$(sha context/STATUS.md)" = "$OLD_STATUS" ] || die "context/STATUS.md is not the version this delivery replaces"
[ "$(sha context/developer/NOTES.md)" = "$OLD_NOTES" ] || die "context/developer/NOTES.md is not the version this delivery replaces"
for f in user_data/analysis/nse_pull.py user_data/analysis/nse_probe.py docs/correspondence/message-29.md "$REPORT" "$PROBE_REPORT"; do [ ! -e "$f" ] || die "$f already exists"; done
ls data/nse/manifests/pull-*.json >/dev/null 2>&1 && [ "$FIRST" = "1" ] && echo "note: earlier pull manifests exist; the first call adds a new pull" || true
[ "$(sha $REG)" = "$LIVE_REG_SHA" ] && [ "$(wc -l < $REG | tr -d ' ')" = "30" ] || die "the live registry is not the 30-line file; refusing to continue"
echo "live registry: 30 lines, unchanged"
PYBIN="$REPO/.venv/bin/python3"
[ -x "$PYBIN" ] || die "$PYBIN not found"
[ -f .env ] || die "NOTE FOR THE OWNER: there is no .env in $REPO (it holds the database settings for the database self-tests). Nothing was applied."
ENVCHK="$( cd user_data/analysis && "$PYBIN" - <<'PYEOF'
from nse_common import read_env
e = read_env()
db = bool(e.get("DATABASE_URL") or all(e.get(k) for k in ("PGHOST", "PGDATABASE", "PGUSER")))
tok = bool(e.get("UPSTOX_ANALYTICS_TOKEN") or e.get("UPSTOX_ACCESS_TOKEN"))
print(("db_yes" if db else "db_no") + " " + ("token_yes" if tok else "token_no"))
PYEOF
)"
case "$ENVCHK" in db_yes*) ;; *) die "NOTE FOR THE OWNER: .env has no database settings (DATABASE_URL or PGHOST, PGDATABASE, PGUSER). Nothing was applied." ;; esac
if [ "$FIRST" = "1" ] || [ "$PROBE" = "1" ]; then
  case "$ENVCHK" in *token_yes) echo ".env has an Upstox token (value never read here)" ;; *) die "NOTE FOR THE OWNER: --probe and --first-call need the read-only analytics token: generate it on your Upstox Developer Apps page and save it in .env as UPSTOX_ANALYTICS_TOKEN=... (never paste it). Nothing was applied." ;; esac
fi

echo "-- 2. backup, code in place, then ALL self-tests and the database self-tests"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
BK="$REPO/temp/backup-$STAMP"
mkdir -p "$BK"
cp $REG "$BK/registry.jsonl"
cp user_data/analysis/selftest_all.sh user_data/analysis/nse_db.py .gitignore "$BK/"
cp context/STATUS.md "$BK/STATUS.md"
cp context/developer/NOTES.md "$BK/developer-NOTES.md"
git rev-parse HEAD > "$BK/HEAD.txt"
if find "$BK" -name '*secret*' -o -name '.env*' | grep -q .; then die "a secrets file ended up in the backup; aborting"; fi
echo "backup written: $BK"
APPLIED=1
cp "$HERE/nse_pull.py" user_data/analysis/nse_pull.py
cp "$HERE/nse_db.py" user_data/analysis/nse_db.py
cp "$HERE/nse_probe.py" user_data/analysis/nse_probe.py
cp "$HERE/selftest_all.sh" user_data/analysis/selftest_all.sh
cp "$HERE/gitignore.txt" .gitignore
[ "$(sha user_data/analysis/nse_pull.py)" = "$EXP_NSE_PULL" ] && [ "$(sha user_data/analysis/nse_db.py)" = "$EXP_NSE_DB" ] && [ "$(sha user_data/analysis/nse_probe.py)" = "$EXP_NSE_PROBE" ] && [ "$(sha user_data/analysis/selftest_all.sh)" = "$EXP_SELFTEST_ALL" ] && [ "$(sha .gitignore)" = "$EXP_GITIGNORE" ] || die "a copy failed verification"
git check-ignore -q data/nse/1d/pull-1/x.csv || die "data/nse/1d/ is not git-ignored after the .gitignore update"
LOG="$REPO/temp/selftest-step19-$STAMP.log"
set +e
PYTHON="$PYBIN" bash user_data/analysis/selftest_all.sh > "$LOG" 2>&1
ST_CODE=$?
set -e
echo "tests started: $(grep -c '^=================== ' "$LOG")"
grep -E '^\*\*\* FAILED|^ALL SELF-TESTS|^SOME SELF-TESTS' "$LOG" || true
[ "$ST_CODE" -eq 0 ] || { echo "last 30 lines of the log:"; tail -30 "$LOG"; die "self-tests failed (exit $ST_CODE)"; }
grep -q '^ALL SELF-TESTS PASSED' "$LOG" || die "self-test output lacks 'ALL SELF-TESTS PASSED'"
grep -q "Self-test passed: nse_pull" "$LOG" || die "the nse_pull self-test did not report success"
grep -q "Self-test passed: nse_probe" "$LOG" || die "the nse_probe self-test did not report success"
[ "$(sha $REG)" = "$LIVE_REG_SHA" ] || die "the LIVE registry changed during the self-tests"
for t in "nse_db.py --self-test-db" "nse_pull.py --self-test-db"; do
  OUT="$REPO/temp/nse-dbtest-$STAMP.txt"
  set +e; ( cd user_data/analysis && "$PYBIN" $t ) > "$OUT" 2>&1; RC=$?; set -e
  cat "$OUT" | grep -E "^database:|^Database self-test|NOTE FOR THE OWNER" | cut -c1-240
  [ "$RC" -eq 0 ] || die "$t did not pass (exit $RC). Nothing was committed."
  grep -q "^Database self-test passed" "$OUT" || die "$t lacks its PASS line"
done
echo "live registry byte-identical after the tests"

if [ "$CREATE" != "1" ] && [ "$FIRST" != "1" ] && [ "$PROBE" != "1" ]; then
  echo
  echo "STOP (by design): started without --probe / --create-schema-nse / --first-call: checks, 50 self-tests and both database self-tests passed. Everything is put back and nothing is committed."
  echo "The diagnostic:  bash $HERE/apply.sh --probe"
  rollback
  FINISHED=1
  echo "OK (dry steps only)"
  exit 0
fi

PROBED=0
if [ "$PROBE" = "1" ]; then
  echo "-- 3p. Upstox 403 diagnostic: five read-only requests, 2 s apart (the token is never printed)"
  POUT="$REPO/temp/upstox-probe-$STAMP.txt"
  set +e; ( cd user_data/analysis && "$PYBIN" nse_probe.py --probe ) > "$POUT" 2>&1; RC=$?; set -e
  cat "$POUT"
  [ "$RC" -eq 0 ] || die "the probe script itself failed (exit $RC). Nothing was committed."
  [ "$(grep -c '^- P[1-5] ' "$POUT")" = "5" ] || die "the probe output lacks one of the five probes"
  mkdir -p docs/reports
  { echo "Upstox 403 diagnostic (Work Order 1.8), READ-ONLY, five requests, produced by deliveries/19/apply.sh on $(date -u +%Y-%m-%dT%H:%M:%SZ) (repo HEAD before this commit: $CODE_COMMIT)"; echo "command: python3 nse_probe.py --probe   (no token in this file)"; echo; cat "$POUT"; } > "$PROBE_REPORT"
  PROBED=1
fi

if [ "$CREATE" = "1" ]; then
  echo "-- 3a. create the production schema nse (idempotent; only objects inside it)"
  ( cd user_data/analysis && "$PYBIN" nse_pull.py --create-schema --yes-create-schema-nse ) || die "creating the schema nse failed (see the note above). Nothing was committed."
fi

PULLID=""
if [ "$FIRST" = "1" ]; then
  echo "-- 3b. FIRST LIVE CALL: ONE symbol (the first of the draw), format facts only"
  HAVE="$( cd user_data/analysis && "$PYBIN" - <<'PYEOF'
import nse_db
c = nse_db.connect()
cur = c.cursor()
cur.execute("SELECT count(*) FROM information_schema.tables WHERE table_schema = 'nse'")
print(cur.fetchone()[0])
PYEOF
)"
  [ "${HAVE:-0}" -ge 8 ] || die "the schema nse does not exist yet: run with --create-schema-nse as well. Nothing was committed."
  CALL="$REPO/temp/nse-first-call-$STAMP.txt"
  set +e; ( cd user_data/analysis && "$PYBIN" nse_pull.py --pull --symbols 1 ) > "$CALL" 2>&1; RC=$?; set -e
  cat "$CALL"
  [ "$RC" -eq 0 ] || die "the first live call did not complete (exit $RC; see the note above, the output contains no credentials). Nothing was committed."
  PULLID="$(grep -o '^pull [0-9]* done' "$CALL" | head -1 | awk '{print $2}')"
  [ -n "$PULLID" ] && [ -f "data/nse/manifests/pull-$PULLID.json" ] || die "the pull manifest was not written"
  grep -q '"export_sha256"' "data/nse/manifests/pull-$PULLID.json" || die "the manifest lacks the export hash"
  mkdir -p docs/reports
  { echo "First live call (Work Order 1.8): ONE symbol, format facts only (no price statistic), produced by deliveries/18/apply.sh on $(date -u +%Y-%m-%dT%H:%M:%SZ) (repo HEAD before this commit: $CODE_COMMIT)"; echo "command: python3 nse_pull.py --pull --symbols 1   (no credentials in this file)"; echo; cat "$CALL"; } > "$REPORT"
fi

echo "-- 4. place documents, commit, push"
cp "$HERE/NOTES.md" context/developer/NOTES.md
cp "$HERE/STATUS.md" context/STATUS.md
cp "$HERE/message-29.md" docs/correspondence/message-29.md
[ "$(sha context/developer/NOTES.md)" = "$EXP_NOTES" ] && [ "$(sha context/STATUS.md)" = "$EXP_STATUS" ] && [ "$(sha docs/correspondence/message-29.md)" = "$EXP_MSG29" ] || die "a document copy failed verification"
[ "$(sha $REG)" = "$LIVE_REG_SHA" ] || die "the LIVE registry changed"
secret_guard
git push --dry-run origin main >/dev/null 2>&1 || die "cannot reach GitHub for a push (checked before committing)"
DELIV="deliveries/19/apply.sh deliveries/19/nse_pull.py deliveries/19/nse_db.py deliveries/19/nse_probe.py deliveries/19/selftest_all.sh deliveries/19/gitignore.txt deliveries/19/STATUS.md deliveries/19/NOTES.md deliveries/19/message-29.md"
PATHS="user_data/analysis/nse_pull.py user_data/analysis/nse_db.py user_data/analysis/nse_probe.py user_data/analysis/selftest_all.sh .gitignore context/developer/NOTES.md context/STATUS.md docs/correspondence/message-29.md $DELIV"
[ "$PROBED" = "1" ] && PATHS="$PATHS $PROBE_REPORT"
[ -n "$PULLID" ] && PATHS="$PATHS data/nse/manifests/pull-$PULLID.json $REPORT"
git add $PATHS
STAGED="$(git diff --cached --name-only | LC_ALL=C sort | tr '\n' ' ')"
WANT="$(printf '%s\n' $PATHS | LC_ALL=C sort | tr '\n' ' ')"
[ "$STAGED" = "$WANT" ] || die "staged paths differ from the expected set: $STAGED"
if git diff --cached --name-only | grep -q -E '(^|/)\.env$|\.csv$'; then die ".env or a data file is staged; refusing"; fi
git commit -q -m "[D2] WO 1.8: pull machinery (one data_pull per run, resume, export hash, manifest), read-only Upstox 403 probe$( [ "$PROBED" = "1" ] && echo " (output committed)" )$( [ -n "$PULLID" ] && echo ", first live call on ONE symbol (pull $PULLID)" ), schema nse behind a flag, .gitignore for data/nse/1d, STATUS/NOTES, message-29; no registry write"
COMMITTED=1
HASH="$(git rev-parse --short HEAD)"
secret_guard
git push origin main
FINISHED=1
echo
echo "PASS  commit $HASH"
