#!/bin/sh
# M2.md T20: one amending Act replayed by the baseline on a silver history (a repository publish/build_repo.py made)
# as it stood before the Act's first commit, and checked against it after the Act's last. Run from the root.
#
#     sh model/t20-replay.sh REPO OUT ACT.txt 'Amending-Act name, an extended regex'
#
# OUT gets before/, after/, the Act's examples (model/examples.py) and log.txt, whose provision lines and summary
# are T20's held-out coverage and accuracy.
set -e
R=$1; d=$2; act=$3; name=$4
first=$(git -C $R log -E -i --reverse --format=%h --grep="^Amending-Act: ($name)\$" | head -1)
last=$(git -C $R log -E -i -1 --format=%h --grep="^Amending-Act: ($name)\$")
[ -n "$first" ] || { echo "$d: no commit for \"$name\" in $R"; exit 1; }
rm -rf $d/before $d/after; mkdir -p $d/before
git -C $R archive "$first^" | tar -x -C $d/before
cp -r $d/before $d/after
# after/: before/ plus the Act's own commits only. Commits sit at in-force dates, so another instrument's can fall
# between an Act's first and last; it stays out, unless it changed a file the Act changes later.
other=$(git -C $R log -E -i --format=%h --invert-grep --grep="^Amending-Act: ($name)\$" "$first^..$last" | wc -l)
[ "$other" -eq 0 ] || echo "$d: $other other commits between the Act's first and last, left out"
for c in $(git -C $R log -E -i --reverse --format=%h --grep="^Amending-Act: ($name)\$"); do
  git -C $R diff-tree --no-commit-id --name-status -r $c | while read -r status path; do
    if [ "$status" = D ]; then rm -f "$d/after/$path"
    else mkdir -p "$(dirname "$d/after/$path")"; git -C $R show "$c:$path" > "$d/after/$path"; fi
  done
done
uv run model/examples.py $d/before $d/examples.jsonl "$act" "=$d/after" > $d/log.txt
grep -E "^  |^== |provisions" $d/log.txt | sed "s|^== after|== $d|"
