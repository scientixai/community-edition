# Participating in Community Edition

Community Edition is open source software licensed under the [Apache License 2.0](LICENSE). Maintainers at Scientix.ai Inc. develop and maintain the project and introduce all changes to the codebase.

## Maintainer-only changes

The project does not accept pull requests from people who are not maintainers. Pull requests from external authors are closed automatically.

Anyone may use, audit, and fork the code under the terms of the Apache License 2.0. See [TRADEMARKS.md](TRADEMARKS.md) before using the project name or marks.

## How to participate

You can participate by:

- Submitting clear bug reports and minimal reproductions.
- Reporting the results of testing on your operating system and Docker environment.
- Providing feedback on the documentation, walkthrough, and design.
- Reporting security vulnerabilities privately, as described in [SECURITY.md](SECURITY.md). Do not open a public issue for a security vulnerability.

To run the stack, read [docs/getting-started.md](docs/getting-started.md). The founding constraints and design decisions are recorded in [docs/decisions.md](docs/decisions.md).

## Issue policy

- Open one issue per bug or topic in [GitHub Issues](https://github.com/scientixai/community-edition/issues).
- Search existing issues before opening a new one. If an issue already describes the same problem, add any new technical information to that issue.
- For a bug, include the version or commit you ran, your operating system and Docker version, the exact commands you ran, what you expected, and what happened. Include the output of `docker compose ps` and the logs of the service that misbehaved.
- Remove secrets and personal data from logs before sharing them.
- Keep comments technical and relevant to the issue.

## Language policy

The following rules apply to documentation, code comments, commit messages, and user interface strings, including diagnostic messages:

- Use American English and proper spelling, grammar, and punctuation.
- Use sentence case for headings, preserving the capitalization of proper names.
- Write dates in ISO 8601 format, for example 2026-12-26.
- Write in a clear, technical tone.

## Scope and conduct

Be decent. Argue with the work, not the person. Assume the other party is trying to get it right. Discussions in project spaces focus on Community Edition and the standards it uses. Maintainers may close or lock anything that stops being about the work.

## Maintainer workflow

1. Create a branch from `main`.
2. Make the change and update the documentation in the same pull request.
3. Run the proof scripts that apply and include their output in the pull request.

### Proof scripts

These run without Docker:

```bash
./scripts/prove-no-secret-shapes.sh              # no secret-shaped values in the tree
./scripts/prove-env-example-compose-parity.sh    # every compose variable is documented
python3 scripts/prove-openapi-routes.py          # OpenAPI matches the real routes
python3 infra/scripts/build-context.py --check   # generated JSON-LD context is current
./scripts/prove-installer-health.sh              # mocked exact broker-health identity acceptance
```

These need a running stack:

```bash
./scripts/prove-lake-ownership.sh                # only the lake service writes to the lake
./infra/scripts/prove-rule7.sh                   # capability is not authority in adaptive
```

If you add an invariant, add the script that proves it.

### Review criteria

- The change does what its description says, and nothing the description does not mention.
- Tests or proof scripts would fail if the change were wrong.
- No secrets, keys, tokens, or personal data in code, configuration, fixtures, or commit history.
- Defaults are safe when nobody reads the documentation.
- Use full IRIs over bare local type strings when querying. Linked data travels with the identifier.

## Sign off commits (DCO)

Community Edition uses the [Developer Certificate of Origin 1.1](https://developercertificate.org/) and no contributor license agreement. Every commit must carry a sign-off line that matches the commit author:

```
Signed-off-by: Your Name <your.email@example.com>
```

Add it with `git commit -s`. DCO sign-off is required by project policy and is checked during maintainer review.

By signing off, you certify the following:

```
Developer Certificate of Origin
Version 1.1

Copyright (C) 2004, 2006 The Linux Foundation and its contributors.

Everyone is permitted to copy and distribute verbatim copies of this
license document, but changing it is not allowed.

Developer's Certificate of Origin 1.1

By making a contribution to this project, I certify that:

(a) The contribution was created in whole or in part by me and I
    have the right to submit it under the open source license
    indicated in the file; or

(b) The contribution is based upon previous work that, to the best
    of my knowledge, is covered under an appropriate open source
    license and I have the right under that license to submit that
    work with modifications, whether created in whole or in part
    by me, under the same open source license (unless I am
    permitted to submit under a different license), as indicated
    in the file; or

(c) The contribution was provided directly to me by some other
    person who certified (a), (b) or (c) and I have not modified
    it.

(d) I understand and agree that this project and the contribution
    are public and that a record of the contribution (including all
    personal information I submit with it, including my sign-off) is
    maintained indefinitely and may be redistributed consistent with
    this project or the open source license(s) involved.
```

## License of contributions

Unless you state otherwise, any contribution you intentionally submit for inclusion is licensed under the [Apache License 2.0](LICENSE), as section 5 of that license describes.
