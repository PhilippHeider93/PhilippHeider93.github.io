---
title: How to ensure AI coding agents cannot spend money or touch a customer account
rank: 10
area: harness
date: 2026-12-14
summary: AI coding agents run tests, scripts and AI calls on my development machine all day. Two risks needed guards in code, not instructions: paid calls that nobody approved, and calls through the account of a customer.
takeaways: An instruction to an agent is a request. A guard in code is a lock. Put the important rules into code. | In development, all AI chat calls go to a local proxy. Any other paid call needs an approved cost estimate first. | A development process can never use the credentials of a customer. Only the two production services can, and they mark themselves at start. | Test the guard itself: a deny rule can block four spellings of a command and miss a fifth.
related: ai-software-factory, tenant-isolation
---

In my factory of [AI coding agents](/posts/ai-software-factory/), many sessions run code on one development machine at the same time. They run tests, start scripts and call AI models. Each of these actions can cost money. Some could reach a customer's resources, if the configuration allowed it.

I first wrote these rules as instructions for the agents. Then I moved them into code, because **an instruction is a request, and a guard in code is a lock.**

## Guard 1: no paid AI call without an approved estimate

In each development process, a guard looks at every outgoing AI call:

- A chat call goes to a local proxy. The proxy uses a flat-rate subscription, so the call costs nothing extra.
- Every other paid call, for example embeddings or document parsing, is refused.
- A refused call can pass only when an allowance is open. I open an allowance only after I approve a cost estimate, and I close it after the job.

The guard runs in every process that is not a production service. A production image does not even contain the proxy.

One incident showed a gap. An allowance was valid for the whole machine. While one session had an open allowance for an approved job, a second session started a test run that was meant to cost nothing. That run used the open allowance too. The cost was small, under two dollars. But it showed that an allowance must belong to one process, and the guard must know which process asks. Until then, each session checks the allowance status before a run that must cost nothing.

## Guard 2: development never uses a customer's account

Some customers bring their own AI accounts. A development process must never use them, not even for a quick test.

So outside production, the guard refuses two actions: reading the credentials of a customer resource, and adding a job for such a resource.

The two production services, the web service and the workers, mark themselves at start. Every other process is development by default. There is one override for maintenance. Only I can use it, and no agent ever sets it.

## Guard 3: the harness around the agents

The agents work in a harness with its own rules:

- A pre-commit hook scans for secrets, runs a structural lint and runs the linter on the changed files.
- A pre-push hook refuses a direct push to the main branch.
- Deny rules block dangerous commands, for example the command that ends processes by name.

Test these rules too. The deny rule for process names blocked four spellings of the command. A different command that finds the processes and ends them one by one did the same thing, and no rule stopped it. A deny rule blocks spellings, not the capability.

## A cost trap in scripted agent calls

One more observation for anyone who scripts AI agents. A scripted call that starts inside a project folder loads the instructions and notes of that project each time. In my case, that cost about ten times as much as the same call from an empty folder. Now scripted calls start in an empty folder and load only what they need.

## Rules in code

AI agents follow instructions most of the time, and that is not enough for money and customer data. Put each important rule into code, make the default the safe direction, and test the guard with the command that nobody thought of.
