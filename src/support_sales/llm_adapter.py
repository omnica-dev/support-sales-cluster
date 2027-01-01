"""Pluggable LLM adapter interface — ROADMAP, NOT LIVE.

No API key is read, no network call is made, and no model is invoked by this
package. The deterministic local engine in orchestrator.py is the only
reasoning path. A future adapter would implement this interface, sit behind
the Claims Critic, and still require human approval for outbound drafts.
"""


class LLMNotLiveError(RuntimeError):
    pass


class LLMAdapter:
    """Interface a future live adapter must implement."""

    name = "none"
    live = False

    def generate(self, prompt: str) -> str:  # pragma: no cover - interface
        raise NotImplementedError


class OfflineAdapter(LLMAdapter):
    """The shipped adapter: refuses, honestly."""

    name = "offline-deterministic"
    live = False

    def generate(self, prompt: str) -> str:
        raise LLMNotLiveError(
            "No live LLM is connected (roadmap). The deterministic local "
            "engine answers from the knowledge base instead."
        )
