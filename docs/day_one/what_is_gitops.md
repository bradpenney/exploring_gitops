---
date: "2026-06-08 22:07"
title: "What Is GitOps? The Paradigm Explained for Developers"
description: "GitOps from first principles: the problems it solves, how a cluster reconciles toward a released artifact, the four OpenGitOps principles, and where Flux fits."
---

# What Is GitOps?

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [Understanding GitOps](what_is_gitops.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-sync: __Understanding GitOps__ — step 1 of 4

        ---

        ← *(first step)* · **you are here** · [Your Flux Workflow](your_flux_workflow.md) →

        [Start the deep dive →](what_is_gitops.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

Joining a team that uses GitOps usually means deployments work differently overnight: someone mentions Flux, `kubectl apply` stops being the way changes reach the cluster, and the reasons often go unexplained. This article covers those reasons, which the rest of Day One builds on.

!!! info "What You'll Learn"
    - What GitOps is, and what it doesn't cover
    - The problem GitOps solves
    - How the GitOps reconciliation loop works
    - Where [FluxCD](https://fluxcd.io/flux/) fits in the picture
    - What changes for you as someone who deploys applications

---

## The Problem GitOps Solves

Before GitOps, deploying to [Kubernetes](https://k8s.bradpenney.io/day_one/what_is_kubernetes/) looked something like this:

```bash title="The Pre-GitOps Way"
kubectl apply -f deployment.yaml
kubectl set image deployment/my-app my-app=my-registry/my-app:v2.1.0
helm upgrade my-release ./chart --set image.tag=v2.1.0
```

These commands work, but they leave the record of what's running in the cluster alone. **The cluster knows what's running; nothing outside it does.** Four problems follow:

<div class="grid cards two-col" markdown>

-   :material-sync-alert: **Drift**

    ---

    Someone ran `kubectl edit` to fix an incident at 2 AM. The change worked, so it stayed. Six months later, nobody knows why that setting differs from the files in Git. The cluster has *drifted* from what anyone intended.

    **GitOps: the cluster is continuously reconciled back to its declared state, so drift in anything declared is undone.**

-   :material-history: **No Audit Trail**

    ---

    Who deployed version 3.2.1, and when? What changed since 3.2.0? With [`kubectl apply`](https://k8s.bradpenney.io/day_one/kubectl/first_deploy/), that information lives in cluster events, which expire after an hour by default, or in someone's shell history.

    **GitOps: every change is a Git commit. The full history is there, with author, timestamp, and diff.**

-   :material-undo: **Hard Rollbacks**

    ---

    Something broke, and the last working state has to come back. With manual deploys, that means finding the right image tag and the right commands, and hoping nothing else changed.

    **GitOps: every release is a versioned, tested artifact. Roll back by pinning the last known-good version; there's nothing to reconstruct.**

-   :material-lock-alert: **Inconsistent Environments**

    ---

    Production got a hotfix that never made it back to staging. Staging has a config value that production doesn't. You're debugging a staging issue that can't reproduce in production, or vice versa.

    **GitOps: each environment runs a specific artifact version, and the same version is promoted forward. No environment carries a change the others can't see.**

</div>

---

## The GitOps Approach

GitOps rests on one idea: **the cluster's desired state is declared in version control, and the cluster continuously brings itself into line with it.**

In the setup this site teaches, that happens in three steps. The desired state, as Kubernetes manifests, is written and reviewed in Git. A release packages it into a versioned artifact, an OCI (Open Container Initiative) artifact stored in a container registry beside the images. And the cluster continuously *reconciles* toward that artifact: it compares what's running with what the artifact declares and corrects the difference. To run something different, change Git and release a new version. If someone changes the cluster directly, reconciliation reverses it.

First, a change becomes a versioned artifact:

<figure markdown>
![A merged pull request to main becomes a GitHub Release tagged v1.2.3, which triggers CI to build the artifact and push it to the registry, beside v1.2.1 and v1.2.2, each tag pushed once. Every release is a new version: a released tag is never pushed again.](../images/what_is_gitops/release_pipeline.svg){ width="900" }
<figcaption>A release, not a merge, produces the version the cluster will run.</figcaption>
</figure>

Tags in a registry can technically be overwritten, so "a released tag is never pushed again" is a rule the pipeline keeps, and many registries can enforce it. Flux also records each version with its digest, a hash of the exact contents (`v1.2.3@sha256:…`), so what ran is known precisely either way.

Then, inside the cluster, Flux reconciles toward that artifact, continuously:

<figure markdown>
![Inside the Kubernetes cluster, Flux polls the registry and detects the new version, v1.2.3: the cluster pulls, nothing pushes in. Then, every interval, it runs the reconcile loop: compare the desired state the artifact declares with the actual state running, find any drift, and correct it by applying the difference.](../images/what_is_gitops/reconcile_loop.svg){ width="900" }
<figcaption>Flux reaches out from inside the cluster and keeps correcting drift.</figcaption>
</figure>

No step runs [`kubectl apply`](https://k8s.bradpenney.io/day_one/kubectl/first_deploy/) by hand. The cluster pulls its own desired state, as a versioned artifact, and applies it continuously.

The figures simplify one thing: **development and staging** can follow each new version automatically, but **production is pinned** to one tested version and moved forward by a deliberate promotion. [Your Flux Workflow](your_flux_workflow.md) shows how that works.

---

## The Four Principles of GitOps

GitOps is defined by principles rather than by a tool. The [OpenGitOps project](https://opengitops.dev/), part of the Cloud Native Computing Foundation (CNCF), defines four:

=== "Declarative"

    The desired state is declared, not scripted. Instead of "run these five commands to deploy", it's "here is the YAML describing what should exist". Kubernetes is already declarative; GitOps extends that to the delivery process.

    **What this means for you:** the Kubernetes manifests and Kustomize overlays are the source of truth, not the commands used to apply them.

=== "Versioned and Immutable"

    Every change is a commit in Git, and every release is an artifact with a semantic version (semver: `major.minor.patch`), such as `registry/my-app-config:v1.2.3`. Git records *who changed what, and when*; the artifact records *exactly what was deployed*, identified by its digest. A branch can't do that: `main` today isn't `main` last week, but `v1.2.3@sha256:…` is the same bytes for good.

    **What this means for you:** the authorship trail is `git log`, and the exact version that ran is the artifact version. That's what gets pinned, audited and rolled back to.

=== "Pulled Automatically"

    A software agent inside the cluster *pulls* the desired state from its source, the artifact registry, and applies it. Nothing outside pushes changes into the cluster.

    **This is the main mental shift:** no one deploys *to* the cluster; the cluster fetches its own desired state. One consequence is that no pipeline needs credentials to the cluster.

=== "Continuously Reconciled"

    The agent doesn't apply the state once and stop. It keeps comparing what's running with the declared state and corrects drift: if someone changes a declared setting by hand, the agent changes it back.

    **What this means for you:** the cluster reflects the released artifact, and manual changes to anything it declares don't last.

---

## Where FluxCD Fits In

[FluxCD](https://fluxcd.io/flux/) is an agent that implements these principles for Kubernetes. It runs inside the cluster as a set of controllers, watches sources (OCI artifact registries, Git repositories, Helm chart repositories), and continuously reconciles the cluster toward the declared state.

!!! info "FluxCD and Argo CD"
    Flux and [Argo CD](https://argo-cd.readthedocs.io/en/stable/) are the two widely used GitOps tools for Kubernetes. Both are graduated CNCF projects implementing the same principles. This site covers Flux only, because Flux is what I run and know in depth; with Argo CD, Day One's concepts still apply, though the resources, commands and workflow differ.

<figure markdown>
![Flux runs in your cluster as a set of controllers. The Source Controller watches OCI registries, Git repositories and Helm registries. The Kustomize Controller applies Kubernetes manifests. The Helm Controller manages Helm releases. The optional Image Reflector and Image Automation Controllers find new image tags in a registry and update them in Git. The Notification Controller reports to Slack, GitHub status and webhooks.](../images/what_is_gitops/flux_controllers.svg){ width="900" }
<figcaption>Each controller has one job.</figcaption>
</figure>

Flux is composed of several controllers, each responsible for a specific part of the GitOps pipeline:

- **[Source Controller](https://fluxcd.io/flux/components/source/)** — watches OCI artifact registries, Git repositories, and Helm registries for changes
- **[Kustomize Controller](https://fluxcd.io/flux/components/kustomize/)** — applies Kubernetes YAML (via Kustomize overlays or plain manifests)
- **[Helm Controller](https://fluxcd.io/flux/components/helm/)** — manages Helm releases declaratively
- **[Image Reflector and Image Automation Controllers](https://fluxcd.io/flux/components/image/)** — optional: one scans a registry for new image tags, the other writes the newest matching tag into Git. This site's workflow has a person choose the image version instead (see [Your Flux Workflow](your_flux_workflow.md)), but many teams use them for development environments.
- **[Notification Controller](https://fluxcd.io/flux/components/notification/)** — sends deployment events to chat tools, Git commit statuses and webhooks, and receives webhooks that trigger an immediate check

Day One doesn't need all of these. What matters is that Flux runs *inside* the cluster, polls its sources, and does the applying.

---

## What Changes for You

For anyone who has deployed to Kubernetes by hand, the practical shift looks like this:

| Before GitOps | With GitOps (FluxCD) |
|--------------|----------------------|
| [`kubectl apply -f deployment.yaml`](https://k8s.bradpenney.io/day_one/kubectl/first_deploy/) | Commit the manifests to Git, open a pull request (PR), merge, release |
| `kubectl set image deployment/...` | Change the image tag in the config repository; the release produces a new artifact, which Flux deploys once it's promoted |
| "Did that deploy?" → check `kubectl rollout status` | "Did that deploy?" → [check Flux reconciliation status](reading_flux_status.md) |
| Rollback: `kubectl rollout undo` | SRE pins the artifact version; or revert your commit and let CI rebuild |

!!! info "Who's Who: SRE vs Platform Team"
    Three roles appear throughout Day One, as this site's workflow divides them. The **platform team** builds and runs the GitOps platform: installing Flux, and setting up sources, registries and credentials. The **SRE** (site reliability engineer) owns production: deployment, rollback, incidents and on-call. The **developer** writes the code, authors the deployment manifests, and publishes new versions. Publishing a version and *promoting* it to production are separate permissions: the developer publishes, an SRE promotes. [Your Flux Workflow](your_flux_workflow.md) covers that split.

The habits change; the Kubernetes underneath doesn't. Pods still run, Deployments still manage ReplicaSets, Services still route traffic. GitOps changes how the desired state reaches the cluster, not what Kubernetes does with it.

!!! warning "Manual Changes Don't Last"
    In a Flux-managed cluster, [`kubectl apply`](https://k8s.bradpenney.io/day_one/kubectl/first_deploy/) and `kubectl edit` still work, but Flux undoes changes to anything the artifact declares at its next reconciliation, which runs on an interval (often 5 to 10 minutes). A change meant to last has to go through Git and a release.

    Two kinds of change survive, which is worth knowing when debugging. A setting the artifact doesn't declare (say, a label added by hand) is left alone, because Flux corrects only the fields it manages. And an object created by hand stays, because Flux deletes only objects it created itself.

---

## Practice Exercises

??? question "Exercise 1: Spot the GitOps Violation"
    Review the following scenario and identify what violates GitOps principles:

    *An incident occurs at 2 AM. The on-call SRE connects to the cluster and runs `kubectl edit configmap app-config` to point the app at a backup payments API. The incident resolves, and the SRE goes back to sleep. At the next reconciliation, Flux reverts the ConfigMap to its declared state, and the incident returns.*

    What went wrong, and what should the SRE have done instead?

    ??? tip "Solution"
        **What went wrong:** the SRE changed the cluster directly, outside Git. Flux reverted it at the next reconciliation, which is what it's meant to do.

        **What should have happened:**

        1. Suspend reconciliation for that Kustomization (`flux suspend kustomization app`), so Flux leaves the fix in place
        2. Apply the emergency fix to the cluster (the fix itself was right)
        3. Commit the same change to Git straight away and get it merged
        4. Release it, producing a new artifact version that contains the fix
        5. Resume reconciliation (`flux resume kustomization app`); the cluster now reconciles to an artifact that includes the fix

        Emergency changes by hand ("break glass") are acceptable during an incident, but they last only until the next reconciliation, which is why this fix vanished overnight. Suspending reconciliation keeps it in place while the real fix goes through commit, release and a new artifact. Leaving the Kustomization suspended is its own risk, because nothing else deploys while it is, so resuming belongs on the incident checklist.

??? question "Exercise 2: Identify the Source of Truth"
    The artifact Flux reconciles against, `my-app-config:v2.9.0`, declares the image `my-app:v4.6.0`. But the running Pods show `my-app:v4.7.0`.

    What should you expect to happen next, and what does this state tell you about the cluster?

    ??? tip "Solution"
        **What to expect:** at its next reconciliation, Flux sets the Deployment's image back to `my-app:v4.6.0`, as the `v2.9.0` artifact declares, and the Pods roll back to it. That's GitOps working as intended.

        **What it tells you:** someone changed the running cluster outside the artifact, so it has drifted. Either someone ran `kubectl set image` or `kubectl edit`, or a pipeline deployed straight to the cluster instead of releasing an artifact.

        (The two version numbers are separate tracks: `my-app` is the application image, `my-app-config` the artifact of manifests that names which image to run.) If `v4.7.0` is wanted, it has to be declared: change the image tag in the config repository and release a new artifact, say `my-app-config:v2.10.0`.

---

## Quick Recap

| Concept | What It Means |
|---------|--------------|
| **GitOps** | Desired state is declared in Git; the cluster continuously reconciles toward the released artifact built from it |
| **Declarative** | You describe *what* you want, not *how* to get there |
| **Versioned artifact** | A semver-tagged package of the manifests, identified exactly by its digest: what the cluster reconciles against |
| **Reconciliation** | Flux continuously compares and corrects cluster state toward its declared state |
| **Pull-based** | The cluster pulls its desired state from the registry — you don't push to the cluster |
| **FluxCD** | The controller that implements GitOps for Kubernetes |
| **Manual change** | Still works, but Flux reverts changes to declared fields at the next reconciliation |

---

## What's Next

[Your Flux Workflow](your_flux_workflow.md) follows a change from pull request to running application, step by step.

---

## Further Reading

### Official Documentation

- [OpenGitOps Principles](https://opengitops.dev/) — the vendor-neutral definition of GitOps
- [FluxCD Documentation](https://fluxcd.io/flux/) — the official Flux documentation

### The Alternative

- [Argo CD Documentation](https://argo-cd.readthedocs.io/en/stable/) — the other widely used GitOps tool: the same principles, a different architecture, with a built-in web interface

### Related Learning

- [What Is Kubernetes?](https://k8s.bradpenney.io/day_one/what_is_kubernetes/) — the place to start for anyone new to Kubernetes
- [Essential kubectl Commands](https://k8s.bradpenney.io/day_one/kubectl/commands/) — The `kubectl get`, `kubectl describe`, and `kubectl apply` commands referenced in this article

### Related Articles

- [Day One Overview](overview.md) — what to expect from the Day One section
