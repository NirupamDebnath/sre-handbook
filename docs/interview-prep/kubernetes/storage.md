# Kubernetes storage

## 1. Storage abstractions

| Resource | Purpose |
|---|---|
| Volume | Storage mounted into a Pod |
| PersistentVolume (PV) | Cluster resource representing provisioned storage |
| PersistentVolumeClaim (PVC) | Namespaced request for storage |
| StorageClass | Defines a class/provisioner and parameters for dynamic provisioning |
| CSI driver | Integrates Kubernetes volume lifecycle with a storage backend |

A PVC expresses a request; a PV represents a matching storage resource. Dynamic provisioning can create a PV in response to a PVC using a StorageClass.

## 2. Binding and provisioning flow

1. A workload references a PVC.
2. Kubernetes matches the claim to an available compatible PV or a provisioner handles dynamic provisioning.
3. Binding records the PV/PVC relationship.
4. When a Pod using the claim is scheduled, the CSI integration may attach and mount the volume according to driver capabilities and topology.
5. The kubelet makes the mounted volume available to the container.

Provisioning, attachment, mounting, and application-level correctness are separate steps. A PVC being Bound does not guarantee that a Pod can mount it or that the application can safely use the data.

## 3. Access modes and reclaim policy

Access modes include:
- ReadWriteOnce (RWO): read-write mount by a single node; it does not universally mean a single Pod.
- ReadOnlyMany (ROX): read-only by many nodes, if supported by the volume/plugin.
- ReadWriteMany (RWX): read-write by many nodes, if supported.
- ReadWriteOncePod (RWOP): read-write by a single Pod, where supported.

Do not assume all storage backends support all modes.

Reclaim policies commonly include:
- Delete: underlying storage is deleted when the PV is released, according to provisioner behavior.
- Retain: underlying asset is kept for manual recovery/reuse.

Choose reclaim policy based on data criticality, retention, and operational recovery procedures.

## 4. StatefulSets and volume claim templates

StatefulSets provide stable Pod identity and can create one PVC per Pod through volumeClaimTemplates. They are useful for databases and clustered systems that require stable identities or per-replica storage.

They do not automatically provide database replication, backup, consistency, or failover. Those are application/data-system responsibilities.

## 5. CSI lifecycle and troubleshooting

CSI drivers implement storage operations such as provisioning, attach/detach, mount/unmount, and expansion depending on driver capabilities.

Useful commands:

```bash
kubectl get pvc,pv
kubectl describe pvc <claim> -n <namespace>
kubectl describe pod <pod> -n <namespace>
kubectl get storageclass
kubectl get volumeattachments
kubectl get events -A --sort-by=.lastTimestamp
```

Investigate:
- PVC Pending: StorageClass, provisioner, topology, quota, backend capacity, permissions.
- FailedAttachVolume: attachment limits, multi-attach constraints, stale attachment, CSI controller logs, cloud API.
- FailedMount: node plugin, filesystem, mount options, secret/config, backend reachability.
- Read/write errors: filesystem state, backend health, capacity, permissions, application behavior.
- Zone mismatch: PV topology and Pod/node scheduling constraints.

## 6. Expansion, snapshots, backup, and recovery

Volume expansion depends on StorageClass and CSI driver capabilities. Filesystem expansion may occur online or require remount/restart depending on filesystem, driver, and environment.

Snapshots are not a complete backup strategy by themselves. A robust strategy defines:
- Application-consistent backup or quiescing.
- Retention and immutability.
- Cross-account/region or off-site copies where required.
- Restore runbooks and regular restore tests.
- RPO and RTO objectives.
- Encryption and access controls.

## 7. Production and interview considerations

- What is the difference between a PVC being Bound and a Pod successfully mounting it?
- Why might a Pod using RWO storage fail to move immediately to another node?
- How do StatefulSets support stable identity, and what do they not provide?
- How would you design backup and restore for a stateful workload?
- How do topology-aware provisioning and scheduling interact?
