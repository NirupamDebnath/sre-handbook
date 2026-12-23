# Incident command, RCA and postmortems

## First actions in a major incident

1. Declare severity from customer impact, not alarm count.
2. Assign Incident Commander (IC), Operations Lead, Communications Lead and scribe as needed.
3. Establish one incident channel and live timeline.
4. State known impact, unknowns, mitigation and next update time.
5. Freeze risky changes if they may worsen the event.
6. Delegate investigation threads with explicit hypotheses.
7. Prefer reversible mitigations and preserve evidence.

```mermaid
flowchart TD
  DETECT[Alert / report] --> TRIAGE[Assess user impact and severity]
  TRIAGE --> IC[Assign roles and channel]
  IC --> MIT[Mitigate / contain]
  MIT --> VALID[Validate customer recovery]
  VALID -->|not recovered| HYP[Parallel hypothesis-driven investigation]
  HYP --> MIT
  VALID -->|recovered| COMMS[Communicate resolution]
  COMMS --> REVIEW[Blameless postmortem]
  REVIEW --> ACTION[Owned corrective actions]
  ACTION --> VERIFY[Track effectiveness]
```

## RCA: explain conditions, not a scapegoat

Include triggering event and timeline, customer impact, technical mechanism and contributing conditions, why detection/safeguards/recovery were insufficient, what made actions reasonable at the time, immediate/short-term/systemic actions, owners and verification.

Avoid "human error" as a root cause. Ask why the system allowed one action or failure to produce the outcome.

## Corrective action quality

Weak: "Be more careful", "add monitoring", "increase capacity".

Strong: add a bounded rollout gate based on the SLI; enforce tested capacity policy; add dependency timeout and retry budget; alert on customer-impacting burn; rehearse restore; add a policy test to CI.

Every action needs owner, due date, priority, risk reduced and verification evidence. Close only after the control is deployed and shown effective.

## Communication template

- **Impact:** who/what is affected and since when.
- **Status:** investigating, mitigated, monitoring or resolved.
- **Action:** what is being done.
- **Risk:** known unknowns and possible data impact.
- **Next update:** explicit time.

A Lead SRE keeps response structured, prevents conflicting work, escalates business decisions, communicates clearly and converts incident learning into engineering work.
