# Memory reliability review

Reviewed MYLIN8/myelinated-memory-v1 at ffa2d8f.

The engine indexes text for duplicate lookup, computes strength from elapsed
time and access, and uses query similarity to rank memories. Recall selects
detail levels within a character budget. Refresh consolidates touched records
and can prune the store. MCP keeps one engine alive between calls. Atomic file
replacement protects the previous file, but by itself cannot undo a change
already made to that engine.

## Implementation plan and acceptance tests

1. Reproduce a failed replacement during explicit supersession. Restore records,
   touched IDs and lookup indexes on failure. A later successful call and a
   restart must both exclude the failed write.
2. Reject malformed records and duplicate IDs before rebuilding indexes. Keep
   schema-less legacy lists under the memories key readable. Release ownership
   after failed adoption so a later save cannot overwrite the rejected file.
3. Document recovery and distinguish historical benchmark results from the
   default configuration. Run the offline suites, MCP self-test and compilation.

## Trade-offs

Rollback copies scalar record fields before a file-backed MCP mutation.
This costs O(n) additional transient space on writes. Reads skip the copy.
The engine still assumes a single owner and sequential calls. Direct Python
callers manage their own unsaved edits. Ranking and decay remain unchanged.
A useful follow-up is measuring peak memory and write latency on large stores
before considering incremental persistence.
