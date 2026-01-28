from __future__ import annotations

try:
    import dify_plugin.entities.model.llm as llm

    class LLMResultChunkWithStructuredOutput:  # type: ignore
        pass

    if not hasattr(llm, "LLMResultChunkWithStructuredOutput"):
        llm.LLMResultChunkWithStructuredOutput = LLMResultChunkWithStructuredOutput
except Exception:
    pass
