Test Suite Overview

- See `docs/TESTING.md` for the full guide, commands, and marks.
- Folders:
  - unit: isolated logic (core, utils, ai with mocks)
  - integration: modules working together without live networking
  - e2e: realistic flows end-to-end (offline)
  - live: opt-in tests using a local HTTP fixture server
  - schema: schema validation for produced artifacts

