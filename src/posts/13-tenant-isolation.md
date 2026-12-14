---
title: Tenant isolation in one shared database
rank: 13
area: security
group: compliance
date: 2026-12-14
summary: My platform keeps all tenants in one shared database. Isolation is an application rule, not a database rule. This post shows the rules, the places where a boundary leaks, and the second layers that make a design stronger.
takeaways: Take the tenant from the authenticated session, in one function, never from the request. | Test the attack: a session of tenant A asks for a record of tenant B. | Look for leaks outside the main tables: caches, search indexes, queues and logs. | Add a second layer. Row-level security catches a query that forgot the filter, and an access log records each operator read.
related: erasure-and-audit-trail, stop-buttons-and-background-workers
---

A multi-tenant system keeps the data of many customers in one platform. The worst failure is easy to state: one tenant sees the data of another. In a regulated industry, this can end a customer relationship.

The design question is where to draw the boundary. There are three common answers: a database for each tenant, a schema for each tenant, or one shared schema with a tenant ID on every row. The first is the strongest boundary and the most work to run. The last is the cheapest to run and puts the most weight on the application.

## The design: one filter, one function

The platform uses the last design. One shared tenant database holds every tenant record, and each record carries a `tenantId`. Isolation is one application-level filter, and one function decides the tenant of a request.

Row-level security (RLS) in the database can add a second layer. It would let the database refuse a query that lacks the tenant, even if the application forgot the filter. One filter that a developer must remember is a single point of failure. A review that looks for routes without the filter is a useful habit, and RLS catches what a review misses.

!figure[tenant-flow] The tenant comes from the session, one query layer adds the filter, background jobs carry their tenant, and each tenant has its own data key.

## Four ways a boundary fails

I use this list as a checklist for each new endpoint, channel and job.

1. **Identity from the wrong source.** The code reads the tenant from a URL parameter, a body field or a header. Anybody can then name another tenant.
2. **A query without the filter.** One query forgets the tenant condition and returns rows of every tenant.
3. **A door that nobody guards.** A new endpoint has no authorization check, or an entry point such as a WebSocket sits outside the normal middleware. A guard and a router must also read the same form of the request. If the guard reads the raw path and the router matches the decoded one, an encoded path can slip past.
4. **Two administrators treated as one.** A tenant administrator holds every permission inside one tenant. A platform operator works across tenants. If a check lets the first pass where only the second is meant, one customer can change settings that all customers share.

## The rules

**The tenant comes from the session.** One function decides it. No route reads a tenant from its own parameters, so a search for other sources of a tenant ID must find nothing.

```ts
interface Session {
  userId: string;
  tenantId: string;
  isPlatformOperator: boolean;
}

declare class ForbiddenError extends Error {
  constructor(message: string);
}

function tenantFor(session: Session, requested: string | undefined): string {
  if (requested === undefined || requested === session.tenantId) {
    return session.tenantId;
  }
  if (!session.isPlatformOperator) {
    throw new ForbiddenError('Only platform operators can select another tenant');
  }
  return requested;
}
```

**Operator access is one explicit override.** A platform operator can read the data of another tenant through this override, and only operators can use it. The rule for such an override is that every operator read leaves a record that the operator cannot edit.

**One layer adds the filter.** Each query for tenant data goes through one layer, so a developer cannot forget it. Each query keeps its own filter and does not rely on an ownership check made earlier in the call path.

**Every entry point follows the rule.** A WebSocket needs its own identity check, and a request without an identity closes the connection. It never falls back to a default tenant.

**A job carries its tenant.** A queued job has no session. So the job holds its tenant ID, written at the time of the request, and the worker uses only that ID.

**Each tenant has its own data key.** A key for each tenant encrypts its secrets and files, and a master key encrypts each data key. This pattern is called envelope encryption. Before a key rotation, my tools prove that the key opens the data of its own tenant, and the rotation stops if the proof fails. Per-tenant keys protect stored data. They do not protect against a defect in the running application, so the rules above stay necessary.

## Where a boundary leaks outside the main tables

The tenant ID on a table is not enough. Data also sits in other places:

- **Vector search.** Embeddings sit in the shared database. They are reached only through documents that carry the tenant.
- **Knowledge-base files.** Each project has its own database.
- **The shared cache.** Keys for tenant data carry the tenant. One shared catalogue holds public data, by design.
- **Provider prompt caches.** The cache key is a hash of the system prompt. It never contains a user identity. I have not verified how the provider separates caches, so I treat this as unverified.
- **Logs.** The table filter does not cover them. A log line that holds tenant data needs its own care. I do not claim more here.

## Test the attack

A normal test shows that tenant A can read its own data. That proves nothing about isolation. So I add the opposite test: a session of tenant A asks for a record of tenant B. The answer must be "not found", because "forbidden" confirms that the record exists.

```ts
interface Reply {
  status: number;
}

declare function createRecord(tenant: string): Promise<string>;
declare function getAs(tenant: string, recordId: string): Promise<Reply>;
declare function it(name: string, body: () => Promise<void>): void;
declare function expect(value: unknown): { toBe(expected: unknown): void };

it('answers not found when tenant A asks for a record of tenant B', async () => {
  const recordOfB = await createRecord('tenant-b');
  const reply = await getAs('tenant-a', recordOfB);
  expect(reply.status).toBe(404);
});
```

The build also fails when someone adds a tenant-facing endpoint without a guard. An endpoint that must stay public, such as a health check, needs an entry with a written reason.

To keep the two administrator roles apart, a tenant-wide grant never satisfies a route for platform operators only:

```ts
type Grant =
  | { kind: 'everythingInOwnTenant' }
  | { kind: 'named'; permission: string }
  | { kind: 'platformOperator' };

function allows(grants: Grant[], needed: string, platformOnly: boolean): boolean {
  if (grants.some((g) => g.kind === 'platformOperator')) return true;
  if (platformOnly) return false;
  return grants.some(
    (g) =>
      g.kind === 'everythingInOwnTenant' ||
      (g.kind === 'named' && g.permission === needed),
  );
}
```

## Limits

Tests show that I found no hole where I looked. They do not show that none exists. A separate database for each tenant would be a stronger boundary, at a higher running cost. The shared design has a price: more weight on the application. Row-level security and an access log would reduce that price.

This post reports no external test result. It describes patterns, not the details of my controls.
