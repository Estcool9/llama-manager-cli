# llama-manager-cli

Cross-platform CLI for llama.cpp servers and GGUF model discovery on Windows, Linux and macOS.

**Status: early MVP (0.1.0).** Separate from the bespoke homelab scripts. This tool does not rewrite llama.cpp native configuration and never loads a downloaded model automatically.

## Install
Requires Python 3.10+.

Windows PowerShell:
```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install .
llmctl --help
```

Linux/macOS:
```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
llmctl --help
```

## Commands
```sh
llmctl health
llmctl models
llmctl search qwen
llmctl files BoldingBuilds/Qwen4-35B-A3B-Abliterated-GGUF
llmctl pull BoldingBuilds/Qwen4-35B-A3B-Abliterated-GGUF Qwen4-35B-A3B-Abliterated-Q4_K_M.gguf --alias qwen4-abliterated
llmctl chat --model qwen4 "Bonjour"
```

Default endpoint: `http://127.0.0.1:8080/v1`. First run creates `~/.llm-manager/config.json` (Windows: `%USERPROFILE%\.llm-manager\config.json`). Set `LLM_MANAGER_HOME` to change the config directory. Optional API key is read from the environment variable configured by `api_key_env` (default `LLAMA_API_KEY`).

## Safety
- Downloads only; no automatic load, unload, router restart, or native config edits.
- Inspect model license, provenance, quantization, disk and hardware requirements.
- Never expose an unauthenticated inference API publicly.
- Only test systems you own or are explicitly authorized to assess.

## Development
```sh
python -m pip install -e . pytest
python -m pytest
```
CI runs Python 3.10–3.12 on Ubuntu, Windows and macOS.

## Roadmap
- [ ] Endpoint management and credential handling
- [ ] GGUF metadata inspection and RAM/VRAM/disk preflight
- [ ] Explicit opt-in llama-server lifecycle adapter
- [ ] Safe model switching with capability detection
- [ ] mmproj, draft/MTP companion files and profiles
- [ ] Open WebUI/Hermes helpers
- [ ] Release binaries, installers and shell completion
- [ ] Disposable-server integration tests

MIT licensed. See LICENSE.
