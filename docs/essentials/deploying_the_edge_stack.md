---
date: "2026-07-09 12:00"
title: "Deploy Traefik & cert-manager with Flux OCI Artifacts"
description: "Deliver Traefik, cert-manager and external-dns as a signed, versioned OCI artifact that Flux applies in dependency order, pinned per cluster, never by hand."
---

# Deploying Platform Services with Flux and OCI Artifacts

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a pathway:</span> [Put Your Kubernetes App on the Internet](https://bradpenney.io/pathways/cluster-to-internet){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-server-network: __Put Your Kubernetes App on the Internet__ — step 12 of 13

        ---

        ← [Pointing Your Domain at the Cluster with external-dns](https://k8s.bradpenney.io/efficiency/networking/external_dns/) · **you are here** · *Hardening the Public Edge (coming soon)* →

        [Start the pathway →](https://bradpenney.io/pathways/cluster-to-internet)

    </div>
<!-- PATHWAY_ROADMAP:END -->

!!! tip "Prerequisites"
    This article assumes a cluster already running Flux, and the delivery model from [Day One](../day_one/overview.md): [what GitOps is](../day_one/what_is_gitops.md) and [why everything here ships as OCI artifacts](../day_one/your_flux_workflow.md).

An edge stack is the set of services that put applications on the internet: here, [Traefik and its Gateway](https://k8s.bradpenney.io/efficiency/networking/gateway_api/) for routing, [cert-manager](https://k8s.bradpenney.io/efficiency/networking/cert_manager/) for TLS certificates, and [external-dns](https://k8s.bradpenney.io/efficiency/networking/external_dns/) for DNS records. Once their manifests are written, the remaining question is how they reach the cluster, and `kubectl apply -k` is the tempting answer.

How the stack is delivered decides what kind of platform it is. Applied by hand, the cluster holds state that exists only because someone once ran the right commands in the right order. Delivered as this article shows, the cluster is a *consequence* of one rule: **if it isn't in the artifact, it doesn't exist**. Everything that is in the artifact exists on every cluster that subscribes to it, with a version number. The sections below apply that rule to one question each.

!!! abstract "What You'll Learn"
    - **The delivery chain**: config repo, CI, a signed and versioned OCI artifact, Flux reconciliation, with no hands in the middle
    - **How to lay out the platform config repo**, and why the artifact must be self-contained
    - **The cluster-side resources**: a pinned, signature-checked `OCIRepository`, and two `Kustomization`s applied in dependency order
    - **What happens to manual changes**, and why Flux undoing a hotfix is the intended behavior
    - **How promotion works**: publishing a version and deploying it are separate, deliberate acts

---

<figure markdown>
![The edge stack's path. Where people work: the config repo holds platform/controllers (Traefik, cert-manager and external-dns) and issuers, with pull requests, reviews and history; on a release tag, CI runs flux push artifact and cosign sign into an OCI registry, where platform-config:v1.4.2 is a versioned tag pushed once. Where the cluster pulls: an OCIRepository pinned to v1.4.2, with its signature checked, feeds two Flux Kustomizations, the controllers first and then the issuers, with prune and health checks, which produces the running edge stack, exactly what the artifact declares. No one runs kubectl apply: the only way in is a reviewed change and a new version.](../images/deploying_the_edge_stack/pipeline.svg){ width="900" }
<figcaption>Review happens in Git; the cluster only ever sees a pinned, released artifact.</figcaption>
</figure>

---

## The Rule, and the Chain That Enforces It

[Day One](../day_one/what_is_gitops.md) covered the model: the cluster continuously reconciles itself to a declared state, and [that state travels as an OCI artifact](../day_one/your_flux_workflow.md), a versioned bundle in a container registry rather than a Git branch a controller polls. This article is the platform engineer's side: building that artifact and the resources that consume it.

The chain has four links, and people work in only the first:

1. **The config repo**, where manifests live, change by pull request (PR) and keep their history.
2. **CI packages a release into an OCI artifact** and signs it, producing `platform-config:v1.4.2` in the registry.
3. **An `OCIRepository`** in the cluster points at that artifact, pinned to a version, and checks the signature.
4. **`Kustomization`s** apply what's inside, in dependency order, on an interval, and remove what's no longer there.

Nothing in the chain is a command someone runs; every link is a declaration that something reconciles. That's the standard I run, because state created by typing can't be reviewed, versioned, rolled back or rebuilt.

## The Config Repo: What Goes in the Artifact

Each platform service gets a directory, and the top level splits into two parts that Flux applies in order: the controllers with their custom resource definitions (CRDs) first, then the configuration that depends on them.

```text title="platform-config repository layout"
platform/
├── controllers/
│   ├── kustomization.yaml        # composes the three services below
│   ├── traefik/
│   │   ├── kustomization.yaml    # the directory from the Gateway API article
│   │   ├── gateway-api-crds.yaml # vendored (see below)
│   │   ├── rbac.yaml
│   │   ├── deployment.yaml
│   │   ├── service.yaml
│   │   └── gatewayclass.yaml
│   ├── cert-manager/
│   │   ├── kustomization.yaml
│   │   ├── cert-manager-crds.yaml
│   │   └── cert-manager.yaml     # vendored upstream manifests, version-pinned
│   │                             # (--enable-gateway-api added to the controller Deployment)
│   └── external-dns/
│       ├── kustomization.yaml
│       ├── rbac.yaml
│       └── deployment.yaml       # the flags: sources, provider, txt-owner-id, policy
└── issuers/
    ├── kustomization.yaml
    └── cluster-issuers.yaml      # needs cert-manager running, so applied second
```

```yaml title="platform/controllers/kustomization.yaml" linenums="1"
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
  - traefik  # (1)!
  - cert-manager
  - external-dns
```

1. Each service keeps its own `kustomization.yaml` (the Kustomize file, not the Flux resource of the same name), so each can be reviewed and versioned on its own, and later split into its own Flux `Kustomization` if it needs one.

The split exists because of the `ClusterIssuer`s. Applying one requires more than its CRD: cert-manager runs a validating webhook that checks every cert-manager object, and until that webhook's Pod is ready, the API server rejects the issuers. Flux applies the CRDs in a single `Kustomization` before the objects that use them, but it can't make a webhook ready sooner. A second `Kustomization` that waits for the first solves it, as the cluster-side section shows.

Two more decisions in the layout carry the rule:

- **Everything upstream is vendored.** The Gateway API CRDs and cert-manager's manifests are copied into the repo at a pinned version, never fetched from the internet at build or deploy time. The artifact is then **self-contained**: it deploys the same way with or without internet access from the cluster, this year or next. Upgrading a dependency is a PR that changes vendored files, so it's visible, reviewable and revertible.
- **No secrets in the artifact.** The Cloudflare token external-dns needs and the ACME (Automatic Certificate Management Environment) account key that cert-manager uses never go in it. Secrets reach the cluster through their own channel (External Secrets Operator, syncing from a secret manager); the artifact refers to Secrets by *name*, so it stays safe to store, copy and audit.

## Packaging: A Version Number for Your Platform

Cutting a release (tagging `v1.4.2` in the config repo) triggers CI, which packages and signs the artifact in two steps of the pipeline definition:

```bash title="The packaging step (run by CI on a release tag)" linenums="1"
DIGEST_REF=$(flux push artifact \
  "oci://registry.example.com/platform/platform-config:${RELEASE_TAG}" \
  --path=./platform \
  --source="${CI_REPOSITORY_URL}" \
  --revision="${RELEASE_TAG}@sha1:${CI_COMMIT_SHA}" \
  --output=json | jq -r '.repository + "@" + .digest')  # (1)!
cosign sign --yes "${DIGEST_REF}"  # (2)!
```

1. Pushes the `platform/` directory as an artifact tagged with the release version, with its source repository and commit recorded as metadata, so every cluster can say exactly where its configuration came from. The JSON output gives the digest, the hash that identifies these exact bytes.
2. Signs the artifact by digest with [cosign](https://docs.sigstore.dev/cosign/signing/overview/). In CI this is "keyless" signing: the CI system's identity token is the credential, so there's no signing key to store or leak.

The registry should refuse to overwrite an existing tag (Harbor, Amazon ECR and most others can enforce this), so `v1.4.2` names the same bytes today, next month and during the incident review. That tag is the unit everything else works with: a **number** to pin, promote, diff and roll back to.

## The Cluster Side: Two Small Resources

The cluster subscribes with the resources [Flux Resources Explained](../day_one/flux_resources.md) taught developers to read, written here from the platform side:

```yaml title="platform-sync.yaml" linenums="1"
apiVersion: source.toolkit.fluxcd.io/v1
kind: OCIRepository
metadata:
  name: platform-config
  namespace: flux-system
spec:
  interval: 5m
  url: oci://registry.example.com/platform/platform-config
  ref:
    tag: v1.4.2  # (1)!
  secretRef:
    name: registry-credentials  # (2)!
  verify:
    provider: cosign  # (3)!
    matchOIDCIdentity:
      - issuer: "^https://token.actions.githubusercontent.com$"
        subject: "^https://github.com/example/platform-config/.github/workflows/release.yaml@refs/tags/v.*$"
---
apiVersion: kustomize.toolkit.fluxcd.io/v1
kind: Kustomization
metadata:
  name: platform-controllers
  namespace: flux-system
spec:
  interval: 10m
  sourceRef:
    kind: OCIRepository
    name: platform-config
  path: ./controllers  # (4)!
  prune: true  # (5)!
  wait: true
  timeout: 5m  # (6)!
---
apiVersion: kustomize.toolkit.fluxcd.io/v1
kind: Kustomization
metadata:
  name: platform-issuers
  namespace: flux-system
spec:
  dependsOn:
    - name: platform-controllers  # (7)!
  interval: 10m
  sourceRef:
    kind: OCIRepository
    name: platform-config
  path: ./issuers
  prune: true
  wait: true
  timeout: 5m
```

1. **Production pins an exact version.** Semver *ranges* (`semver: ">=1.4.0 <2.0.0"`) suit development clusters that track the newest release, but a production cluster states exactly what it runs, and changing this line *is* the deploy: one reviewable diff.
2. Read-only registry credentials, synced into a Secret by External Secrets Operator. The manifest names the Secret; it never contains it.
3. Flux refuses any artifact that isn't signed by this identity: the config repo's release workflow, running for a version tag. Someone holding stolen registry credentials can push an artifact, but can't make the cluster apply it.
4. Where in the artifact to build from: the controllers directory first.
5. `prune: true` is the rule with teeth: remove a manifest from the artifact and Flux removes the object from the cluster. The artifact is an allow-list of what may exist, the same [zero-trust shape](https://k8s.bradpenney.io/efficiency/networking/gateway_api/) as the rest of the platform. It cuts both ways: a manifest removed by mistake is an object deleted on purpose, so a release diff's deletions get the same review as its additions.
6. `wait` and `timeout` make the `Kustomization` report **health**, not just "applied": if Traefik's Deployment never becomes ready, the reconciliation fails visibly in `flux get kustomizations`. The [status-reading steps](../day_one/reading_flux_status.md) from Day One apply unchanged.
7. Nothing in `./issuers` is applied until `platform-controllers` is `Ready`, which, with `wait: true`, means cert-manager's webhook is running.

These `Kustomization`s don't set `serviceAccountName`, deliberately: installing CRDs and cluster-wide roles needs cluster-wide permissions, which is what Flux's own account has. The [`Kustomization`s for application teams](../day_one/flux_resources.md#kustomization) are the ones that set it, limiting each team to its own namespace.

These resources live in the cluster's own bootstrap configuration, which is itself in Git. It's declarations all the way down: the only human acts in the system are reviewed merges and releases.

## The Reconciler Ate My Hotfix (Good.)

A constructed but typical example shows where the rule bites. At 11pm, someone runs `kubectl edit` on the Traefik Deployment, raises a resource limit, watches the incident clear, and goes to bed. By 11:10 the change is **gone**: Flux compared the cluster with `v1.4.2`, found drift, and put it back.

That's the system keeping its one promise: *the cluster runs what the artifact declares.* A fix that exists only in the cluster is invisible to review, missing from the next rebuild, and contradicts everything the repo says. The 11pm fix follows the same path as an 11am one: change the manifest, merge, release `v1.4.3`, move the pin. In a real emergency, suspend the `Kustomization` (`flux suspend kustomization platform-controllers`), make the fix by hand, put the same change through the repo straight away, then resume; Flux undoes anything the repo doesn't hold.

`kubectl apply` still has a place: **experimentation**. A [kind](https://kind.sigs.k8s.io/) cluster on a laptop, a scratch [namespace](https://k8s.bradpenney.io/essentials/namespaces/), an afternoon of finding out whether something works: apply freely, then throw it away. Experiments are applied by hand; *platforms are reconciled from artifacts.*

The versioned artifact also separates **publishing from deploying.** Releasing `v1.4.3` *publishes*: nothing anywhere runs it yet. Changing a cluster's pinned tag *deploys*, a separate decision someone owns. In regulated environments the two belong to different roles; even for a team of one, keeping them apart is what gives "what's running in production?" an exact answer.

## Why This Matters for Platform Work

This delivery model pays off in three recurring situations:

- **A second cluster is a re-run, not a rebuild.** A disaster recovery (DR) site, a staging cluster, a replacement after a failure: install Flux, apply the bootstrap configuration, and the whole edge stack comes back from the artifact. Anything lost in that rebuild was drift.
- **Rollback is a one-line diff.** If `v1.4.3` breaks routing, change the pinned tag back to `v1.4.2` and merge. There's nothing to reconstruct from memory.
- **The audit trail is complete.** What changed is in `git log`; what's deployed where is each cluster's pinned tag; what ran during an incident is a signed artifact that can be pulled and inspected byte for byte.

## Common Pitfalls

Three surprises come up often enough to recognize on sight.

=== ":material-tag-off: Pushed v1.4.3, nothing changed"

    Working as designed: the cluster is **pinned to `v1.4.2`**, and publishing deploys nothing. Promotion is changing the pinned tag in the cluster's configuration and merging. Automatic tracking, for a development cluster, is what a semver range on the `OCIRepository` is for: an explicit choice, never the production default.

    If the pin *was* moved and the status shows a verification error, the artifact's signature didn't match the expected identity: check that the release workflow signed it, and that the `subject` pattern matches the workflow's path.

=== ":material-delete-alert: Prune deleted something I needed"

    Then it had been in an earlier version of the artifact and was removed from this one, deliberately or not. (Flux prunes only objects it created itself, so something applied by hand is never pruned; it's just left unmanaged.) The recovery is adding the manifest back to the config repo and releasing, never re-applying by hand. For objects that hold data, such as a PersistentVolumeClaim, the annotation `kustomize.toolkit.fluxcd.io/prune: disabled` keeps Flux from deleting them even when their manifest disappears.

=== ":material-heart-off: The Kustomization is failing health checks"

    `flux get kustomizations` shows `READY` as `False` after a version bump. With `wait: true`, "applied" isn't enough; something (say, the new Traefik image) never became ready. The [Day One diagnosis order](../day_one/reading_flux_status.md) applies: the source first (is the artifact fetchable and correctly signed?), then the `Kustomization`'s events, then the workload it's waiting on. Pin the previous tag while investigating: one diff restores service.

## Practice Exercises

??? question "Exercise 1: The Friday Rollback"

    The `v1.5.0` artifact shipped a typo in a Traefik flag, and routing in production is degraded. Walk through the rollback: what changes, where, and what should explicitly *not* be done?

    ??? tip "Solution"

        One diff: in the cluster's configuration, change the `OCIRepository`'s `ref.tag` from `v1.5.0` back to `v1.4.2`, the last known-good version, and merge. Flux fetches the old artifact, byte for byte what ran yesterday, and reconciles the cluster back to it, pruning and health checks included.

        What not to do: `kubectl edit` the Deployment to fix the flag (Flux reverts it within an interval, and nothing records it); push a corrected artifact under the *same* `v1.5.0` tag (the registry should refuse, and if it doesn't, nobody can tell which `v1.5.0` ran; the fix is `v1.5.1`); or debug live under pressure when a one-line revert restores service first.

??? question "Exercise 2: The Rebuild Test"

    A cluster is unrecoverable: storage lost, control plane gone. A fresh one is provisioned. List everything needed to get the full edge stack back, and say what this test *proves* about the rule.

    ??? tip "Solution"

        Four things: a cluster running Flux; the bootstrap configuration (the `OCIRepository` and the two `Kustomization`s, itself in Git); network access to the registry holding `platform-config:v1.4.2`; and the secret manager that External Secrets Operator reads, for the registry credentials, the Cloudflare token and the ACME key. With those, Traefik, its GatewayClass and Gateway, cert-manager and its issuers, and external-dns all come back without anyone recalling a step.

        The test proves the rule from the other side: anything that *doesn't* come back was never in the artifact, state applied by hand that the old cluster silently depended on. Teams that run this way rehearse it as a routine drill.

??? question "Exercise 3: Publish vs. Deploy"

    A change adding a new `--domain-filter` to external-dns is merged and released, and CI publishes `platform-config:v1.5.0`. Ten minutes later, a teammate asks whether it's live in production. What's the precise answer, and why is the gap between the two acts useful?

    ??? tip "Solution"

        The answer is a lookup: check production's pinned tag. `v1.5.0` in the registry means the change is **published**: reviewable, pullable, running nowhere. It's **deployed** only once someone changes production's `OCIRepository` to `ref.tag: v1.5.0` and merges that.

        The gap is where the deliberate decision happens: staging can run `v1.5.0` for a day first, and the production change can wait for a change window, a second reviewer, or a different role entirely. In regulated organizations, the person who writes a change and the person who promotes it are deliberately different people. Combining publishing and deploying into one act removes all of those chances to stop a bad release.

## Quick Recap

| Concept | What to Know |
|---------|-------------|
| **The rule** | If it isn't in the artifact, it doesn't exist, and prune enforces it |
| **The chain** | Config repo → release → CI (push and sign) → `OCIRepository` → `Kustomization`s → cluster |
| **Self-contained artifacts** | Vendor upstream CRDs/manifests at pinned versions; never fetch at deploy time |
| **No secrets in artifacts** | Credentials arrive via their own channel (External Secrets Operator); artifacts refer to names |
| **Signed artifacts** | CI signs with cosign; `spec.verify` refuses anything not signed by the release workflow |
| **Exact pins in production** | `ref.tag: v1.4.2`; changing that line *is* the deploy; ranges are for development |
| **`dependsOn`** | Configuration that needs a running controller waits for the controller's `Kustomization` |
| **`prune` + `wait`** | The artifact is an allow-list of what may exist; health, not just "applied" |
| **Drift** | Reverted on the next reconcile; the feature that keeps cluster and repo truthful |
| **Publish ≠ deploy** | CI minting a version and a cluster adopting it are separate, deliberate acts |
| **Imperative commands** | Experimentation only; platforms are reconciled, never typed |

---

## What's Next?

The [Flux Kustomization reference](https://fluxcd.io/flux/components/kustomize/kustomizations/) covers the fields used here in full, including health checks on specific objects and the options for applying changes.

## Further Reading

### Official Documentation

- [Flux: OCIRepository](https://fluxcd.io/flux/components/source/ocirepositories/) - The source resource, including tag pinning and semver ranges
- [Flux: Kustomization](https://fluxcd.io/flux/components/kustomize/kustomizations/) - Prune, wait, health checks, and dependency ordering
- [Flux: Verifying OCI artifacts](https://fluxcd.io/flux/components/source/ocirepositories/#verification) - `spec.verify` with cosign, keyless and key-based
- [cosign: Signing Containers](https://docs.sigstore.dev/cosign/signing/overview/) - How keyless signing in CI works
- [Flux: OCI artifacts cheatsheet](https://fluxcd.io/flux/cheatsheets/oci-artifacts/) - `flux push artifact` and friends

### Related Articles

- [Your Flux Workflow](../day_one/your_flux_workflow.md) - Why delivery runs on OCI artifacts, from the developer's seat
- [Flux Resources Explained](../day_one/flux_resources.md) - The anatomy of the resources this article writes
- [Reading Flux Status](../day_one/reading_flux_status.md) - The diagnosis chain when reconciliation goes sideways

### On the Kubernetes Site

- [Gateway API with Traefik (k8s.bradpenney.io)](https://k8s.bradpenney.io/efficiency/networking/gateway_api/) - The `platform/traefik` directory this artifact delivers
- [Pointing Your Domain at the Cluster (k8s.bradpenney.io)](https://k8s.bradpenney.io/efficiency/networking/external_dns/) - The external-dns flags declared in `platform/external-dns`
