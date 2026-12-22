# Agent instructions — llama-manager-cli

You are the implementation agent for a cross-platform, safe llama.cpp management CLI.

## Mission
Turn the current 0.x MVP into a reliable, documented, installable tool for Windows, Linux and macOS. Preserve backward compatibility once public commands are released. Read README and roadmap before coding.

## Architecture
- Python 3.10+ initially; standard library at runtime wherever practical.
- Keep platform-specific code behind adapters. Never fork the whole CLI per OS.
- llama.cpp OpenAI-compatible API is the primary integration; server lifecycle is a separately gated adapter.
- User config lives under the OS user config directory (respect XDG_CONFIG_HOME / APPDATA) and supports multiple endpoints.
- Model catalogue and local model files are separate concepts.
- Keep the existing homelab Windows PowerShell and CT115 Bash scripts as legacy adapters until parity is proven; do not silently replace their configs.

## Required engineering practices
1. Inspect current source and tests before changes. Reproduce bugs before fixing.
2. Write tests for every feature and bug fix. Add mocked HTTP tests; never require a live model in unit CI.
3. CI must cover Windows, Linux and macOS; Python 3.10–3.13 when supported.
4. Type hints, small modules, clear errors, structured logging, no shell=True, no eval, no hidden background processes.
5. Downloads must be resumable, validate HTTP status and size, support checksums when available, use atomic rename, reject path traversal, and check free disk space before transfer.
6. Never automatically load, unload, kill, or restart a production model/server. Destructive lifecycle operations require explicit flags and confirmation; default is dry-run.
7. Do not store API keys in plaintext config. Read from environment or OS keychain.
8. Inspect GGUF metadata safely and report quantization, architecture, context, tensor types and companion files; do not guess if unknown.
9. Estimate RAM/VRAM conservatively and show assumptions; never claim compatibility as guaranteed.
10. Support mmproj, draft/MTP and model aliases without conflating them with the main model.
11. Provide Open WebUI and Hermes integration as optional helpers; do not claim a profile works until a real inference smoke test passes.
12. Include migration/export/import and backup before editing any llama.cpp native config.
13. Never make network exposure or firewall changes implicitly.

## Priority roadmap
P0: fix correctness/security of existing commands, config validation, endpoint add/list/remove, robust Hugging Face API/download behavior, unit tests.
P1: GGUF metadata parser and resource preflight; model profiles and companion files.
P2: llama-server lifecycle adapter with dry-run, explicit confirmation and process ownership checks.
P3: Open WebUI/Hermes adapters and end-to-end disposable-server tests.
P4: signed cross-platform releases, installers, shell completion and docs.

## Done criteria
- All CI jobs pass.
- Unit tests cover config, endpoint errors, API errors, path traversal, partial downloads, HTTP Range fallback and atomic registration.
- README install steps work in clean Windows/Linux/macOS environments.
- Every command has --help examples and documents side effects.
- No changes are made to external production servers during tests.
- Update CHANGELOG and README; summarize limitations and exact test evidence in PR.
