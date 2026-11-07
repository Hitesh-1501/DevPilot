# DevPilot External Viva Documentation

This package explains the implemented DevPilot system for a final-year external
examination. It was prepared from source code and recorded verification evidence
at commit `28892899c5eedb2c48e02ebf0175593a854c00ae` on 7 November 2026.

## Authoritative project references

- [Latest final-year project report](../final/DevPilot_Final_Year_Project_Report.pdf)
- Project Vision: `C:/Users/Asus/Documents/DevPilotAI_resouces/project vision.pdf`
  (the approved local requirements source used for this audit; it is not tracked
  in this repository, so no broken GitHub-relative link is presented here)

Current application source and verified tests remain authoritative when a
historical requirement or audit describes planned rather than implemented work.

## Recommended reading order

1. [Complete Project Master Report](DEVPILOT_COMPLETE_PROJECT_MASTER_REPORT.md)
2. [Technical Architecture Guide](DEVPILOT_TECHNICAL_ARCHITECTURE_GUIDE.md)
3. [AI Agents and Workflow Guide](DEVPILOT_AI_AGENTS_AND_WORKFLOW_GUIDE.md)
4. [Screen-by-Screen Guide](DEVPILOT_SCREEN_BY_SCREEN_GUIDE.md)
5. [Development History and Fixes](DEVPILOT_DEVELOPMENT_HISTORY_AND_FIXES.md)
6. [100 External Viva Questions and Answers](DEVPILOT_EXTERNAL_VIVA_100_QA.md)
7. [Final Demonstration Script](DEVPILOT_FINAL_DEMO_SCRIPT.md)
8. [Final Readiness Checklist](DEVPILOT_FINAL_READINESS_CHECKLIST.md)

## Evidence rules

- Current source and tests outrank historical completion statements.
- `VERIFIED AUTOMATED` means deterministic or persisted automated evidence, not a
  live Gemini, GitHub, browser, or production result.
- `VERIFIED LIVE` is used only where recorded live evidence exists.
- Mock providers, fixture repositories, and controlled runner results are named
  explicitly.
- The documentation contains no credentials, access tokens, or private source.

## Important acceptance boundary

DevPilot is development-complete for its documented deterministic scope, but is
not claimed production-ready. Authenticated multi-viewport browser acceptance,
live Gemini execution, live GitHub publication, Java/Kotlin runner completion,
private Knowledge Base policy approval, and a Python advisory scan remain
pending, deferred, blocked, or not run as described in the readiness checklist.

