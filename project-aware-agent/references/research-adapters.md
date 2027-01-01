# Research adapters — opt-in routing

Select only the relevant adapter. Use --help and --plan before any external call. No automatic installs, credentials, data sharing, login automation or bypassing limits; public queries only with explicit authorization and confirmed budget/free quota. Search excerpts and generated opinions are not source evidence. Prefer the host search/read path if configured adapters are unavailable.

## ai-research

Use scripts/ai_research.py --help. Use --plan before network calls; public queries only, explicit authorization and confirmed free quota where applicable. Generated opinions are not source evidence.

## local-ai-research

Use scripts/local_ai_research.py --help. Plan first; only approved loopback services, no model downloads or cloud fallback.

## exa-research

Use scripts/exa_research.py --help and --plan. Explicit authorization is required for public queries and possible API costs.

## Detailed adapter routes (preserved from the previous root index)

- Multi-provider AI research: read `references/ai-research.md`; use `scripts/ai_research.py` for Tavily search/extract, OpenRouter free-model opinions, optional Gemini grounding and Perplexity search, and manual portal handoff/import. Prefer free-only paths; no paid or unknown-cost API calls without explicit cost authorization. Do not equate generated answers with source evidence. Do not automate free web-chat login or bypass limits.
- Self-hosted research: read `references/local-ai-research.md`; use `scripts/local_ai_research.py` for approved loopback SearXNG public discovery and installed, cloud-disabled Ollama models. Search excerpts and model opinions are unverified. No automatic installs, model downloads, paid fallback, or external disclosure.
- Exa public web research: read `references/exa-research.md`; use `scripts/exa_research.py` when authorized and configured. Otherwise use host search/read. Never send private project data or claim live Exa access without a successful call.
