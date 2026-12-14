---
title: How to ensure one customer never sees the data of another customer
rank: 14
area: security
date: 2026-12-14
summary: In a multi-tenant system, isolation comes from a set of small rules that every request, query and background job must follow. These are the rules that I enforce.
takeaways: Take the tenant from the authenticated session, never from the request. Make the operator override explicit and audited. | Give every query, job and real-time channel the same tenant rule, in one place. | Give each tenant its own data key, and prove the key before a rotation. | For each endpoint, test the attack: read data of tenant B with a session of tenant A.
related: audit-trail-reads, stop-buttons-and-background-workers
---

A multi-tenant system keeps the data of many customers in one platform. Each customer is a tenant. The worst failure of such a system is easy to describe: one tenant sees data of another tenant. In a regulated industry, this failure can end a customer relationship.

Isolation cannot be added at the end as one feature. **It comes from small rules, and every request, every query and every background job must follow all of them.** Each rule is simple. The difficulty is that the rules have no exceptions.

!figure[tenant-flow] The tenant comes from the session, one query layer adds the filter, background jobs carry their tenant, and each tenant has its own data key.

## Rule 1: the tenant comes from the session

The tenant that a query uses must come from the authenticated session. It must never come from the URL, the request body or a header that the client controls, because a client can change all of these values.

There is one exception. A platform operator sometimes must look at the data of a tenant, for example for support. This override must be explicit, restricted to operators and written to the audit log.

```ts
interface Session {
  userId: string;
  tenantId: string;
  isPlatformOperator: boolean;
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

The cost of these tests is a second test tenant in every test setup. That cost is small compared with the failure that the tests prevent.

## One rule for every entry point

Keep each rule in one place, make every entry point use it, and test each entry point from the wrong side.
