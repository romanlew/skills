# Designing a test worth keeping

## Make the expectation independent

Start from an acceptance example, a known output or an independently derived invariant. Avoid reproducing the production calculation, generating a "golden" result with the code under test or asserting against the fixture alone. Inspect the result a caller receives. Compare exact identities or ordering when the contract requires them.

For a rule that changes above a threshold, test the threshold itself and the nearest meaningful values on both sides. Pair a negative assertion with a positive control. A filter that returns nothing will exclude every unwanted item. Include a matching item that must survive.

## Keep the cause visible

- Use the real code between the caller and the behavior under test. Avoid assertions on private helpers, incidental call order or an unrelated side channel.
- Substitute an external dependency only when its real behavior is outside the claim. Ground the substitute in a documented contract, representative recorded response or separate contract test. Keep data synthetic or sanitized.
- Control time, randomness and shared resources. Use isolated fixtures and explicit synchronization instead of arbitrary sleeps. Report intermittent outcomes with conditions and counts. A passing retry alone cannot establish reliability.
- Check errors at the level callers rely on. Match exact text only when wording is part of the contract.

## Challenge the test

Imagine removing a required effect, duplicating it or changing a comparison at the boundary. Would the assertion fail? Then imagine extracting a helper or changing the internal data structure. Would it still pass?

For important logic, try a deliberate fault in a disposable copy if authorized. Run the same tests against the correct and faulty versions and confirm why they differ. Keep such experiments out of the working implementation. A surviving fault may identify missing coverage or an equivalent change. Investigate before adding a test.
