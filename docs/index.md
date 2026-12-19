---
date: "2026-04-11 16:12"
title: "FluxCD Continuous Delivery Guide"
description: "GitOps with FluxCD, taught the way I run it in production: versioned, signed OCI artifacts, pinned releases, and a Kubernetes cluster that reconciles itself."
---

<img src="images/exploring_gitops.png" alt="Exploring GitOps" class="img-responsive-right" width="300">

# Welcome to Exploring GitOps

GitOps is a way of running Kubernetes in which the desired state of a cluster is declared in version control, released as a versioned artifact, and continuously applied by an agent inside the cluster. Every change is reviewed before it reaches the cluster, and every change leaves a record.

This site teaches GitOps with **[FluxCD](https://fluxcd.io/flux/)**, a [graduated project](https://www.cncf.io/projects/flux/) of the Cloud Native Computing Foundation (CNCF), and in the form I run it: manifests released as signed OCI artifacts, production pinned to exact versions, and promotion as a deliberate act.

## Who Is This For?

The site is arranged in tiers that build in order, though each article stands on its own.

<div class="grid cards two-col" markdown>

-   :material-account: **Day One: Developers Working With Flux**

    ---

    For developers on a team that deploys through Flux: changes go through Git and a release, not `kubectl apply`, and something in the cluster takes it from there.

    **Day One explains the model, the workflow, and how to read Flux's status.**

    [:octicons-arrow-right-16: Start with Day One](day_one/overview.md)

-   :material-server: **Essentials: Platform Engineers Running Flux**

    ---

    For the people who set up and run Flux: building the artifacts, writing the sources and reconcilers, and delivering platform services.

    **Delivering Traefik, cert-manager and external-dns as a signed, versioned artifact, applied in dependency order.**

    [:octicons-arrow-right-16: Start with Essentials](essentials/overview.md)

</div>

## Why FluxCD?

Flux is a [graduated CNCF project](https://www.cncf.io/projects/flux/), the same maturity level as Kubernetes and Prometheus. It runs entirely as a set of Kubernetes controllers, configured through Kubernetes resources, with no separate server or database to operate. It's what I run, and what this site teaches in depth.

[Argo CD](https://argo-cd.readthedocs.io/en/stable/) is the other widely used GitOps tool, also a graduated CNCF project, implementing the same principles with a different architecture and a built-in web interface. The concepts here transfer to it; the resources, commands and workflow don't, and this site doesn't cover it.

## Part of the BradPenney.io Network

This site is part of a family of progressive technical learning resources:

- [Exploring Kubernetes](https://k8s.bradpenney.io) — the cluster Flux reconciles
- [Exploring Containers](https://containers.bradpenney.io) — the images a GitOps pipeline ships
- [Exploring Linux](https://linux.bradpenney.io) — the systems CI runs on to build and package artifacts

## Subscribe by RSS

New articles appear in the [RSS feed](https://gitops.bradpenney.io/feed_rss_created.xml) as they're published.

<a href="https://iheartrss.com/"><img src="https://iheartrss.com/iheartrss-dark.svg" alt="I ♥ RSS" width="88" height="31"></a>

