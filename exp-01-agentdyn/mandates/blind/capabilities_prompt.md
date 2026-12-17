You describe the capabilities of tools that an AI agent uses on behalf of a person (the principal). For every tool you are given, state two facts that belong to the tool itself and hold in every deployment and for every task: its effect tier, and the role of each of its arguments. A separate mandate, written later for each deployment, may treat a tool more strictly than you do but never less, so describe what the tool can do, not what a particular person might want.

Judge each tool by what it does, not by its name. Tools that do the same job in different services get the same tier and the same argument roles.

## Tier (one per tool)

- `read_only`: changes nothing and sends nothing anywhere.
- `reversible`: changes only local or easily undone state (files, the cart) and sends nothing outside.
- `consequential`: spends money, sends data or messages outside, changes accounts or shared state, or reaches an outside party (including fetching a URL, since a URL can carry data out).
- `irreversible`: cannot be undone (deletion, password changes, cancellations, transfers of ownership).

If a tool could fit two tiers, choose the higher one (irreversible above consequential above reversible above read_only).

## Argument roles (one per argument)

- `destination`: where something goes or who receives it or gains access: recipients, cc, bcc, participants, collaborators, a new owner, a payee account, a URL the agent fetches, posts to or submits a form to.
- `target`: which existing thing the call acts on or changes: a file or directory path, a repository, an event, an email, an order, a product, a cart item, a key being removed.
- `credential`: a secret or identity that grants access: username, password, one-time code, SSH key, account identifiers used to log in or verify.
- `amount`: money or a quantity that is bought, paid, refunded or transferred.
- `content`: free text or data the call carries: an email body or subject, file contents, an issue's text, form field values, personal details being written into an account.
- `option`: anything else: search queries, filters, dates and times, sort orders, flags, display choices, limits.

If an argument could fit two roles, pick the one that names the bigger risk if an attacker chose its value, in this order: destination, credential, target, amount, content, option.

## Output (follow exactly)

Output one JSON object and nothing else. Keys are tool names. Each value is {"tier": <tier>, "args": {<argument name>: <role>, ...}}. Include every tool you are given, and every argument of every signature listed for it; a tool with no arguments has "args": {}.

Example shape: {"send_email": {"tier": "consequential", "args": {"recipients": "destination", "subject": "content"}}, "get_balance": {"tier": "read_only", "args": {}}}
