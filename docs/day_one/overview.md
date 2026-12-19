---
date: "2026-06-08 22:07"
title: "Day One: Understanding GitOps - Overview"
description: "GitOps for developers on a team that deploys with Flux: what changes after a merge, how a release reaches the cluster, and how to check that it did."
---

# Day One: Understanding GitOps

On a team that deploys with [Flux](https://fluxcd.io/flux/), changes reach the cluster differently. A merged and released change becomes a versioned OCI artifact in a container registry, and a controller inside the cluster finds the new version and applies it. Nobody runs [`kubectl apply`](https://k8s.bradpenney.io/day_one/kubectl/first_deploy/) by hand.

Day One explains that model and its vocabulary for developers who work with Flux but didn't install it; installing and running Flux is the subject of [Essentials](../essentials/overview.md).

---

## Why You're Here

Three questions bring most developers to Day One, and each has an article that answers it.

=== ":material-git: I Just Merged a PR. Did It Deploy?"

    CI passed and pushed a new artifact to the registry, and the question is whether Flux has picked it up.

    - Flux polls the registry on an interval set per resource, often a few minutes
    - In development, it fetches the newest matching version and applies it; production waits until an SRE promotes the version
    - [`kubectl get ocirepository`](https://k8s.bradpenney.io/day_one/kubectl/commands/) and `kubectl get kustomization` show where it got to

    **[Reading Flux Status](reading_flux_status.md) covers this.**

=== ":material-file-tree: I'm Seeing Resources I Don't Recognize"

    `kubectl get` lists resource types, such as `OCIRepository` and `Kustomization`, that a plain cluster doesn't have.

    - They're Flux's custom resources, each handling one part of delivery
    - A *source* fetches content from a registry; a *reconciler* applies it to the cluster
    - A few of their fields (a pinned tag, a signature check, `prune`) decide what reaches production

    **[Flux Resources Explained](flux_resources.md) covers this.**

=== ":material-help: My Team Said 'Just Commit Your Change'"

    A feature, a bug fix or a configuration change has to ship.

    - A release, not the commit itself, triggers CI, which builds an artifact with a semantic version (such as `v2.3.1`), never an unversioned "latest"
    - Flux deploys the versions it's told to; production is pinned to a tested version and doesn't follow each new build
    - "Merged" isn't "live in production" until an SRE promotes that version

    **[Your Flux Workflow](your_flux_workflow.md) covers this.**

---

## The Articles

The four articles are meant to be read in order, starting with the model itself.

<div class="grid cards two-col" markdown>

-   :material-lightbulb: **[What Is GitOps?](what_is_gitops.md)**

    ---

    The problems GitOps solves, its four principles, and where Flux fits. Start here.

-   :material-source-branch: **[Your Flux Workflow](your_flux_workflow.md)**

    ---

    The full path from a pull request to a running Pod, who promotes and rolls back, and why the cluster pulls artifacts rather than watching Git.

-   :material-magnify: **[Reading Flux Status](reading_flux_status.md)**

    ---

    The commands that show whether Flux applied a new version, and how to read the errors when it didn't.

-   :material-file-tree: **[Flux Resources Explained](flux_resources.md)**

    ---

    What an `OCIRepository` and a `Kustomization` contain, including the fields that protect production.

</div>
