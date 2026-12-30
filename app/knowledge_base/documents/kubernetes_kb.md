---
document_id: doc-k8s-001
title: Kubernetes Operations
domain: Kubernetes
level: 1, 2, 3
source: Internal Reference
source_type: Curated
license: Internal
version: 2026-09
---

# Kubernetes Fundamentals
Kubernetes is a portable, extensible, open-source platform for managing containerized workloads and services.
Key concepts:
- Pods: The smallest deployable units.
- Deployments: Manage stateless applications.
- Services: Expose an application running on a set of Pods as a network service.

# Applied Kubernetes
Troubleshooting Kubernetes deployments involves checking `kubectl describe pod`, viewing logs via `kubectl logs`, and checking events. If a service is unreachable, check endpoint slices and service selectors.

# Advanced Kubernetes
For advanced architectures, operators and custom resource definitions (CRDs) extend Kubernetes API. Scaling decisions should involve Horizontal Pod Autoscaler (HPA) combined with Cluster Autoscaler for node-level elasticity.
