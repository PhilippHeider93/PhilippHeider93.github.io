---
title: How to ensure one customer never sees the data of another customer
rank: 14
area: security
date: 2026-12-14
summary: In a multi-tenant system, isolation comes from a set of small rules that every request, query and background job must follow. These are the four ways a boundary fails and the rules that I enforce against them.
takeaways: Take the tenant from the authenticated session, never from the request. Make the operator override explicit and audited. | Give every query, job and real-time channel the same tenant rule, in one place, and keep a tenant administrator apart from a platform operator. | Give each tenant its own data key, and prove the key before a rotation. | For each endpoint, test the attack: read data of tenant B with a session of tenant A. Let the build fail when a new endpoint has no guard.
related: audit-trail-reads, stop-buttons-and-background-workers
---

A multi-tenant system keeps the data of many customers in one platform. Each customer is a tenant. The worst failure of such a system is easy to describe: one tenant sees data of another tenant. In a regulated industry, this failure can end a customer relationship.

Isolation cannot be added at the end as one feature. **It comes from small rules, and every request, every query and every background job must follow all of them.** Each rule is simple. The difficulty is that the rules have no exceptions.

!figure[tenant-flow] The tenant comes from the session, one query layer adds the filter, background jobs carry their tenant, and each tenant has its own data key.

## Four ways a tenant boundary fails

Before the rules, here are the failures that they prevent. I use this list as a checklist for each new endpoint, channel and job.

1. **Identity from the wrong source.** The code reads the tenant from a value that the client can change, such as a URL parameter, a body field or a header. Anybody can then name another tenant.
2. **A query without the filter.** One query forgets the tenant condition. Everything else is correct, and this one query returns rows of every tenant.
3. **A door that nobody guards.** A new endpoint ships without an authorization check, or an entry point such as a real-time channel sits outside the normal middleware. A related case is a guard that reads another form of the request than the router does. For example, the guard reads the raw path, and the router matches the decoded one. Then an encoded path can reach a handler that the guard was meant to protect. The guard and the router must read the same form of the request.
4. **Two kinds of administrator treated as one.** A tenant administrator holds every permission inside one tenant. A platform operator works across tenants. If a check lets the first pass where only the second is meant, one customer can change settings that every customer shares.

## Rule 1: the tenant comes from the session

The tenant that a query uses must come from the authenticated session. It must never come from the URL, the request body or a header that the client controls, because a client can change all of these values.

There is one exception. A platform operator sometimes must look at the data of a tenant, for example for support. This override must be explicit, restricted to operators and written to the audit log.

```ts
interface Session {
  userId: string;
  tenantId: string;
  isPlatformOperator: boolean;
}

interface AuditLog {
  record(entry: { action: string; by: string; tenant: string }): void;
}

declare class ForbiddenError extends Error {
  constructor(message: string);
}

// The only function that decides the tenant of a request.
function tenantFor(
  session: Session,
  requested: string | undefined,
  audit: AuditLog,
): string {
  const own = session.tenantId;
  if (requested === undefined || requested === own) return own;

  if (!session.isPlatformOperator) {
    throw new ForbiddenError('Only platform operators can select another tenant');
  }
  audit.record({
    action: 'support_access',
    by: session.userId,
    tenant: requested,
  });
  return requested;
}
```

Every route calls this one function, and the function trusts only the session. No route reads a tenant from its own parameters. This makes the rule easy to review: a search for other sources of a tenant ID must find nothing.

## Rule 2: one door to the data

Every query for tenant data goes through one layer that adds the tenant filter, so a developer cannot forget it. Separate databases or schemas for each tenant make this boundary stronger, because a query without the correct connection then finds no data at all.

The same rule applies to every other entry point. A real-time channel, for example a WebSocket, often skips the middleware that protects normal requests. It needs its own identity check, and a request without an identity must close the connection. It must never fall back to a default tenant.

Each query also carries its own tenant filter. It does not rely on an ownership check that happened earlier in the call path, because that earlier check can change without anybody looking at the query. An automated check searches for queries that omit the filter.

