# SRAP Demo — Self-Refining Agentic Production

This demo shows a complete ORS evaluation cycle:
**Generate → Evaluate → Refine → Re-evaluate**

## What's in this demo

- `rubric.ors.json` — A simple writing quality rubric
- `iteration-1-eval.json` — First evaluation (initial draft)
- `iteration-2-eval.json` — Second evaluation (after refinement)
- `iteration-3-eval.json` — Third evaluation (converged)
- `run-demo.sh` — Shell script that runs the full cycle using the ORS CLI

## Running the demo

```bash
# From the project root
npm run build

# Score iteration 1
node dist/cli/index.js score demo/srap/rubric.ors.json demo/srap/iteration-1-eval.json

# Compare iterations 1 and 2
node dist/cli/index.js compare demo/srap/iteration-1-eval.json demo/srap/iteration-2-eval.json

# Compare iterations 2 and 3 (convergence detected)
node dist/cli/index.js compare demo/srap/iteration-2-eval.json demo/srap/iteration-3-eval.json

# Or run the full demo
bash demo/srap/run-demo.sh
```

## The SRAP Cycle

1. **Generate** — An AI agent produces an artifact (e.g., a blog post)
2. **Evaluate** — The artifact is scored against the ORS rubric
3. **Refine** — Feedback from the evaluation drives improvements
4. **Re-evaluate** — The improved artifact is scored again
5. **Converge** — When improvement drops below threshold, the cycle stops

In this demo, convergence is detected at iteration 3 (delta < 0.1).
