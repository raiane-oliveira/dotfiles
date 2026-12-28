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

# Method Extraction

- **Avoid excessive method creation.** Extract a private method only when it eliminates actual duplication, isolates a business rule with a descriptive name, or separates a code segment that hinders the readability of the main method.
- Do not create methods that merely forward a call or exist solely to wrap another operation (such as spans, transactions, logging, or `try/catch` blocks). Keep the logic within the public method.
  - Incorrect: An `execute()` method that only performs `tracer.trace(definition, () -> retry(waveId, input))`, with the entire workflow contained within `retry()`.
  - Correct: The workflow defined directly within `execute()`, with `tracer.trace(...)` wrapping only the specific segments being monitored.
- Before extracting a method that has only one caller, consider keeping the code inline to maintain readability.

@RTK.md
