#!/usr/bin/env bash
set -e

SESSION_NAME="szakdoga"

[ -z "$1" ] && { echo "Error: missing interface parameter"; echo "Usage: $0 <interface>"; exit 1; }

# If the session already exists, just attach to it
if tmux has-session -t "$SESSION_NAME" 2>/dev/null; then
  echo "tmux session '$SESSION_NAME' already exists. Attaching..."
  exec tmux attach -t "$SESSION_NAME"
fi

# -------------------------
# Window 1: Evaluators (4 panes)
# -------------------------

tmux new-session -d -s "$SESSION_NAME" -n "evaluators"

# Make 4 panes first
tmux split-window -h -t "$SESSION_NAME":evaluators        # panes 0,1
tmux split-window -v -t "$SESSION_NAME":evaluators.0      # pane 2
tmux split-window -v -t "$SESSION_NAME":evaluators.1      # pane 3
tmux select-layout -t "$SESSION_NAME":evaluators tiled

# Now explicitly send commands to each pane

# Pane 0: RF
tmux select-pane -t "$SESSION_NAME":evaluators.0
tmux send-keys \
  "python -m evaluator --endpoint tcp://127.0.0.1:7777 --mode model --model-type rf   --models-dir ml/models --log-path logs/pred_rf.csv" C-m

# Pane 1: LR
tmux select-pane -t "$SESSION_NAME":evaluators.1
tmux send-keys \
  "python -m evaluator --endpoint tcp://127.0.0.1:7777 --mode model --model-type lr   --models-dir ml/models --log-path logs/pred_lr.csv" C-m

# Pane 2: XGB
tmux select-pane -t "$SESSION_NAME":evaluators.2
tmux send-keys \
  "python -m evaluator --endpoint tcp://127.0.0.1:7777 --mode model --model-type xgb  --models-dir ml/models --log-path logs/pred_xgb.csv" C-m

# Pane 3: LSTM
tmux select-pane -t "$SESSION_NAME":evaluators.3
tmux send-keys \
  "python -m evaluator --endpoint tcp://127.0.0.1:7777 --mode model --model-type lstm --models-dir ml/models --log-path logs/pred_lstm.csv" C-m

# -------------------------
# Window 2: Dashboard
# -------------------------

tmux new-window -t "$SESSION_NAME" -n "dashboard"
tmux send-keys -t "$SESSION_NAME":dashboard \
  "streamlit run dashboard.py" C-m

# -------------------------
# Window 3: Preprocessor
# -------------------------

tmux new-window -t "$SESSION_NAME" -n "preprocessor"
tmux send-keys -t "$SESSION_NAME":preprocessor \
  "python -m preprocessor -i $1 -f 'tcp or udp or icmp' --pub-endpoint tcp://127.0.0.1:7777 --pub-policy window --pub-window 60" C-m

# -------------------------
# Attach
# -------------------------

tmux select-window -t "$SESSION_NAME":evaluators
exec tmux attach -t "$SESSION_NAME"
