# Documentation publication recovery

The first synthesis publication stopped at `git diff --cached --check`, before
commit or push. HEAD remained4286d86a32707f80cbea4164468d57cb226d9712. The only
reported whitespace errors were GitHub-generated trailing spaces in the exact
preserved MINRES push stderr. Altering those logs would break byte custody.

The continuation therefore checks authored Markdown/Python/JSON with the same
whitespace rule and preserves raw TXT logs unchanged. It verifies the known
uncommitted state, original reference map and exact file identities, then makes
one commit/push. This is not a scientific rerun or an uncertain-launch retry.
