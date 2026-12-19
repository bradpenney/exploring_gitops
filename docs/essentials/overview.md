---
date: "2026-07-30 14:00"
title: "Essentials: FluxCD for Platform Engineers"
description: "FluxCD for the platform engineers who run it: building signed OCI artifacts, writing sources and reconcilers, and delivering platform services to a cluster."
---

# Essentials

Day One covered GitOps from the developer's side: a change is merged and released, and Flux applies it. Essentials is for the people who run Flux: deciding what ships in each artifact, building and signing it, and keeping the cluster a *consequence* of the artifact rather than state applied by hand.

<div class="grid cards two-col" markdown>

-   :material-source-branch: **[Deploy Traefik & cert-manager with Flux OCI Artifacts](deploying_the_edge_stack.md)**

    ---

    Delivering Traefik, cert-manager and external-dns as one signed, versioned artifact, applied in dependency order, with no manual `kubectl` commands.

</div>
