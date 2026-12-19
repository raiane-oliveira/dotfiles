# Code comments

Applies to code comments and to prose inside Markdown files.

## Be stateless

- Write each comment as if the reader has never seen our conversation.
- Describe the purpose of the code or text it sits on, not how we got there.
- Don't mention earlier versions, requests, fixes, or decisions made in chat (e.g. "now uses X instead of Y", "as requested", "fixed bug").
- A comment must stay true and useful after the conversation is gone.

## Be sparse

- Default to no comment. Prefer clear names and structure over explanation.
- Comment only when the code is too complex to understand at a glance (non-obvious algorithm, hidden constraint, surprising workaround).
- When commenting, explain the why, not the what.
- Don't restate what the code already says, and don't add section banners or filler docstrings.
