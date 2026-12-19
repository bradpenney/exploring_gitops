---
date: "2026-06-08 22:07"
title: "Reading Flux Status: Did My Change Deploy?"
description: "How to tell whether Flux applied a new artifact: which resources to check in order, the kubectl commands, reading Ready conditions, and the common failures."
---

# Reading Flux Status

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [Understanding GitOps](what_is_gitops.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-sync: __Understanding GitOps__ — step 3 of 4

        ---

        ← [Your Flux Workflow](your_flux_workflow.md) · **you are here** · [Flux Resources Explained](flux_resources.md) →

        [Start the deep dive →](what_is_gitops.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

Ten minutes after CI pushes a new artifact, the question is whether it's running. In **development or staging**, where Flux follows a semver range, it should be, without anyone doing anything. **Production** pins one version and moves only when an SRE promotes a new one, so a fresh artifact won't appear there on its own. Either way, what to check is the same: **did Flux reconcile the version it's tracking, and did that succeed?**

Flux reports status on its source (the `OCIRepository`) and on the reconcilers that consume it (`Kustomization`, and `HelmRelease` for Helm charts). The whole chain has to be healthy for a change to be live, and [`kubectl`](https://k8s.bradpenney.io/day_one/kubectl/commands/) reads all of it.

!!! abstract "What You'll Learn"
    - The Flux resources to check and what each one tells you
    - The `kubectl` commands to inspect reconciliation status
    - How to read status conditions and interpret errors
    - The most common failure patterns and what causes them

---

## The Resources to Check

Flux status lives on up to three resources, and they depend on each other in one direction:

<figure markdown>
![The order for reading Flux status. First the OCIRepository: is Flux fetching the artifact? Check with kubectl get ocirepository -n flux-system. Once the artifact is fetched, the Kustomization: are your manifests being applied? Check with kubectl get kustomization -n flux-system. For chart-based apps, the HelmRelease: are your Helm releases reconciling? Check with kubectl get helmrelease in your app's namespace. READY: False upstream explains everything below it.](../images/reading_flux_status/check_order.svg){ width="900" }
<figcaption>Check the source before the reconcilers that depend on it.</figcaption>
</figure>

- **[`OCIRepository`](https://fluxcd.io/flux/components/source/ocirepositories/)**, the source this site uses for everything, shows whether Flux can reach the registry and which artifact version it has fetched. **Check it first.**
- **[`Kustomization`](https://fluxcd.io/flux/components/kustomize/)** shows whether the manifests in that artifact have been applied to the cluster, and whether the resources it waits on are healthy.
- **[`HelmRelease`](https://fluxcd.io/flux/components/helm/)** appears only where a team deploys Helm charts through Flux, and shows whether the chart installed or upgraded.

The platform team decides how these are arranged: one `Kustomization` per application, or one per environment. They can say which ones belong to a given application.

Flux can also watch a Git repository directly, through a `GitRepository` source, and some clusters have one. This site delivers everything as OCI artifacts instead; [Your Flux Workflow](your_flux_workflow.md) explains why.

---

## Checking Status

These commands cover most day-to-day checks. Flux's own resources usually live in the `flux-system` namespace, though a platform team may put an application's `OCIRepository` and `Kustomization` in the application's namespace instead.

Many clusters use role-based access control (RBAC) to limit who can read Flux resources. A `Forbidden` error from the commands below means exactly that, and the platform team can grant read access or say which namespace to look in.

!!! tip "Friendlier Tools Than Raw `kubectl`"
    Everything below uses `kubectl`, because it's always available. Two other tools present the same information more readably:

    - The [`flux` CLI](https://fluxcd.io/flux/cmd/): `flux get kustomizations` and `flux get sources oci` show status, and `flux reconcile` triggers an immediate check where permissions allow.
    - [flux9s](https://flux9s.ca/), a terminal interface in the style of [k9s](https://k9scli.io/) that shows Flux resources live: reconciliation state, YAML, ownership and history ([source](https://github.com/dgunzy/flux9s), open source).

<div class="grid cards" markdown>

-   :material-cube-outline: **OCIRepository Status**

    ---

    **Why it matters:** everything downstream reads from this source. If Flux can't reach the registry, or no version matches what it's told to track, nothing new gets applied.

    ```bash title="Check OCIRepository status"
    kubectl get ocirepository -n flux-system
    # NAME     URL                                         READY   STATUS                                                   AGE
    # my-app   oci://registry.company.com/my-app-config   True    stored artifact for digest 'v2.1.0@sha256:3b9f…'   2d
    ```

    **What to look for:** `READY` is `True`, and the stored version is the one expected (`v2.1.0`). `False` means Flux can't reach the registry or can't find a matching version; `kubectl describe` says which.

-   :material-file-code: **Kustomization Status**

    ---

    **Why it matters:** this shows whether the artifact's manifests have been applied, and whether what they created is healthy.

    ```bash title="Check Kustomization status"
    kubectl get kustomization -n flux-system
    # NAME             AGE   READY   STATUS
    # apps             2d    True    Applied revision: v2.1.0@sha256:3b9f…
    # infrastructure   5d    True    Applied revision: v3.0.1@sha256:c41a…
    ```

    **What to look for:** `READY` is `True` and the `Applied revision` names the version expected (`v2.1.0`). `False` means something failed to apply or failed its health check.

-   :material-package-variant: **HelmRelease Status**

    ---

    **Why it matters:** where an application is deployed as a Helm chart, this shows whether the install or upgrade succeeded.

    ```bash title="Check HelmRelease status"
    kubectl get helmrelease -n my-app
    # NAME     AGE   READY   STATUS
    # my-app   3h    True    Helm upgrade succeeded for release my-app/my-app.v4 with chart my-app@1.4.0
    ```

    **What to look for:** `READY` is `True`. A failed install or upgrade shows `False`, with the reason in `STATUS`.

</div>

---

## Getting More Detail

`kubectl get` shows a summary. When something is `READY: False`, or the full error is needed, `kubectl describe` shows the detail:

```bash title="Describe a Kustomization for details"
kubectl describe kustomization apps -n flux-system
```

The important section is **Conditions** near the bottom of the output.

**When reconciliation succeeded:**

```bash title="Conditions output — healthy"
Conditions:
  Last Transition Time:   2026-06-08T14:30:00Z
  Message:                Applied revision: v2.1.0@sha256:3b9f…
  Reason:                 ReconciliationSucceeded
  Status:                 True
  Type:                   Ready
```

**When reconciliation failed:**

```bash title="Conditions output — error"
Conditions:
  Last Transition Time:   2026-06-08T14:35:00Z
  Message:                Service "my-app" is invalid: spec.ports[0].targetPort:
                          Invalid value: "web": named port not found
  Reason:                 ReconciliationFailed
  Status:                 False
  Type:                   Ready
```

The `Message` field holds the actual error. Here, a Service refers to a named port (`web`) that the Pod's container doesn't declare, a mistake nothing caught until Flux tried to apply it. Running the same validation in CI (`kubectl apply --dry-run=server` against a test cluster, for one) catches this class of error before release.

---

## Common Scenarios

Most status checks end in one of four states, and each has a different next step.

=== ":material-check-circle: Everything Is Healthy"

    **What you see:**

    ```bash title="All resources ready"
    kubectl get ocirepository,kustomization -n flux-system
    # NAME                                                  URL                                         READY   STATUS                                                   AGE
    # ocirepository.source.toolkit.fluxcd.io/my-app   oci://registry.company.com/my-app-config   True    stored artifact for digest 'v2.1.0@sha256:3b9f…'   2d
    #
    # NAME                                                AGE   READY   STATUS
    # kustomization.kustomize.toolkit.fluxcd.io/apps      2d    True    Applied revision: v2.1.0@sha256:3b9f…
    ```

    **What it means:** Flux fetched the artifact and applied the manifests. To confirm the change reached the workload, check the resource itself:

    ```bash title="Verify the Deployment updated"
    kubectl get deployment my-app -n production
    # NAME     READY   UP-TO-DATE   AVAILABLE   AGE
    # my-app   3/3     3            3           14d

    kubectl describe deployment my-app -n production | grep Image
    # Image:  registry.company.com/my-app:v4.7.0   ← image declared by artifact v2.1.0
    ```

=== ":material-clock-outline: Pending — Not Reconciled Yet"

    **What you see:**

    ```bash title="Reconciliation still in progress"
    kubectl get kustomization apps -n flux-system
    # NAME   AGE   READY     STATUS
    # apps   2d    Unknown   Reconciliation in progress
    ```

    **What it means:** `READY: Unknown` means Flux is partway through, applying the artifact or waiting for health checks to pass. If instead `READY` is `True` but the `Applied revision` is still the previous version, Flux hasn't polled the registry since the push; there, the revision is the tell, not `READY`.

    Either way, give it time. Each `OCIRepository` and `Kustomization` sets its own polling interval, commonly between 1 and 10 minutes. Someone with permission can skip the wait with `flux reconcile source oci my-app`. If nothing has changed after two intervals, check the `OCIRepository`: Flux may not be reaching the registry.

=== ":material-alert: Reconciliation Failed"

    **What you see:**

    ```bash title="Kustomization in failed state"
    kubectl get kustomization apps -n flux-system
    # NAME   AGE   READY   STATUS
    # apps   2d    False   kustomize build failed: ...
    ```

    **What to do:**

    ```bash title="Get the full error"
    kubectl describe kustomization apps -n flux-system
    # Look for the Message field in the Conditions section
    ```

    The `Message` field names the problem. Common causes:

    - **YAML syntax error:** a malformed manifest
    - **Missing resource:** a reference to a ConfigMap, Secret or other object that doesn't exist
    - **Invalid field value:** a value Kubernetes rejects (wrong type, invalid name)
    - **Health check failed:** the manifests applied, but a Deployment never became ready (check its Pods)

    The fix goes through the normal path: correct the manifest, merge, release a new version. A cluster that's failing on `v2.1.0` keeps running what it last applied successfully, so nothing is down while the fix goes through.

=== ":material-cube-outline: OCIRepository Not Ready"

    **What you see:**

    ```bash title="OCIRepository not fetching"
    kubectl get ocirepository -n flux-system
    # NAME     URL                                         READY   STATUS                        AGE
    # my-app   oci://registry.company.com/my-app-config   False   failed to fetch artifact: …   2d
    ```

    **What it means:** Flux can't reach the registry, or can't find a version it's allowed to use. Common causes:

    - Registry credentials have expired (the platform team's to fix)
    - No tag matches what Flux tracks (no `v2.x.x` exists yet, perhaps because the CI push failed)
    - A network policy blocks Flux from reaching the registry

    `kubectl describe ocirepository my-app -n flux-system` shows which in its `Message` field. Credentials and network go to the platform team; a failed push is in the CI logs.

---

## Practice Exercises

??? question "Exercise 1: Read the Status"
    You run `kubectl get kustomization -n flux-system` and see:

    ```
    NAME    READY   STATUS                    AGE
    apps    False   Service "api" not found   2d
    ```

    The release yesterday changed the image tag for the `api` Deployment, and also added a route that sends traffic to it. **What's the likely cause, and what's the next step?**

    ??? tip "Solution"
        Something in the artifact refers to a Service named `api` that doesn't exist. An image tag change can't cause that, so look at the rest of the release: here, the new route.

        **Likely causes:**

        - A typo in the Service name the route refers to
        - The Service was renamed or removed in the same release
        - The Service is defined in another `Kustomization` that hasn't applied yet

        **Next steps:**

        1. Run `kubectl describe kustomization apps -n flux-system` for the full message
        2. Diff the release against the previous one: which manifests mention `api`?
        3. Fix the manifest, merge and release a new version

??? question "Exercise 2: Is My Change Live?"
    In staging, which follows a semver range, artifact `v1.6.0` was released 3 minutes ago (up from `v1.5.0`). The check shows:

    ```
    kubectl get kustomization apps -n flux-system
    NAME   AGE   READY   STATUS
    apps   2d    True    Applied revision: v1.5.0@sha256:7d02…
    ```

    **Has the change been applied?**

    ??? tip "Solution"
        **Not yet.** The applied revision is still `v1.5.0`, the version before the release. `READY: True` only says the last apply succeeded.

        Check again after the polling interval. Once the `OCIRepository` fetches `v1.6.0`, the Kustomization applies it and its revision changes to `v1.6.0@sha256:…`.

        If it's still `v1.5.0` after two intervals, check the `OCIRepository`: Flux may not be reaching the registry, or the push may have failed.

??? question "Exercise 3: Where's the Error?"
    `kubectl get kustomization apps -n flux-system` shows `READY: False`. What's the next command, and which part of its output matters?

    ??? tip "Solution"
        ```bash title="Get the full error detail"
        kubectl describe kustomization apps -n flux-system
        ```

        Read the **Conditions** section near the bottom. Its `Message` field holds the actual error: a failed validation, a rejection by the Kubernetes API, a missing resource or a failed health check.

---

## Quick Recap

| Resource | Namespace | What It Tells You |
|----------|-----------|------------------|
| `OCIRepository` | usually `flux-system` | Is Flux fetching the expected artifact version? |
| `Kustomization` | usually `flux-system` | Were the manifests applied, and are they healthy? |
| `HelmRelease` | the application's namespace | Did the chart install or upgrade? |

| Command | When to Use |
|---------|------------|
| `kubectl get ocirepository -n flux-system` | First check: is Flux fetching the artifact? |
| `kubectl get kustomization -n flux-system` | Are manifests being applied from the artifact? |
| `kubectl describe kustomization <name> -n flux-system` | Full error message when READY is False |
| `kubectl get helmrelease -n <namespace>` | For Helm-deployed apps |

---

## What's Next

[Flux Resources Explained](flux_resources.md) describes each of the resource types queried here, which a cluster without Flux doesn't have.

---

## Further Reading

### Official Documentation

- [FluxCD: Troubleshooting Cheatsheet](https://fluxcd.io/flux/cheatsheets/troubleshooting/) — the Flux troubleshooting reference
- [FluxCD: Monitoring](https://fluxcd.io/flux/monitoring/) — metrics, dashboards, and alerts for Flux

### Related Learning

- [Essential kubectl Commands](https://k8s.bradpenney.io/day_one/kubectl/commands/) — `kubectl get` and `kubectl describe` in more depth
- [Your First Deployment](https://k8s.bradpenney.io/day_one/kubectl/first_deploy/) — the manual deployment that GitOps replaces

### Related Articles

- [Flux Resources Explained](flux_resources.md) — what the `OCIRepository`, `Kustomization`, and `HelmRelease` resources you just queried actually are
- [Your Flux Workflow](your_flux_workflow.md) — making changes through GitOps
- [What Is GitOps?](what_is_gitops.md) — the paradigm behind what you just learned
- [Day One Overview](overview.md) — the full Day One learning path
