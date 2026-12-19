---
date: "2026-06-08 22:07"
title: "Flux Custom Resources Explained: OCIRepository & More"
description: "The Flux resources developers meet in a cluster: OCIRepository and Kustomization field by field, including pinning, signatures and pruning, plus HelmRelease."
---

# Flux Resources: What You'll See in the Cluster

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [Understanding GitOps](what_is_gitops.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-sync: __Understanding GitOps__ — step 4 of 4

        ---

        ← [Reading Flux Status](reading_flux_status.md) · **you are here** · *(last step)* →

        [Start the deep dive →](what_is_gitops.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

A Flux-managed cluster has resource types that a plain Kubernetes installation doesn't: [`kubectl get`](https://k8s.bradpenney.io/day_one/kubectl/commands/) lists `OCIRepository` and `Kustomization` objects beside the usual Deployments. They're Flux's *custom resources*, types Flux adds to the Kubernetes API, and each one declares something Flux should keep doing.

!!! abstract "What You'll Learn"
    - The two kinds of Flux resource: sources and reconcilers
    - What an `OCIRepository` and a `Kustomization` contain, field by field
    - The fields that protect production: pinning, credentials, signature checks, pruning
    - Where `HelmRelease` and `GitRepository` fit

---

## Sources and Reconcilers

Every Flux resource is one of two kinds:

<div class="grid cards two-col" markdown>

-   :material-download: **Sources**

    ---

    A source tells Flux *where* to fetch content. It watches an external location (a registry, a Git repository, a storage bucket) and makes the latest permitted content available to reconcilers.

    **Source types:** `OCIRepository`, `GitRepository`, `HelmRepository`, `Bucket`

-   :material-sync: **Reconcilers**

    ---

    A reconciler tells Flux *what to do* with a source's content. It applies that content to the cluster and keeps correcting drift.

    **Reconciler types:** `Kustomization`, `HelmRelease`

</div>

The chain is always the same: **a source fetches, a reconciler applies.**

---

## OCIRepository

An `OCIRepository` is a Flux source that watches a container registry ([Harbor](https://goharbor.io/), Amazon ECR, [JFrog Artifactory](https://jfrog.com/artifactory/) and others) for new versions of an OCI artifact. On this site, it's the source for every deployment.

Developers often write these; they live in the config repo. Writing one isn't the restricted part. Deploying it to production is, and that's the SRE's permission. Here's one for a development environment:

```yaml title="An OCIRepository for Development (you write it; an SRE deploys it)" linenums="1"
apiVersion: source.toolkit.fluxcd.io/v1
kind: OCIRepository
metadata:
  name: my-app
  namespace: flux-system
spec:
  interval: 5m  # (1)!
  url: oci://registry.company.com/my-app-config  # (2)!
  ref:
    semver: ">=1.2.0"  # (3)!
```

1.  How often Flux checks the registry for new tags.
2.  The artifact repository Flux watches.
3.  A semver *range*: Flux takes the newest version that matches.

When CI pushes `registry/my-app-config:v1.2.3`, what happens next depends on how the `OCIRepository` names its version:

- **A semver range** (such as `>=1.2.0`): Flux finds the new tag, picks the newest match and hands it to whatever reconciler refers to this source. New versions arrive **automatically**, which suits development and staging.
- **An exact tag** (such as `v1.2.3`): Flux fetches that version only, and ignores anything newer until someone changes the pin.

**Production is pinned.** A newly pushed artifact waits in the registry, available but not deployed, until an SRE moves the pin; a range would let production follow whatever was pushed last. Production's `OCIRepository` usually carries two more fields, which the platform team supplies:

```yaml title="A Production OCIRepository" linenums="1"
apiVersion: source.toolkit.fluxcd.io/v1
kind: OCIRepository
metadata:
  name: my-app
  namespace: flux-system
spec:
  interval: 5m
  url: oci://registry.company.com/my-app-config
  ref:
    tag: v1.2.3  # (1)!
  secretRef:
    name: registry-credentials  # (2)!
  verify:
    provider: cosign  # (3)!
    matchOIDCIdentity:
      - issuer: "^https://token.actions.githubusercontent.com$"
        subject: "^https://github.com/company/my-app-config/.*$"
```

1.  The exact version production runs. Moving it is the SRE's promotion.
2.  A Kubernetes Secret holding read-only credentials for the registry. The platform team creates it (on this site, from a secret manager through External Secrets Operator); the manifest only names it.
3.  Flux checks the artifact's [cosign](https://docs.sigstore.dev/cosign/signing/overview/) signature before using it, and refuses an artifact that isn't signed by the named identity: here, a GitHub Actions workflow in the config repo. An artifact pushed by anyone else, even with valid registry credentials, never gets applied.

The status shows the version Flux has fetched, with its digest:

```bash title="Check OCIRepository status"
kubectl get ocirepository -n flux-system
# NAME     URL                                         READY   STATUS                                                   AGE
# my-app   oci://registry.company.com/my-app-config   True    stored artifact for digest 'v1.2.3@sha256:3b9f…'   2d
```

```bash title="Get full detail"
kubectl describe ocirepository my-app -n flux-system
```

Its `Conditions` section shows when the state last changed, and, if `READY` is `False`, why in the `Message` field. A failed signature check shows up there too.

---

## Kustomization

A `Kustomization` is a Flux reconciler that takes the manifests from a source, usually an `OCIRepository`, and applies them to the cluster. On each interval it compares the cluster with the manifests and corrects any difference. (The name overlaps with the `kustomization.yaml` file of the Kustomize tool, which Flux runs on the manifests; the Flux resource is a different thing.)

A platform team typically has one `Kustomization` per application per environment. As with the source, the developer may write it and the SRE deploys it:

```yaml title="A Kustomization (you write it; an SRE deploys it)" linenums="1"
apiVersion: kustomize.toolkit.fluxcd.io/v1
kind: Kustomization
metadata:
  name: my-app
  namespace: flux-system
spec:
  interval: 10m  # (1)!
  sourceRef:
    kind: OCIRepository  # (2)!
    name: my-app
  path: ./deploy/production  # (3)!
  targetNamespace: my-app  # (4)!
  serviceAccountName: my-app-deployer  # (5)!
  prune: true  # (6)!
  wait: true  # (7)!
  timeout: 5m
  dependsOn:
    - name: platform-crds  # (8)!
```

1.  How often Flux compares the cluster with the manifests.
2.  Where the manifests come from: the `OCIRepository` above.
3.  Which directory inside the artifact to apply.
4.  The namespace the application's objects are created in.
5.  The service account Flux acts as when applying, with permissions limited to the `my-app` namespace. Without it, Flux applies with its own cluster-wide permissions, so a mistaken or malicious manifest could change anything. Platform teams that host several teams set this on every `Kustomization`.
6.  Delete objects that Flux created earlier and that are no longer in the artifact. See the warning below.
7.  Count the apply as successful only once every object it applied is ready (Deployments rolled out, Jobs finished), waiting up to `timeout`. A release whose Pods never start shows `READY: False` instead of a misleading `True`.
8.  Apply nothing until the `platform-crds` Kustomization is ready. A manifest can only use a custom resource type after its definition exists, so definitions are applied first.

!!! warning "With `prune: true`, Removing a Manifest Deletes the Object"
    Pruning is what keeps the cluster an exact copy of the artifact, and this site runs with it on. The consequence: deleting a file from the config repo and releasing deletes that object from the cluster. That's usually the intent, but a removed PersistentVolumeClaim takes its stored data with it, and a renamed Deployment is deleted and recreated. Read the release diff for removed files as carefully as for changed ones, and mark objects that must never be deleted with the annotation `kustomize.toolkit.fluxcd.io/prune: disabled`.

```bash title="Check Kustomization status"
kubectl get kustomization -n flux-system
# NAME             AGE   READY   STATUS
# my-app           2d    True    Applied revision: v1.2.3@sha256:3b9f…
# infrastructure   5d    True    Applied revision: v3.0.1@sha256:c41a…
```

```bash title="Get full detail when READY is False"
kubectl describe kustomization my-app -n flux-system
```

The `Message` field in `Conditions` holds the error: usually a validation failure, a missing object, an invalid value, or a health check that timed out.

---

## HelmRelease

Some clusters deploy applications as [Helm](https://k8s.bradpenney.io/day_one/helm/commands/) charts, packages of templated manifests. A `HelmRelease` is the Flux reconciler for those: it declares the chart, its version and its values, and Flux keeps the installed release matching that declaration. This site packages manifests with Kustomize instead, because the artifact then contains exactly what will be applied, with no templates to render; a `HelmRelease` is mostly met where a team already ships a chart.

A minimal one looks like this:

```yaml title="A HelmRelease (you write it; an SRE deploys it)" linenums="1"
apiVersion: helm.toolkit.fluxcd.io/v2
kind: HelmRelease
metadata:
  name: my-app
  namespace: my-app
spec:
  interval: 10m
  chartRef:
    kind: OCIRepository  # (1)!
    name: my-app
  values:  # (2)!
    replicaCount: 3
```

1.  The chart, delivered as an OCI artifact through an `OCIRepository`.
2.  The settings that would otherwise go in a `values.yaml` file.

```bash title="Check HelmRelease status"
kubectl get helmrelease -n my-app
# NAME     AGE   READY   STATUS
# my-app   3h    True    Helm upgrade succeeded for release my-app/my-app.v4 with chart my-app@1.4.0
```

Common failures are a chart version that can't be found, values the chart rejects, and a Helm hook (a job the chart runs during install or upgrade) that fails.

---

## GitRepository

A `GitRepository` is a source that watches a branch or tag of a Git repository directly. Some clusters use one, often the one that holds Flux's own configuration. This site delivers applications and infrastructure as versioned OCI artifacts instead; [Your Flux Workflow](your_flux_workflow.md) gives the reasons.

---

## The Full Picture

For a typical application, the resources connect like this:

<figure markdown>
![Three Flux resources. The OCIRepository, the source, polls the enterprise registry for new semver tags. When an artifact is available, a Kustomization applies its manifests to the cluster; a HelmRelease does the same when the app ships as a chart.](../images/flux_resources/full_picture.svg){ width="900" }
<figcaption>One source feeds every reconciler that references it.</figcaption>
</figure>

---

## Quick Recap

| Resource | Type | What It Does |
|----------|------|-------------|
| `OCIRepository` | Source | Fetches a pinned version (production) or the newest in a range (development) from a registry |
| `Kustomization` | Reconciler | Applies a source's manifests, and prunes what was removed |
| `HelmRelease` | Reconciler | Installs and upgrades a Helm chart declaratively |
| `spec.verify` | Field | Refuses artifacts not signed by the expected identity |
| `serviceAccountName` | Field | Limits what Flux may change when applying |
| `prune: true` | Field | Removing a manifest deletes the object |

| Command | What You'll Learn |
|---------|------------------|
| `kubectl get ocirepository -n flux-system` | Is Flux fetching the artifact? |
| `kubectl get kustomization -n flux-system` | Were the manifests applied? |
| `kubectl get helmrelease -n <namespace>` | Did the Helm release succeed? |
| `kubectl describe <resource> <name> -n <namespace>` | Why is something `READY: False`? |

---

## What's Next

[Deploying Platform Services with Flux and OCI Artifacts](../essentials/deploying_the_edge_stack.md) shows these resources from the platform side, delivering a real ingress and certificate stack.

---

## Further Reading

### Official Documentation

- [FluxCD: OCIRepository](https://fluxcd.io/flux/components/source/ocirepositories/) — full spec and authentication options
- [FluxCD: Kustomization](https://fluxcd.io/flux/components/kustomize/) — reconciler configuration reference
- [FluxCD: HelmRelease](https://fluxcd.io/flux/components/helm/) — Helm release management with Flux
- [FluxCD: Verifying OCI Artifacts](https://fluxcd.io/flux/components/source/ocirepositories/#verification) — the `spec.verify` options
- [FluxCD: Multi-Tenancy Lockdown](https://fluxcd.io/flux/installation/configuration/multitenancy/) — enforcing `serviceAccountName` cluster-wide

### Related Learning

- [Essential kubectl Commands](https://k8s.bradpenney.io/day_one/kubectl/commands/) — the `get` and `describe` commands used throughout this article
- [Helm Commands](https://k8s.bradpenney.io/day_one/helm/commands/) — Helm basics, for reading a `HelmRelease`

### Related Articles

- [Reading Flux Status](reading_flux_status.md) — using these resources to verify your deployment
- [Your Flux Workflow](your_flux_workflow.md) — how changes flow from your code to these resources
- [What Is GitOps?](what_is_gitops.md) — the paradigm behind all of this
- [Day One Overview](overview.md) — the full Day One learning path
