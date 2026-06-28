# Phase 5 — Failure Recovery Test Log

## Mechanism 1: Error-aware retry on tool-call JSON failures
- Triggered 4 times across different tasks (GitHub trending, Python release year, iPhone release year)
- Root cause: Groq's tool-call argument parser fails on multi-line/commented execute_python code
- Result: 100% recovery rate via retry with stricter "no comments, simple code" instruction

## Mechanism 2: Structural repeated-query blocking
- Test: forced model to attempt identical search twice
- Result: second attempt blocked at code level before reaching Tavily API
- Proves: code-enforced constraints succeed where prompt-only instructions failed
  (model previously ignored prompted "stop after 2 attempts" rule)

## Mechanism 3: Tool-error detection + correction injection
- Test A (unfixable): print(10/0) -> ZeroDivisionError
  -> model correctly explained the error, did not retry (correct behavior, no valid fix exists)
- Test B (fixable): print('Result: ' + 5) -> TypeError
  -> model received injected error detail, corrected to print('Result: ' + str(5)), succeeded
- Proves: model distinguishes fixable vs unfixable errors and responds appropriately to each

## Known limitation carried forward
- execute_python uses subprocess, not a real sandbox (filesystem access not restricted)
- Acceptable for portfolio/controlled-input use, documented as not production-secure