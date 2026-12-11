---
name: python-code-review
description: Review Python source code for errors, style, security, and performance issues
argument-hint: "[file or directory]"
allowed-tools:
  - read
  - grep
  - glob
  - exec
triggers:
  - user
  - model
---

# Python Code Review Skill

Review Python source code for the following categories of issues:

1. **Syntax errors** — invalid syntax, unparseable code, incorrect use of language constructs.
2. **Logical errors** — incorrect conditions, off-by-one errors, wrong operators, broken control flow, unreachable code, incorrect return values.
3. **Exception handling** — bare `except`, overly broad exception types, swallowed exceptions, missing error handling at the right boundaries, resources not released on failure.
4. **PEP 8 compliance** — naming conventions, indentation, line length, import ordering, whitespace, and general style per PEP 8.
5. **Code duplication** — repeated blocks that should be extracted into shared functions, constants, or abstractions.
6. **Security vulnerabilities** — hardcoded secrets/credentials, SQL/command injection, unsafe deserialization (`pickle`, `yaml.load`, `eval`/`exec`), path traversal, weak crypto, missing input validation, sensitive data in logs.
7. **Performance issues** — unnecessary work in loops, quadratic patterns, repeated I/O, unbounded growth of in-memory structures, missing indexes/batching, blocking calls where async is expected.

## How to review

- Read the target files fully before judging; check surrounding context, imports, and callers so findings are accurate.
- You may use `exec` to run read-only checks (e.g. `python -m py_compile`, a linter, or the test suite) to confirm suspected issues — never use it to modify files.
- Do not report style nits on generated code, vendored code, or files the user excluded.
- Order findings by severity, not by file order.

## Output format

For every issue found, provide:

- **Issue description** — what the problem is and why it matters
- **Severity** — one of `Critical`, `High`, `Medium`, `Low`, `Info`
- **File and line number** — exact location (use `<ref_snippet>` tags where helpful)
- **Recommended correction** — how to fix it
- **Suggested code changes** — a concrete code snippet or diff showing the fix

End with a short summary table of issue counts by severity.

## Important

**Do not modify any code unless the user explicitly requests it.** Present findings and suggested changes only — wait for the user to ask for the changes to be applied.
