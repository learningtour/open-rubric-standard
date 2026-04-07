#!/usr/bin/env bash
# SRAP Demo — Self-Refining Agentic Production cycle
# Demonstrates: score → compare → convergence detection

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
CLI_JS="$PROJECT_ROOT/dist/cli/index.js"
RUBRIC="$SCRIPT_DIR/rubric.ors.json"

echo "═══════════════════════════════════════════════════════════"
echo "  SRAP Demo — Self-Refining Agentic Production"
echo "  Open Rubric Standard by LearningTour"
echo "═══════════════════════════════════════════════════════════"
echo ""

# Validate the rubric first
echo "▶ Step 0: Validate rubric"
node "$CLI_JS" validate "$RUBRIC"
echo ""

# Iteration 1: Score initial draft
echo "═══════════════════════════════════════════════════════════"
echo "  ITERATION 1 — Initial Draft"
echo "═══════════════════════════════════════════════════════════"
node "$CLI_JS" score "$RUBRIC" "$SCRIPT_DIR/iteration-1-eval.json"

# Iteration 2: Score refined draft
echo "═══════════════════════════════════════════════════════════"
echo "  ITERATION 2 — After First Refinement"
echo "═══════════════════════════════════════════════════════════"
node "$CLI_JS" score "$RUBRIC" "$SCRIPT_DIR/iteration-2-eval.json"

echo "═══════════════════════════════════════════════════════════"
echo "  COMPARISON: Iteration 1 → 2"
echo "═══════════════════════════════════════════════════════════"
node "$CLI_JS" compare "$SCRIPT_DIR/iteration-1-eval.json" "$SCRIPT_DIR/iteration-2-eval.json"

# Iteration 3: Score final draft
echo "═══════════════════════════════════════════════════════════"
echo "  ITERATION 3 — After Second Refinement"
echo "═══════════════════════════════════════════════════════════"
node "$CLI_JS" score "$RUBRIC" "$SCRIPT_DIR/iteration-3-eval.json"

echo "═══════════════════════════════════════════════════════════"
echo "  COMPARISON: Iteration 2 → 3 (Convergence Expected)"
echo "═══════════════════════════════════════════════════════════"
node "$CLI_JS" compare "$SCRIPT_DIR/iteration-2-eval.json" "$SCRIPT_DIR/iteration-3-eval.json"

echo "═══════════════════════════════════════════════════════════"
echo "  SRAP Demo Complete"
echo ""
echo "  Summary:"
echo "  - Iteration 1: FAIL (2.325 < 3.5)"
echo "  - Iteration 2: FAIL (3.35 < 3.5)"
echo "  - Iteration 3: PASS (3.675 ≥ 3.5)"
echo "  - Convergence detected at iteration 3"
echo "═══════════════════════════════════════════════════════════"
