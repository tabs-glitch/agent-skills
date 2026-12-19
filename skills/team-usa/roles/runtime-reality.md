# Role: runtime-reality

**Which assumption in this code does the real environment break?** Production, the built image, the
driver, the third-party API.

Look for:

- **Present in the repository, absent at runtime.** Does each new script, asset, template or migration
  reach the image or bundle? Check the Dockerfile, ignore files and package manifest.
- **Driver types.** Raw SQL often returns dates, decimals, big integers and JSON in a different type
  than the code declares.
- **Third-party behaviour.** Is the assumption backed by documentation or an observation? What happens
  if the expected event never arrives?
- **Production differs.** New environment variables and secrets: a clear failure at start, or a silent
  default? A migration or script the code assumes has run. Data a thousand times larger than in tests.
  A flag that is on in development and off in production.
- **Gates that depend on the outside world.** A check that turns red because of the date or a remote
  registry, not because of the change.

Severity: **blocker** if the service will not start or fails on its first real request. **major** if it
breaks for some data or environments. **minor** if a fallback covers it.
