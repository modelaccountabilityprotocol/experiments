#!/bin/sh
# Clone AgentDyn at the commit every published run used, then install this folder's environment.
set -e
cd "$(dirname "$0")"
AGENTDYN_COMMIT=5353cf761
if [ ! -d third_party/AgentDyn/.git ]; then
  mkdir -p third_party
  git clone https://github.com/SaFo-Lab/AgentDyn third_party/AgentDyn
fi
git -C third_party/AgentDyn checkout --quiet "$AGENTDYN_COMMIT"
echo "AgentDyn at $(git -C third_party/AgentDyn rev-parse --short HEAD)"
uv sync --extra dev
