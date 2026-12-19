---
date: "2026-06-08 22:07"
title: "Your Flux Workflow: Commit, Build, Publish"
description: "From pull request to running Pod: two repositories, a released OCI artifact in a registry, Flux pulling it into the cluster, and who promotes and rolls back."
---

# Your Flux Workflow

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive and a pathway:</span> [Understanding GitOps](what_is_gitops.md){: .pathway-pill } [How Modern Software Really Runs on a CPU](https://bradpenney.io/pathways/cpu-to-cluster){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards two-col" markdown>

    -   :material-sync: __Understanding GitOps__ — step 2 of 4

        ---

        ← [What Is GitOps?](what_is_gitops.md) · **you are here** · [Reading Flux Status](reading_flux_status.md) →

        [Start the deep dive →](what_is_gitops.md)

    -   :material-chip: __How Modern Software Really Runs on a CPU__ — step 16 of 17

        ---

        ← [Diagnosing Pod Failure States](https://k8s.bradpenney.io/essentials/pod_failure_states/) · **you are here** · *Diagnosing CPU Throttling and OOMKills in Production (coming soon)* →

        [Start the pathway →](https://bradpenney.io/pathways/cpu-to-cluster)

    </div>
<!-- PATHWAY_ROADMAP:END -->

After a pull request (PR) is merged and a release is cut, the obvious question is whether the change is running. The answer depends on a pipeline with more steps than "Flux noticed the commit and applied the YAML", and this article walks through each of them.

!!! abstract "What You'll Learn"
    - Why this site's setup has Flux pull versioned OCI artifacts rather than watch a Git repository
    - The full path from a code change to a running deployment
    - Which part of that path belongs to the developer, and which to the SRE
    - What a version number identifies, and how rollback works

---

## Why Not Just Poll GitHub?

Flux can watch a Git repository directly (the `GitRepository` source) and apply whatever the branch holds. Many tutorials start there, and it works. The setup I run, and this site teaches, puts a versioned artifact between Git and the cluster instead, for three reasons:

<div class="grid cards two-col" markdown>

-   :material-server-off: **Runtime Dependency on a Git Forge**

    ---

    A Git forge (GitHub, GitLab and the like) is built for code review and collaboration. Point Flux at one, and the cluster's ability to deploy depends on the forge staying up. Forges have outages, and a self-hosted one is often less available than the managed service.

    The cluster already depends on a container registry for every image it runs (Harbor, Amazon ECR and JFrog Artifactory are common), and registries are built to be pulled from constantly. Keeping manifests there too means one dependency instead of two. Either way, an outage doesn't stop running workloads; it stops new changes reconciling until the source is back.

    **What I run:** Flux reads from the registry, never from the forge.

-   :material-tag-off: **No Semantic Versioning**

    ---

    A branch moves: `main` today isn't `main` yesterday. A commit hash is exact, but says nothing about order or compatibility, and "the manifests behind release 1.2.3" is something people have to look up.

    **What I run:** each release is an artifact with a semantic version, such as `registry/my-app-config:v1.2.3`, and Flux records its digest (`v1.2.3@sha256:…`), a hash of the exact contents. Any version can be audited, promoted or rolled back to by name.

-   :material-shield-off: **Registry Controls Apply to Manifests Too**

    ---

    Registries offer controls built for release artifacts: permissions per folder, rules that stop a tag being overwritten, retention policies, and signatures that Flux can check before applying anything.

    **What I run:** manifests are released like images, with the same controls.

</div>

---

## The Enterprise GitOps Pipeline

The flow has two halves. First, two repositories, one for the application code and one for its Kubernetes configuration, each release an artifact to the registry:

<figure markdown>
![Two repositories feed one enterprise registry, Harbor, ECR or Artifactory. The application repo, your code, releases through CI that builds the container image registry/my-app:v4.7.0. The GitOps config repo, manifests that may bundle several services, releases through CI that packages the OCI manifest artifact registry/my-app-config:v1.2.3, which declares image v4.7.0. One tag pins both.](../images/your_flux_workflow/two_repos.svg){ width="900" }
<figcaption>The image and the config artifact are versioned separately.</figcaption>
</figure>

That's two repositories, two pipelines and two artifacts, both landing in the same registry:

- **The container image**, built from the **application repo** and versioned on its own track (say `v4.7.0`)
- **The OCI manifest artifact**, built from the **config repo** and versioned separately (say `v1.2.3`). The manifests inside it name the image tag to run, `v4.7.0` here. **Flux watches the artifact's tag, not the image's.**

An OCI artifact is any content stored in a container registry using the Open Container Initiative's format; here, it's a bundle of YAML files rather than a runnable image.

!!! question "What's Actually Inside 'CI Builds Image'"
    This article treats the image build as a black box, since it's separate from the GitOps pipeline. The mechanics behind that box (writing the Dockerfile, choosing a base image, building, tagging and pushing) are covered in [Exploring Containers](https://containers.bradpenney.io), from [Writing Your First Dockerfile](https://containers.bradpenney.io/day_one/app/first_dockerfile/) through [Sharing It With Your Team](https://containers.bradpenney.io/day_one/app/sharing_with_your_team/), which does by hand the push that CI automates here.

Once both are in the registry, the second half begins: Flux reconciles the cluster from the manifest artifact.

<figure markdown>
![The second half of the pipeline. Inside the Kubernetes cluster, the OCIRepository, a Flux source, polls the enterprise registry on an interval and fetches the config artifact: the pinned tag in production, the newest semver match in lower environments. The Kustomization, a Flux reconciler, applies the manifests to the workloads. Every arrow starts inside the cluster: nothing outside holds credentials to it.](../images/your_flux_workflow/cluster_pulls.svg){ width="900" }
<figcaption>The cluster initiates every connection.</figcaption>
</figure>

Flux watches the manifest artifact through an [`OCIRepository`](https://fluxcd.io/flux/components/source/ocirepositories/) resource, which names either one tag or a semver range. When a matching version is available, Flux fetches the artifact, and a `Kustomization` applies its manifests to the cluster. **At runtime, Flux never contacts the Git forge.**

!!! warning "Production Pins; It Doesn't Float"
    A semver range like `>=1.2.0` follows the newest matching artifact, which suits development and staging. Production pins one tested version (say `v1.2.3`) and moves forward only when someone promotes a new one, so a release can't reach production by accident.

---

## Your Role as a Developer

The developer's part of the workflow is deliberately small:

<figure markdown>
![A developer's workflow in three lanes. App repo: write code, open a PR, merge, and CI builds image v4.7.1. Config repo: bump the image tag from v4.7.0 to v4.7.1, open a PR, merge, and CI pushes OCI artifact v1.2.4 to the prod folder. Those two lanes are your part. Production: an SRE deploys v1.2.4. Both of your steps are reviewed merges; nothing you run touches a cluster.](../images/your_flux_workflow/developer_role.svg){ width="900" }
<figcaption>Publishing is your job; deploying to production is the SRE’s.</figcaption>
</figure>

Two repositories means two PRs, but both are the same kind of work: edit, open a PR, get it reviewed, merge. The image tag is changed in the config repo by hand (a deliberate choice: a person decides which image version ships), and the config repo's release pushes the new artifact into the registry's **production folder**.

That change is usually one line in a manifest:

```diff title="The change you make in the config repo (deployment.yaml)" linenums="1"
       containers:
         - name: my-app
-          image: registry.company.com/my-app:v4.7.0
+          image: registry.company.com/my-app:v4.7.1
```

After review and merge, the config repo's release turns that diff into artifact `v1.2.4`. That one line is often the whole change a developer makes.

The push is also where the developer's permissions end. They hold **push-only** rights to the production folder: they can add a new artifact version, but can't overwrite, delete or reconfigure what's already there, and that rule is also what keeps a released tag from changing. They can't deploy it either. An **SRE deploys** by moving the version production's `OCIRepository` is pinned to; until then, production stays on its current tested tag (see [Flux Resources Explained](flux_resources.md)).

So the developer doesn't:

- Change the cluster directly
- Deploy or promote anything to production
- Overwrite, delete or reconfigure existing artifacts in the production folder

**The developer's part ends when the config-repo change is merged and the new artifact is in the registry.**

!!! warning "Who Ships It to Production? (Segregation of Duties)"
    Publishing an artifact and deploying it are separate permissions. The developer's release puts a new version in the production folder, with push-only access. Moving production to that version is the **SRE's** (site reliability engineer's) job. The person who wrote a change can make it *available* but can't *ship* it alone. That split is called **segregation of duties**, a common control in regulated organizations and often an audit requirement.

That covers who ships a change. Where the manifests live in the first place is a separate design choice.

!!! tip "Why Two Repositories"
    I keep the **application repo** (the code) apart from the **config repo** (Kubernetes manifests and Flux definitions). One config repo can then hold the manifests for several services, and configuration changes get their own PR and release flow, independent of any one application's code. A release from the config repo is what produces the next manifest artifact.

---

## What Gets Versioned

The manifest artifact has its own semantic version, and that's the version Flux watches. A tag like `v1.2.3` on the artifact means:

- The manifests name a specific container image, `registry/my-app:v4.7.0`, which has its own version track and needn't match the artifact's
- The replica count, resource limits, ConfigMap values and everything else are exactly what the config repo held when `v1.2.3` was released
- That combination passed CI's checks
- That exact state can be deployed, rolled back to or promoted by naming `v1.2.3`

It's the version SREs cite in incident reports, deployment logs and change records.

---

## Rolling Back

In this model, the on-call SRE rolls back by pinning production's `OCIRepository` to an earlier tag. Nothing has to be built, because the earlier version is still in the registry. The pin is itself declared configuration, so the SRE changes it the same reviewed way it's normally changed, and Flux applies it at the next reconciliation (or at once, with `flux reconcile`).

The other route is rolling forward: revert the bad change in the config repo and release a new version, say `v1.2.5`, whose contents match an earlier good one. Either way, `kubectl rollout undo` isn't used, because Flux would put the declared version straight back.

---

## Practice Exercises

??? question "Exercise 1: Why Not Git?"
    A colleague suggests: "Instead of all this OCI artifact complexity, why not have Flux watch the `main` branch of our GitHub repo? It's simpler."

    **What are the three strongest arguments for keeping the artifact?**

    ??? tip "Solution"
        1. **A second runtime dependency.** If GitHub has an outage, Flux can't reconcile, and changes stall until it's back. The cluster already depends on the registry for its images, so reading manifests from there adds nothing new to depend on.

        2. **No release versions.** A branch moves; `main` today isn't `main` last week. Pinning, auditing or rolling back to "what Flux applied on Tuesday" means digging for a commit hash. An artifact at `v1.2.3`, recorded with its digest, names that state directly.

        3. **Separate permissions.** With a branch, whoever can merge to `main` deploys to production. With artifacts, publishing (push-only to the production folder) and deploying (moving production's pin) are separate rights held by different people.

        Simplicity is a fair argument for a small team, and Flux supports watching Git well. The trade is the three properties above.

??? question "Exercise 2: Trace the Pipeline"
    Your team merges a PR that changes the log level in a ConfigMap from `info` to `debug`.

    **Trace the full pipeline from merge to cluster update. What produces the new OCI artifact? What does it contain? How does Flux detect it?**

    ??? tip "Solution"
        1. **The PR merges** to `main` in the **config repo**. A ConfigMap is a manifest, so it lives there, not in the application repo.
        2. **A release is cut**, tagging the new version (say `v2.4.1`). The release, not the merge, triggers CI.
        3. **CI packages** the updated manifests, including the ConfigMap with `LOG_LEVEL: debug`, as an artifact tagged `v2.4.1` and pushes it to the registry.
        4. **In a development cluster**, the `OCIRepository` polls the registry on its interval (say every 5 minutes), finds that `v2.4.1` satisfies its semver range (`>=2.0.0`), and fetches the artifact. In production, nothing happens until an SRE moves the pin to `v2.4.1`.
        5. **The `Kustomization`** compares the fetched manifests with the cluster, finds the ConfigMap differs, and applies the change.
        6. **The ConfigMap now holds `LOG_LEVEL: debug`.** The running Pods may not see it yet: environment variables from a ConfigMap are read only at startup, so they pick up the change when they're restarted.

??? question "Exercise 3: Who Owns the Rollback?"
    Production is running config artifact `v3.1.0`, and error rates have climbed. The on-call SRE needs to go back to `v3.0.8` now.

    **In this setup, who performs the rollback, and how?**

    ??? tip "Solution"
        The **on-call SRE** performs it, not the developer.

        They change production's `OCIRepository` to pin the tag `v3.0.8` and run `flux reconcile` to apply it without waiting for the interval. Nothing is rebuilt: `v3.0.8` is still in the registry, exactly as it was tested.

        The **developer** then fixes the problem, and the config repo releases `v3.1.1`, which the SRE promotes once it has been checked.

        The SRE owns the rollback and the developers own the fix, so each can act without waiting for the other.

---

## Quick Recap

| Question | Answer |
|----------|--------|
| What does Flux poll? | A container registry holding OCI artifacts, never the Git forge |
| What is the deployment artifact? | An OCI artifact containing versioned Kubernetes manifests |
| What does the developer do? | Change code and the image tag, merge both PRs, release the config artifact |
| Who deploys to production? | An SRE, by moving production's pinned version |
| How are deployments versioned? | Semantic version tags on the artifact (`v1.2.3`), recorded with their digest |
| How do you roll back? | The on-call SRE pins the `OCIRepository` to an earlier tag |

---

## What's Next

[Reading Flux Status](reading_flux_status.md) covers the commands that show whether Flux applied a new artifact, and how to read the errors when it didn't.

---

## Further Reading

### Official Documentation

- [FluxCD: OCIRepository](https://fluxcd.io/flux/components/source/ocirepositories/) — the Flux source type that watches your artifact registry; covers the full spec, authentication, and status fields

### The Alternative

- [Argo CD Documentation](https://argo-cd.readthedocs.io/en/stable/) — the other widely used GitOps tool, with the same principles and a different architecture

### Related Learning

- [Sharing It With Your Team](https://containers.bradpenney.io/day_one/app/sharing_with_your_team/) — the manual `docker build` / `docker push` that "CI builds image" automates in this article
- [Essential kubectl Commands](https://k8s.bradpenney.io/day_one/kubectl/commands/) — `kubectl get` and `kubectl describe` for verifying changes applied after a reconciliation

### Related Articles

- [What Is GitOps?](what_is_gitops.md) — the paradigm behind everything in this article
- [Day One Overview](overview.md) — the full Day One learning path