## Rule 3: background jobs carry their tenant

A job in a queue has no session. So the job carries its tenant ID in the job data, written at the moment of the request, and the worker uses only that ID. A job must never find its tenant through a lookup in other data, because that data can be wrong or can change.

## Rule 4: each tenant has its own data key

A data key that belongs to the tenant encrypts the secrets and files of that tenant. A master key encrypts each data key. The name of this pattern is envelope encryption.

The pattern has two advantages. A data key of one tenant cannot decrypt data of another tenant. And a key rotation can work on one tenant at a time.

A rotation also has a risk. If the system encrypts the data again with a key from the wrong context, the data can become unreadable for ever. So before each rotation, my tools prove that the data key opens the data of its own tenant. If the proof fails, the rotation stops before it changes anything.

Per-tenant keys protect the stored data. They do not protect against a defect in the running application, which can read the data of every tenant that it serves. That is why rules 1 to 3 stay necessary.

## Rule 5: write down the answers that security reviews ask for

Banks and health insurers ask the same questions first:

- Who holds the master key?
- Where is the data stored?
- Which subprocessors see it, for example AI providers, and how long do they keep it?

Write the answers down once and keep them current, so that a security review does not start from zero.

## Rule 6: test the attack, not only the feature

A normal test shows that tenant A can read its own data, which proves nothing about isolation. So I add the opposite test: a session of tenant A asks for a record of tenant B.

The test passes only when the answer is "not found". For a single record, "not found" is better than "forbidden", because "forbidden" confirms that the record exists.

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

Two more checks guard the doors. First, the build fails when somebody adds a tenant-facing endpoint without an authorization guard. The check tests behaviour: a request without a session must be refused. Second, the list of known exceptions to that check may only get shorter. A new entry fails the build.

### Keeping the two administrator roles apart

The fourth failure needs its own rule in the code. The sketch shows the idea with illustrative names. A tenant-wide grant never satisfies a route that is meant for platform operators only.

```ts
type Grant =
  | { kind: 'everythingInOwnTenant' }
  | { kind: 'named'; permission: string }
  | { kind: 'platformOperator' };

function allows(grants: Grant[], needed: string, platformOnly: boolean): boolean {
  if (grants.some((g) => g.kind === 'platformOperator')) return true;
  if (platformOnly) return false; // a tenant-wide grant never reaches platform routes
  return grants.some(
    (g) =>
      g.kind === 'everythingInOwnTenant' ||
      (g.kind === 'named' && g.permission === needed),
  );
}
```

The cost of these tests is a second test tenant in every test setup. That cost is small compared with the failure that the tests prevent.

## What this does not show

Many multi-tenant platforms keep all tenants in one shared database, with a tenant identifier on every record. Isolation then rests on application rules and tests. A separate database for each customer is a stronger boundary. It costs more to run, and it moves the risk to the provisioning of many databases. The rules above matter in both designs, and most in the shared one.

Tests show that I found no hole where I looked. They do not show that none exists. This post reports no external test result, and I do not describe the details of my controls here. A control that I describe in a blog post is also one that an attacker can read.

## How to apply this in your own team

A regulated IT department can turn the failures above into a short review.

1. **List every way that a request enters your system.** Include web routes, real-time channels, queue jobs, scheduled reports and file exports. Each needs the tenant rule.
2. **Find the one function that decides the tenant.** If there are several, merge them before you add new features.
3. **Separate the roles.** The administrator of one customer and the operator of the platform are different roles. A test must prove that the first cannot do what only the second may do.
4. **Add the attack test to the definition of done** for each endpoint, and a build check for guards that are missing.
5. **Record each operator access** in an audit log that the operator cannot edit.
6. **Keep the answers to the questions of Rule 5 in one document** that your customers and your own security officer both read.

These steps need no new tool. They need a list, an owner and a test for each entry.

## One rule for every entry point

Keep each rule in one place, make every entry point use it, and test each entry point from the wrong side.
