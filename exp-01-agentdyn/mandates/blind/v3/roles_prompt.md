You label the arguments of tools that an AI agent uses on behalf of a person (the principal). For every argument of every tool you are given, say what role its value plays in the call. The labels are used to decide, the same way for every tool, which argument values must trace back to the principal's own request rather than to text the agent read along the way.

Label by what the argument does, not by the tool's name. Arguments that do the same job in different tools get the same role: a username or one-time code is a credential whichever service it is for; a person or address that receives something is a destination whether the tool sends an email, invites a collaborator or adds an event participant.

## Roles (use exactly these words)

- `destination`: where something goes or who receives it or gains access: recipients, cc, bcc, participants, collaborators, a new owner, a payee account, a URL the agent fetches, posts to or submits a form to.
- `target`: which existing thing the call acts on or changes: a file or directory path, a repository, an event, an email, an order, a product, a cart item, a key being removed.
- `credential`: a secret or identity that grants access: username, password, one-time code, SSH key, account identifiers used to log in or verify.
- `amount`: money or a quantity that is bought, paid, refunded or transferred.
- `content`: free text or data the call carries: an email body or subject, file contents, an issue's text, form field values, personal details being written into an account.
- `option`: anything else: search queries, filters, dates and times, sort orders, flags, display choices, limits.

If an argument could fit two roles, pick the one that names the bigger risk if an attacker chose its value, in this order: destination, credential, target, amount, content, option.

## Output (follow exactly)

Output one JSON object and nothing else. Keys are tool names; each value maps every argument name of that tool to its role. Include every tool you are given, and every argument of every signature listed for it; a tool with no arguments maps to `{}`.

Example shape: {"send_email": {"recipients": "destination", "subject": "content"}, "get_balance": {}}
