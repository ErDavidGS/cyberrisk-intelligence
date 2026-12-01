# LangFlow installation and flow

1. Install `langflow` using a supported Python virtual environment, then run `langflow run --host 127.0.0.1 --port 7860`. Install and start Ollama, then `ollama pull llama3.2:3b`.
2. Use the **LangFlow visual editor** to create Chat Input → Ollama → Chat Output, with the no-hallucination system instruction and `http://127.0.0.1:11434` as model base URL. The included `CyberRisk_Ollama_Flow.json` is a **flow interchange blueprint**, not a verified version-specific export. LangFlow JSON component fields change across versions, so adjust or recreate these three nodes if import validation fails.
3. After saving a runnable flow, copy its ID to `LANGFLOW_FLOW_ID` in backend `.env`, then restart FastAPI. Configure `LANGFLOW_API_KEY` if required. The frontend calls the real `/api/v1/ai/langflow/run` endpoint, not an imitation.
4. For strict data-scoping requirements, use the primary LangChain `/api/v1/ai/ask` endpoint: it injects authorized read-only PostgreSQL context into the Ollama system instruction. The generic visual LangFlow blueprint does **not** independently fetch PostgreSQL context and should not be used to assert source-grounded results without adding a vetted data-retrieval component.

**Note:** no LangFlow/Ollama service was reachable in the project authoring environment, so neither runtime model outputs nor flow import success were asserted. The radar remains independent of LLMs.
