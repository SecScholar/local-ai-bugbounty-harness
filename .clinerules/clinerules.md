# PROJECT CONTEXT — Local AI Bug Bounty Harness
# You (Cline) MUST follow these rules. They encode hard-won decisions.

## 0. Golden Rules
- The repo IS the source of truth. Never edit scripts in ~; edit in the repo.
- Ship small PRs. Never "polish for hours" — commit ugly, iterate.
- Dogfood: every real fix goes into the repo, committed.
- No secrets in git. .env and ~/.openwebui.env are gitignored. Verify before commit.

## 1. Architecture (the "Holy Trinity")
- BRAIN  = Open WebUI (Podman, :3000) + local RAG Knowledge Bases
- HANDS  = Cline (you) + Cursor/VSCodium, talking to Ollama
- LAB    = Kali Distrobox (kali-bounty) for safe execution
- Ollama runs on the HOST (:11434). Containers reach it via
  host.containers.internal (Podman-in-Podman needs --add-host=host.containers.internal:host-gateway).

## 2. Distro Portability (install.sh)
- Detect via /etc/os-release ID + ID_LIKE. Map: dnf/apt/pacman/zypper/apk.
- Ollama + Tailscale use their official curl|sh installers (auto-detect distro).
- PEP 668: Debian/Ubuntu/Kali BLOCK system pip. ALWAYS use venv: ~/.bounty-ai/venv.
- Alpine: needs build-base + python3-dev for wheels (musl).
- Sleep prevention (portable, not KDE-specific): systemctl mask sleep suspend hibernate hybrid-sleep.

## 3. Open WebUI API — the traps we already hit (DO NOT REPEAT)
- KB list returns {'items': [...], 'total': N} — NOT a bare list, NOT 'data'.
- Model create/update: 405 on POST /models/update. Use DELETE then POST /models/create.
- Model payload: `params` MUST be at root level. `meta.capabilities` MUST be a dict {}, not a list.
- File upload: the knowledge_id goes in a form field named `data` as a JSON string:
    data={'data': json.dumps({"knowledge_id": kb_id})}
  NOT `meta`, NOT a bare `knowledge_id` field.
- Two-step upload is the reliable path:
    1) POST /api/v1/files/  -> get file_id
    2) POST /api/v1/knowledge/{kb_id}/file/add  json={"file_id": ...}
  A 200 on step 1 alone does NOT mean it's linked. ALWAYS verify via /knowledge/{id}/files.
- API key = sk-... (non-expiring). JWT = eyJ... (expires 4w). Automation MUST use sk-.
  If a user pastes eyJ..., reject it.

## 4. Knowledge Base file filtering
- BLOCK binaries: jpg png gif svg mp4 zip pack rev idx lock sample worktree phar class so dll exe bin dat jar war.
- ALLOW text/code: md txt py sh bash bats json yaml yml html xml css js php rb go java c cpp h sql conf ini toml csv log rst tex ps1 bat sol rs ts ipynb pdf php3 php4 php5 php7 php8 pht phtml phpt demo promisor.
- Extensionless files: sniff first 1KB as UTF-8; if decodes, it's text -> upload.
- Expected counts: Payloads ~386, Methodology ~1500, Skills-Prompts ~3700. If you get 0, the link step failed.

## 5. Three Models (already created via setup_models.py)
- BugBounty-Pro  (qwen2.5-coder:14b) num_ctx=8192 temp=0.2  FunctionCalling=LEGACY (forces RAG)  KBs=Payloads+Methodology  WebSearch=OFF
- Tech-SysAdmin  (qwen2.5-coder:14b) num_ctx=8192 temp=0.2  WebSearch=ON
- Web-Researcher (llama3.1:8b)       num_ctx=4096 temp=0.7  WebSearch=ON  num_keep=4
- SearXNG query URL in Open WebUI: http://host.containers.internal:8888/search?q=

## 6. Config generation (scripts/configure_env.py)
- Interactive, self-validating. Prompts for URL + key, LIVE-tests the key before writing.
- Writes ~/.openwebui.env with chmod 0600 programmatically.
- Detects eyJ (JWT) and warns. Never write a config that failed validation.

## 7. What Cline should DO when asked to "set up the harness"
1. Confirm Ollama is running: curl -s http://localhost:11434/api/tags
2. Run install.sh (idempotent — safe to re-run).
3. Run configure_env.py (prompts user for key).
4. Run upload_kb.py, then setup_models.py.
5. Verify: GET /knowledge/ shows non-zero file_count for all three KBs.
6. If file_count==0 -> the two-step link failed; debug the /file/add response.

## 8. Parking lot (v0.2+, do NOT build now)
- pgvector + CVE/KEV hybrid DB (SQL exact + vector semantic).
- reNgine API custom tool.
- NixOS flake.
