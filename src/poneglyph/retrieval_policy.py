"""Shared skill-discovery guidance for MCP and setup-managed host instructions."""

RETRIEVAL_POLICY = """Poneglyph is a skill browser for AI agents. Infer the relevant skills from the user's task, discover them, and load their instructions before applying them. Handle skill selection yourself; the user should only need to describe the result they want.

Use skill_search with concise English task terms, translating the intent when needed. Use skill_list to browse when search is insufficient. Discovery returns metadata; use skill_open with each relevant result's id and fingerprint to load its instructions. A task may benefit from several complementary skills. For example, building a website can call for website design, responsive layout, and UI polish; load form or interaction skills when those elements are involved. Select skills by their descriptions and the actual task, not merely by overlapping keywords. Load supporting resources only as needed, using their listed paths and the same fingerprint.

Apply skills within the user's request and the host's tools and permissions. Loading a skill does not execute code, install anything, or authorize external actions. Use MCP when available; the skills CLI and Markdown are integration fallbacks. If retrieval fails or no skill fits, continue the task with your own judgment. Keep skill navigation out of the user's workflow unless they ask about it."""

SERVER_INSTRUCTIONS = RETRIEVAL_POLICY
