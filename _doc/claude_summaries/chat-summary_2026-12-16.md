# Chat summary — 2026-12-16

## Session 1

### VS Code terminals no longer open with the venv

- **Request:** new VS Code terminals used to start with the repo's `venv` active and no longer did. How to make it automatic again?
- **What was found:** the Python settings still matched the February fix, and the venv and the extension's folder selection were fine. The user confirmed that freshly opened terminals failed too, not only restored ones. The likely cause is a VS Code update breaking the `shellStartup` activation mode, which depends on VS Code's shell integration. Full cause and fix: [programming_notes.md → Follow-up: `shellStartup` stopped activating](../programming_notes.md#follow-up-shellstartup-stopped-activating-dec-16-2026). The local settings, extension logs and versions were checked; the details are kept privately.
- **Decision (Claude's, approved in the plan):** switch the user-level setting `python-envs.terminal.autoActivationType` to `command`, keeping `python.terminal.activateEnvironment` at `false` so the February double activation doesn't return. This is a user setting outside the repo, so no tracked code changed.
- **Changes:** a follow-up section in the existing notes entry on double activation.
- **Left open:** a new terminal still didn't activate right after the change, and the extension's log showed it still using `shellStartup`, so the running extension hadn't picked up the new value. The user will restart VS Code (or reload the window) later, then open a new terminal to confirm `(venv)` appears once. `shellStartup` can be tried again after a later VS Code update.
