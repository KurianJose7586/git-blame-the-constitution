#!/usr/bin/env bash
# T26's 70B baselines on hosted models, through OpenRouter (M2.md's Gate, 26 Dec). The key stays in the environment.
#   SANSHODHAN_KEY=... bash model/t26-hosted.sh MODEL SET SHOTS     e.g. llama dev 5; ripple india 0
# Only hosts that keep no data, take the schema and serve 16-bit weights.
set -euo pipefail
: "${SANSHODHAN_KEY:?set it to an OpenRouter key}"
case $1 in
  llama) model=meta-llama/llama-3.3-70b-instruct; host=coreweave/fp16 ;;
  ripple) model=ricursiveai/ripple-65b-preview; host=together ;;
  *) echo "llama or ripple" >&2; exit 2 ;;
esac
case $2 in
  dev) items=out/dev/indian-dev.jsonl ;;
  india) items=out/indiaamend-200/items.jsonl ;;
  *) echo "dev or india" >&2; exit 2 ;;
esac
out=out/runs/t26/$1-$2-$3; mkdir -p out/runs/t26; rm -f "$out.usage.jsonl"
export SANSHODHAN_URL=https://openrouter.ai/api/v1 SANSHODHAN_MODEL=$model SANSHODHAN_GRAMMAR=enum SANSHODHAN_RETRIES=0 \
  SANSHODHAN_MAX_TOKENS=8192 SANSHODHAN_SHOTS=$3 SANSHODHAN_SHOTS_FROM=out/train/silver.train.jsonl \
  SANSHODHAN_USAGE=$out.usage.jsonl \
  SANSHODHAN_EXTRA="{\"provider\": {\"only\": [\"$host\"], \"require_parameters\": true, \"data_collection\": \"deny\", \"zdr\": true}}"
uv run eval/run.py model/sanshodhan.py:system "$items" --by stratum --runs 1 --save "$out.items.jsonl" | tee "$out.table.md"
