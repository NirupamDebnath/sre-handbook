# Lead SRE interview preparation

This track is tailored to senior/lead SRE interviews: architecture ownership, production troubleshooting, reliability strategy, automation, and technical leadership. Read the pages in order; answer questions aloud and draw diagrams from memory.

## Recommended study sequence

1. [Lead SRE interview roadmap](lead-sre-roadmap.md)
2. [SRE operating model](sre-operating-model.md)
3. [Production EKS reference architecture](architecture/eks-reference-architecture.md)
4. [Distributed systems and resilience](architecture/distributed-systems-resilience.md)
5. [Observability architecture](architecture/observability-architecture.md)
6. [Delivery and infrastructure automation](delivery-and-iac.md)
7. [Git and GitHub commands and troubleshooting](git-github-commands-and-troubleshooting.md)
7. [Incident command and postmortems](incident-command-and-postmortems.md)
8. [Linux, networking and performance](linux-networking-performance.md)
9. [Python and SRE automation](python-sre-automation.md)
10. [Lead-level system design and interview drills](lead-sre-system-design.md)

## Architecture diagrams

Production EKS, observability and digital-commerce architecture use static SVG diagrams for full-page legibility. Smaller process flows remain Mermaid so they stay readable inline and easy to edit.

## Existing topic banks

- [Kubernetes fundamentals](kubernetes.md)
- [Kubernetes architecture deep dives](kubernetes/architecture.md)
- [EKS production incidents and upgrades](eks-production-scenarios.md)
- [AWS and EKS question bank](aws.md)
- [Observability question bank](observability.md)
- [Linux question bank](linux.md)
- [Python coding exercises](python-coding.md)
- [Scenario-based questions](scenario-based.md)
- [Leadership questions](behavioral-and-leadership.md)

## How to study each page

For each topic, practice a 2–4 minute explanation:
1. Context and objective: business service, user impact, SLO and constraints.
2. Architecture or mechanism: explain the control/data path; draw it.
3. Failure modes: what breaks, how it is detected and blast radius.
4. Mitigation and trade-offs: safe, reversible action first; discuss cost/security/complexity.
5. Validation and prevention: prove recovery and convert lessons into engineering work.

Do not memorize vendor feature lists. Demonstrate sound reasoning, state assumptions, distinguish symptoms from root causes, and be precise about what you personally owned.

**Role-specific positioning:** The role emphasizes hands-on technical leadership across AWS, Kubernetes, Linux, Python/Go/Bash, IaC, CI/CD, observability, incident response, SLOs and executive communication. Connect technology decisions to customer impact, delivery speed, risk and operational cost.

Use sanitized examples. Do not disclose confidential systems, customer data, internal architecture, credentials or incident details.
