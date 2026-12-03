# Kubernetes operations and interview revision

This section is a production-oriented Kubernetes revision guide for senior SRE, platform engineering, and technical leadership interviews. It emphasizes how Kubernetes behaves internally, how to operate it safely, and how to reason through incidents.

## Study map

| Chapter | Focus |
|---|---|
| [Architecture and API machinery](architecture.md) | Control plane, API requests, etcd, controllers, reconciliation |
| [Workloads and scheduling](workloads-and-scheduling.md) | Pods, controllers, placement, resources, probes, disruption |
| [Networking](networking.md) | CNI, Services, kube-proxy, DNS, Ingress, Gateway API, policies |
| [Storage](storage.md) | PV/PVC, StorageClasses, CSI, StatefulSets, expansion and recovery |
| [Security](security.md) | Authentication, authorization, admission, Pod security, secrets |
| [Troubleshooting](troubleshooting.md) | Layered diagnosis, commands, common failure patterns |
| [Interview drills](interview-drills.md) | Architecture explanations and production scenarios |

## How to use this material

For each topic, practise answering in three layers:

1. **Concept:** define the resource or component and its responsibility.
2. **Mechanism:** explain the control flow, dependencies, and failure modes.
3. **Operations:** describe how you would validate, troubleshoot, mitigate, and prevent recurrence in production.

For a Senior Principal Engineer discussion, include trade-offs, blast radius, security, operability, and the effect on application teams. Avoid presenting a command sequence without explaining what evidence each command provides.

## Core mental model

Kubernetes is a declarative system built around an API and asynchronous control loops:

- Users and automation submit desired state through the API server.
- The API server authenticates, authorizes, validates, admits, and persists API objects.
- Controllers observe changes and reconcile actual state toward desired state.
- The scheduler assigns unscheduled Pods to nodes.
- Node agents and runtime integrations make the assigned workloads run.
- Networking and storage integrations provide connectivity and durable data paths.

Kubernetes does not execute one global deployment script. Independent components observe state and act asynchronously. This explains eventual convergence, retries, transient intermediate states, and why troubleshooting requires identifying which controller or subsystem owns the failing transition.

## Priority for the Lilly Senior Principal Engineer interview

**Highest priority:** API/control-plane flow, scheduling, networking/CNI, DNS, Services, production troubleshooting, RBAC, and workload lifecycle.

**Role-specific depth:** EKS and AWS VPC CNI, Cilium/eBPF concepts, Gateway API, multi-cluster connectivity, autoscaling, platform security, and safe cluster upgrades.

**Next layer:** CRDs and controller-runtime. These are covered in the platform engineering and Go/operator chapters of the broader handbook; understand the Kubernetes API and reconciliation model here first.

## Reliable references

- [Kubernetes concepts](https://kubernetes.io/docs/concepts/)
- [Kubernetes components](https://kubernetes.io/docs/concepts/overview/components/)
- [Kubernetes API concepts](https://kubernetes.io/docs/reference/using-api/)
- [Kubernetes tasks](https://kubernetes.io/docs/tasks/)
- [Kubernetes troubleshooting](https://kubernetes.io/docs/tasks/debug/)

> Version note: Kubernetes behavior and defaults can change. Validate version-specific details against the documentation for the cluster version being operated.
