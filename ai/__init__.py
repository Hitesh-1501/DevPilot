"""DevPilot AI engine — the multi-agent system from the AI architecture.

Deliberately has no dependency on `backend/`: agents, prompts, and the
LLM abstraction layer here work with plain data handed to them by
whatever calls them (today, backend services) so this package could in
principle run standalone or be tested without a database or web
framework in the loop.
"""
