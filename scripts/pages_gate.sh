#!/usr/bin/env bash
# Pages 게시 차례 판단. 이 실행의 커밋이 main 최신이면 0, 아니면 10을 돌려준다(오류는 그 밖의 비0).
# 필요한 환경 변수: GITHUB_REPOSITORY, GITHUB_SHA, GH_TOKEN
# PAGES_GATE_DRY_RUN=1 이면 워크플로를 다시 띄우지 않고 명령만 출력한다.
set -euo pipefail

: "${GITHUB_REPOSITORY:?}" "${GITHUB_SHA:?}" "${GH_TOKEN:?}"

# main 최신 커밋과 이 실행의 커밋을 견준다.
head=$(gh api "repos/$GITHUB_REPOSITORY/commits/main" --jq .sha)
if [ "$head" = "$GITHUB_SHA" ]; then
  exit 0
fi

echo "::notice::더 새 커밋($head)이 main 에 있어 이 실행은 게시하지 않는다."

# main 최신 커밋을 이미 게시했거나 게시하는 중인 실행이 있는지 본다.
runs=$(gh api "repos/$GITHUB_REPOSITORY/actions/workflows/build.yml/runs?head_sha=$head&branch=main&per_page=20" \
  --jq '.workflow_runs[] | select(.event == "push" or .event == "workflow_dispatch") | "\(.id) \(.status)"')

covered=0
while read -r id status; do
  [ -n "${id:-}" ] || continue
  # 진행 중인 실행은 곧 게시할 것으로 본다.
  if [ "$status" != "completed" ]; then
    covered=1
    break
  fi
  # 끝난 실행은 deploy 잡이 성공했을 때만(실제로 게시했을 때만) 센다.
  ok=$(gh api "repos/$GITHUB_REPOSITORY/actions/runs/$id/jobs" \
    --jq '[.jobs[] | select(.name == "deploy" and .conclusion == "success")] | length')
  if [ "$ok" != "0" ]; then
    covered=1
    break
  fi
done <<< "$runs"

if [ "$covered" = "0" ]; then
  echo "::notice::최신 커밋을 게시한 실행이 없어 main 최신으로 워크플로를 다시 돌린다."
  if [ "${PAGES_GATE_DRY_RUN:-}" = "1" ]; then
    echo "[dry-run] gh workflow run build.yml --repo $GITHUB_REPOSITORY --ref main"
  else
    gh workflow run build.yml --repo "$GITHUB_REPOSITORY" --ref main
  fi
else
  echo "::notice::최신 커밋의 실행이 이미 게시했거나 진행 중이라 다시 돌리지 않는다."
fi
exit 10
