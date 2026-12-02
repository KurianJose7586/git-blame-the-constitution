#!/bin/sh
# M2.md T20 on the Constitution: each amending Act since 2000 replayed by the baseline on the silver history as it
# stood before the Act, and checked against the silver history after it (model/t20-replay.sh). Needs
# out/constitution-silver (model/build-replays.py, then publish/build_repo.py) and sources/constitution/. Run from
# the repository's root.
#
#     sh model/t20-constitution.sh [NNN ...]      # default: every amendment-NNN.pdf
#
# The Act's text is its hand transcription where a scan needs one (amendment-NNN.transcribed.txt), else the text
# layer of a Gazette print: gazette-NNN.pdf (archive.org's e-Gazette mirror) before amendment-NNN.pdf. The Legislative
# Department's retyped copies (Word) aren't the Act's words and are skipped (decisions, 2 Dec).
set -e
SRC=sources/constitution; OUT=out/t20/constitution
[ $# -gt 0 ] || set -- $(ls $SRC/amendment-*.pdf | sed 's/.*amendment-\([0-9]*\)\.pdf/\1/')
for n in "$@"; do
  d=$OUT/$n; pdf=$SRC/gazette-$n.pdf; [ -f $pdf ] || pdf=$SRC/amendment-$n.pdf
  if [ -f $SRC/amendment-$n.transcribed.txt ]; then mkdir -p $d; cp $SRC/amendment-$n.transcribed.txt $d/act.txt
  elif pdfinfo $pdf | grep -q "Microsoft"; then echo "$n: only a retyped copy, skipped"; continue
  else mkdir -p $d; uv run ingest/pdf.py --gazette $pdf $d/act.txt >/dev/null 2>&1; fi
  # "(Eighty-ninth Amendment)" from s. 1, across line breaks and margin notes; the year varies by copy (2001, 2002)
  name=$(tr -s '\n\f ' '   ' < $d/act.txt | grep -oE "may be called the Constitution \([A-Za-z -]+\)" | head -1 \
         | sed 's/may be called the //; s/[()]/\\&/g')
  sh model/t20-replay.sh out/constitution-silver $d $d/act.txt "The $name Act, [0-9]{4}" || true
done
