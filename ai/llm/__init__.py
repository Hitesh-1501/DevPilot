"""LLM abstraction layer.

Every AI agent talks to language models exclusively through this
module, never to a provider SDK directly. That indirection is what
lets DevPilot swap models (Gemini, OpenAI, Claude, local models) or
add failover between them without touching agent code — matching the
"LLM Abstraction Layer" in the AI architecture.
"""
