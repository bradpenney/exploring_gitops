#!/usr/bin/env python3
"""Figures for the published Day One and Essentials articles.

Versions, names and namespaces are the articles' own (v1.2.3, v4.7.0 -> v4.7.1,
v1.2.4, platform-config:v1.4.2, flux-system). HelmRelease paths are drawn as the
secondary route, matching the articles: they apply when an app ships as a chart.

Usage:
    python3 illustrations/gitops_figs.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from kit import BLUE, PURPLE, TEAL, YELLOW, arrow, card, code, curve, halo, node  # noqa: E402
from style3d import (AMBER, AMBER_LIGHT, GREEN, MUTED, RED, TEXT, box3d, common_defs,  # noqa: E402
                     panel, render_all, shade, svg, text)

IMG = HERE.parent / "docs" / "images"
GREY = "#718096"


def frame(w, h, title):
    return [common_defs(), panel(15, 15, w - 30, h - 30), text(w / 2, 48, title, 16, AMBER_LIGHT, weight="bold")]


def label(x, y, s, col, size=11, anchor="middle", **kw):
    return halo(text(x, y, s, size, col, anchor, **kw))


def box(parts, x, y, wd, title, sub, col, mono=False, hh=56, dash=""):
    parts.append(card(x, y, wd, hh, col, 0.15 if not dash else 0.05, dash=dash))
    parts.append(text(x + wd / 2, y + 23, title, 13, col, weight="bold"))
    if sub:
        parts.append(code(x + wd / 2, y + 42, sub, TEXT, 11) if mono else
                     text(x + wd / 2, y + 42, sub, 11, MUTED, italic=True))


def registry(parts, x, y, title="Artifact registry", versions=("v1.2.1", "v1.2.2", "v1.2.3")):
    parts.append(f'<circle cx="{x + 80}" cy="{y - 40}" r="80" fill="url(#glow)"/>')
    parts += box3d(x, y, 160, 30, 80, shade(AMBER, -0.45))
    parts.append(text(x + 90, y - 58, title, 12, TEXT, weight="bold"))
    for k, v in enumerate(versions):
        parts.append(code(x + 90, y - 36 + k * 15, v, AMBER_LIGHT if k == len(versions) - 1 else MUTED, 10,
                          weight="bold" if k == len(versions) - 1 else "normal"))


# day_one/what_is_gitops.md --------------------------------------------------------------------------------------
def release_pipeline():
    w, h = 900, 330
    parts = frame(w, h, "First, a change becomes a versioned artifact")
    box(parts, 40, 150, 170, "Merge PR", "to main", BLUE)
    parts.append(arrow(212, 178, 262, 178, BLUE, wdt=2.5))
    box(parts, 266, 150, 190, "GitHub Release", "tag v1.2.3", PURPLE, mono=True)
    parts.append(arrow(458, 178, 618, 178, AMBER, wdt=3))
    parts.append(label(538, 166, "triggers CI:", AMBER_LIGHT, 11, weight="bold"))
    parts.append(label(538, 198, "builds and pushes", TEXT, 10, italic=True))
    registry(parts, 640, 230, "Registry", ("v1.2.1", "v1.2.2", "v1.2.3"))
    parts.append(text(720, 262, "each tag pushed once", 11, TEXT, italic=True))
    parts.append(text(w / 2, 300, "Every release is a new version: a released tag is never pushed again.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               "A merged pull request to main becomes a GitHub Release tagged v1.2.3, which triggers CI to build the "
               "artifact and push it to the registry, beside v1.2.1 and v1.2.2, each tag pushed once. Every release is a "
               "new version: a released tag is never pushed again.")


def reconcile_loop():
    w, h = 900, 420
    parts = frame(w, h, "Then Flux, inside the cluster, pulls and reconciles, forever")
    registry(parts, 50, 260, "Registry", ("v1.2.2", "v1.2.3"))
    parts.append(f'<rect x="290" y="80" width="580" height="300" rx="14" fill="{BLUE}" fill-opacity="0.05" '
                 f'stroke="{BLUE}" stroke-width="2" stroke-dasharray="6 5"/>')
    parts.append(text(310, 104, "Kubernetes cluster", 13, BLUE, "start", weight="bold"))
    parts.append(arrow(356, 200, 218, 200, GREEN, wdt=3))
    parts.append(label(290, 188, "Flux polls,", GREEN, 11, weight="bold"))
    parts.append(label(290, 222, "detects v1.2.3", MUTED, 10, italic=True))
    parts += node(400, 200, 40, GREEN)
    parts.append(text(400, 205, "Flux", 14, "#1a202c", weight="bold"))
    cx, cy = 665, 235
    parts.append(f'<ellipse cx="{cx}" cy="{cy}" rx="120" ry="90" fill="none" stroke="{AMBER}" stroke-width="3" '
                 f'stroke-opacity="0.5" stroke-dasharray="8 6"/>')
    for (x, y, t, s, col) in ((cx, cy - 90, "Desired", "what the artifact declares", PURPLE),
                              (cx + 120, cy, "Compare", "any drift?", YELLOW),
                              (cx, cy + 90, "Correct", "apply the difference", GREEN),
                              (cx - 120, cy, "Actual", "what is running", TEAL)):
        parts.append(f'<rect x="{x - 72}" y="{y - 24}" width="144" height="48" rx="10" fill="#1f2430"/>')
        parts.append(card(x - 72, y - 24, 144, 48, col, 0.2))
        parts.append(text(x, y - 3, t, 12, col, weight="bold"))
        parts.append(text(x, y + 14, s, 10, MUTED, italic=True))
    parts.append(arrow(442, 205, 468, 220, GREEN, wdt=2.5))
    parts.append(text(cx, cy + 5, "every interval", 11, AMBER_LIGHT, weight="bold"))
    parts.append(text(400, 268, "the cluster pulls;", 11, MUTED, italic=True))
    parts.append(text(400, 284, "nothing pushes in", 11, MUTED, italic=True))
    return svg(w, h, "\n".join(parts),
               "Inside the Kubernetes cluster, Flux polls the registry and detects the new version, v1.2.3: the cluster "
               "pulls, nothing pushes in. Then, every interval, it runs the reconcile loop: compare the desired state "
               "the artifact declares with the actual state running, find any drift, and correct it by applying the "
               "difference.")


def flux_controllers():
    w, h = 900, 440
    parts = frame(w, h, "Flux is a set of controllers, each with one job")
    cx, cy = 450, 250
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="90" fill="url(#glow)"/>')
    parts += node(cx, cy, 50, GREEN)
    parts.append(text(cx, cy - 2, "Flux", 15, "#1a202c", weight="bold"))
    parts.append(text(cx, cy + 15, "in your cluster", 9, "#1a202c"))
    ctrls = ((cx, 110, "Source Controller", "watches OCI registries, Git repos,", "Helm registries", AMBER),
             (170, 200, "Kustomize Controller", "applies Kubernetes", "manifests", BLUE),
             (730, 200, "Helm Controller", "manages Helm", "releases", GREY),
             (230, 360, "Image Reflector + Automation", "find new image tags,", "update them in Git", PURPLE),
             (670, 360, "Notification Controller", "Slack, GitHub status,", "webhooks", TEAL))
    for x, y, t, a, b, col in ctrls:
        x, y = (x, y + 34) if y < cy - 80 else (x, y - 34) if y > cy + 80 else (x + 115 if x < cx else x - 115, y)
        parts.append(f'<line x1="{cx}" y1="{cy}" x2="{x}" y2="{y}" stroke="{col}" stroke-width="2" '
                     f'stroke-dasharray="5 4"/>')
    parts += node(cx, cy, 50, GREEN)
    parts.append(text(cx, cy - 2, "Flux", 15, "#1a202c", weight="bold"))
    parts.append(text(cx, cy + 15, "in your cluster", 9, "#1a202c"))
    for x, y, t, a, b, col in ctrls:
        parts.append(card(x - 115, y - 34, 230, 68, col, 0.18))
        parts.append(text(x, y - 12, t, 13, col, weight="bold"))
        parts.append(text(x, y + 6, a, 10, TEXT, italic=True))
        parts.append(text(x, y + 20, b, 10, TEXT, italic=True))
    return svg(w, h, "\n".join(parts),
               "Flux runs in your cluster as a set of controllers. The Source Controller watches OCI registries, Git "
               "repositories and Helm registries. The Kustomize Controller applies Kubernetes manifests. The Helm "
               "Controller manages Helm releases. The optional Image Reflector and Image Automation Controllers find "
               "new image tags in a registry and update them in Git. The "
               "Notification Controller reports to Slack, GitHub status and webhooks.")


# essentials/deploying_the_edge_stack.md -------------------------------------------------------------------------
def edge_pipeline():
    w, h = 900, 470
    parts = frame(w, h, "The edge stack's path: reviewed in Git, frozen as an artifact, pulled by the cluster")
    parts.append(text(160, 92, "Where people work", 13, PURPLE, weight="bold"))
    parts.append(text(740, 92, "Where the cluster pulls", 13, BLUE, weight="bold"))
    parts.append(card(40, 110, 240, 86, PURPLE, 0.15))
    parts.append(text(160, 134, "Config repo", 13, PURPLE, weight="bold"))
    parts.append(code(160, 154, "platform/controllers (traefik,", TEXT, 10))
    parts.append(code(160, 168, "cert-manager, external-dns), issuers", TEXT, 10))
    parts.append(text(160, 186, "pull requests, reviews, history", 10, TEXT, italic=True))
    parts.append(arrow(160, 198, 160, 238, PURPLE, wdt=2.5))
    box(parts, 40, 242, 240, "CI, on a release tag", "flux push + cosign sign", PURPLE, mono=True)
    parts.append(curve("M282,270 C350,270 340,300 372,300", AMBER, wdt=3))
    registry(parts, 375, 370, "OCI registry", ("platform-config:v1.4.1", "platform-config:v1.4.2"))
    parts.append(text(455, 400, "versioned; each tag pushed once", 11, TEXT, italic=True))
    parts.append(curve("M540,300 C580,300 580,150 616,150", AMBER, wdt=3))
    steps = ((150, "OCIRepository", "v1.4.2, signature checked", TEAL), (250, "Two Kustomizations", "controllers, then issuers", BLUE))
    for y, t, s, col in steps:
        box(parts, 620, y - 28, 240, t, s, col, mono=True)
    parts.append(arrow(740, 180, 740, 218, BLUE, wdt=2.5))
    parts.append(arrow(740, 280, 740, 318, GREEN, wdt=2.5))
    parts.append(card(620, 322, 240, 66, GREEN, 0.18))
    parts.append(text(740, 346, "The running edge stack", 13, GREEN, weight="bold"))
    parts.append(text(740, 364, "exactly what the artifact", 10, TEXT, italic=True))
    parts.append(text(740, 378, "declares, nothing more", 10, TEXT, italic=True))
    parts.append(f'<line x1="595" y1="90" x2="595" y2="420" stroke="{GREY}" stroke-dasharray="4 6"/>')
    parts.append(text(w / 2, 445, "No one runs kubectl apply: the only way in is a reviewed change and a new version.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               "The edge stack's path. Where people work: the config repo holds platform/controllers (Traefik, cert-manager "
               "and external-dns) and issuers, with pull requests, reviews and history; on a release tag, CI runs flux push "
               "artifact and cosign sign into an "
               "OCI registry, where platform-config:v1.4.2 is a versioned tag pushed once. Where the cluster pulls: an "
               "OCIRepository pinned to v1.4.2, with its signature checked, feeds two Flux Kustomizations, the controllers "
               "first and then the issuers, with prune and health checks, which "
               "produces the running edge stack, exactly what the artifact declares. No one runs kubectl apply: the "
               "only way in is a reviewed change and a new version.")


# day_one/your_flux_workflow.md ----------------------------------------------------------------------------------
def two_repos():
    w, h = 900, 400
    parts = frame(w, h, "Two repositories, two artifacts, one registry")
    lanes = ((140, "Application repo", "your code", "CI: build image", "registry/my-app:v4.7.0", BLUE),
             (290, "GitOps config repo", "manifests; may bundle services", "CI: package manifests",
              "registry/my-app-config:v1.2.3", PURPLE))
    for y, repo, rs, ci, art, col in lanes:
        box(parts, 40, y - 30, 200, repo, rs, col)
        parts.append(arrow(242, y, 282, y, col, wdt=2.5))
        parts.append(label(262, y - 10, "release", col, 10, italic=True))
        box(parts, 286, y - 30, 170, ci, "", col)
        parts.append(arrow(458, y, 488, y, col, wdt=2.5))
        parts.append(card(492, y - 30, 220, 60, col, 0.1))
        parts.append(code(602, y - 6, art, TEXT, 10, weight="bold"))
        parts.append(text(602, y + 14, "container image" if col == BLUE else "OCI manifest artifact", 10, MUTED,
                          italic=True))
        parts.append(curve(f"M714,{y} C760,{y} 750,215 780,215", col, wdt=2.5))
    parts.append(curve("M602,262 C602,230 602,200 602,172", AMBER, dash="4 4", wdt=2))
    parts.append(label(612, 222, "declares image v4.7.0", AMBER_LIGHT, 10, "start", italic=True))
    parts += box3d(784, 250, 80, 24, 70, shade(AMBER, -0.45))
    parts.append(text(830, 205, "Registry", 11, TEXT, weight="bold"))
    parts.append(text(822, 285, "Harbor / ECR /", 10, MUTED, italic=True))
    parts.append(text(822, 299, "Artifactory", 10, MUTED, italic=True))
    parts.append(text(w / 2, 372, "The config artifact names the exact image it deploys, so one tag pins both.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               "Two repositories feed one enterprise registry, Harbor, ECR or Artifactory. The application repo, your "
               "code, releases through CI that builds the container image registry/my-app:v4.7.0. The GitOps config "
               "repo, manifests that may bundle several services, releases through CI that packages the OCI manifest "
               "artifact registry/my-app-config:v1.2.3, which declares image v4.7.0. One tag pins both.")


def cluster_pulls():
    w, h = 900, 340
    parts = frame(w, h, "The second half: the cluster pulls the config artifact and applies it")
    registry(parts, 40, 230, "Enterprise registry", ("my-app-config:v1.2.3",))
    parts.append(f'<rect x="272" y="85" width="598" height="215" rx="14" fill="{BLUE}" fill-opacity="0.05" '
                 f'stroke="{BLUE}" stroke-width="2" stroke-dasharray="6 5"/>')
    parts.append(text(280, 108, "Kubernetes cluster", 13, BLUE, "start", weight="bold"))
    box(parts, 290, 150, 170, "OCIRepository", "Flux source", TEAL)
    parts.append(arrow(286, 178, 214, 178, TEAL, wdt=2.5))
    parts.append(label(250, 166, "polls on", MUTED, 10, italic=True))
    parts.append(label(250, 196, "interval", MUTED, 10, italic=True))
    parts.append(arrow(462, 178, 506, 178, BLUE, wdt=2.5))
    box(parts, 510, 150, 160, "Kustomization", "Flux reconciler", BLUE)
    parts.append(arrow(672, 178, 716, 178, GREEN, wdt=2.5))
    box(parts, 720, 150, 130, "Workloads", "applied", GREEN)
    parts.append(text(375, 240, "prod: the pinned tag", 10, MUTED, italic=True))
    parts.append(text(375, 255, "lower envs: newest semver match", 10, MUTED, italic=True))
    parts.append(text(590, 240, "applies the manifests", 10, MUTED, italic=True))
    parts.append(text(w / 2, 318, "Every arrow starts inside the cluster: nothing outside holds credentials to it.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               "The second half of the pipeline. Inside the Kubernetes cluster, the OCIRepository, a Flux source, polls "
               "the enterprise registry on an interval and fetches the config artifact: the pinned tag in production, the "
               "newest semver match in lower environments. The "
               "Kustomization, a Flux reconciler, applies the manifests to the workloads. Every arrow starts inside the "
               "cluster: nothing outside holds credentials to it.")


def developer_role():
    w, h = 900, 440
    parts = frame(w, h, "Your part is two pull requests; production is someone else's step")
    lanes = ((120, "App repo", BLUE, (("Write code", ""), ("PR", "in the app repo"), ("Merge", "CI builds image v4.7.1"))),
             (230, "Config repo", PURPLE, (("Bump the tag", "v4.7.0 → v4.7.1"), ("PR", "in the config repo"),
                                           ("Merge", "CI pushes v1.2.4 to prod folder"))))
    for y, name, col, steps in lanes:
        parts.append(f'<rect x="40" y="{y - 40}" width="820" height="80" rx="12" fill="{col}" fill-opacity="0.06" '
                     f'stroke="{col}" stroke-opacity="0.5"/>')
        parts.append(text(60, y - 20, name, 12, col, "start", weight="bold"))
        for k, (t, s) in enumerate(steps):
            x = 190 + k * 240
            parts.append(card(x, y - 26, 210, 52, col, 0.15))
            parts.append(text(x + 105, y - 4, t, 12, TEXT, weight="bold"))
            if s:
                parts.append(code(x + 105, y + 14, s, MUTED, 10) if "v" in s and "→" in s else
                             text(x + 105, y + 14, s, 10, MUTED, italic=True))
            if k < 2:
                parts.append(arrow(x + 212, y, x + 236, y, col, wdt=2))
    parts.append(curve("M635,146 C660,170 160,170 190,204", PURPLE, wdt=2.5))
    parts.append(f'<rect x="40" y="290" width="820" height="80" rx="12" fill="{GREEN}" fill-opacity="0.06" '
                 f'stroke="{GREEN}" stroke-opacity="0.5"/>')
    parts.append(text(60, 310, "Production", 12, GREEN, "start", weight="bold"))
    parts.append(curve("M635,256 C635,290 665,300 665,302", GREEN, wdt=2.5))
    parts.append(card(560, 304, 290, 52, GREEN, 0.15))
    parts.append(text(705, 326, "SRE deploys v1.2.4", 12, TEXT, weight="bold"))
    parts.append(text(705, 344, "to production", 10, MUTED, italic=True))
    parts.append(f'<rect x="30" y="72" width="840" height="206" rx="14" fill="none" stroke="{AMBER}" '
                 f'stroke-dasharray="6 5"/>')
    parts.append(label(520, 76, "your part", AMBER_LIGHT, 11, weight="bold"))
    parts.append(text(w / 2, 404, "Both of your steps are reviewed merges; nothing you run touches a cluster.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               "A developer's workflow in three lanes. App repo: write code, open a PR, merge, and CI builds image "
               "v4.7.1. Config repo: bump the image tag from v4.7.0 to v4.7.1, open a PR, merge, and CI pushes OCI "
               "artifact v1.2.4 to the prod folder. Those two lanes are your part. Production: an SRE deploys v1.2.4. "
               "Both of your steps are reviewed merges; nothing you run touches a cluster.")


# day_one/flux_resources.md --------------------------------------------------------------------------------------
def full_picture():
    w, h = 900, 390
    parts = frame(w, h, "Three Flux resources: one source, two kinds of reconciler")
    registry(parts, 40, 250, "Enterprise registry", ("my-app-config:v1.2.3",))
    box(parts, 270, 172, 180, "OCIRepository", "source", TEAL)
    parts.append(arrow(266, 200, 214, 200, TEAL, wdt=2.5))
    parts.append(label(240, 184, "polls for new", MUTED, 10, italic=True))
    parts.append(label(240, 222, "semver tags", MUTED, 10, italic=True))
    parts.append(curve("M452,190 C500,190 500,130 546,130", BLUE, wdt=2.5))
    parts.append(curve("M452,210 C500,210 500,270 546,270", GREY, wdt=2.5, dash="6 4"))
    parts.append(label(498, 170, "artifact available", MUTED, 10, italic=True))
    box(parts, 550, 102, 170, "Kustomization", "applies manifests", BLUE)
    box(parts, 550, 242, 170, "HelmRelease", "if the app ships as a chart", GREY, dash="6 4")
    parts.append(curve("M722,130 C770,130 770,190 806,190", BLUE, wdt=2.5))
    parts.append(curve("M722,270 C770,270 770,210 806,210", GREY, wdt=2.5, dash="6 4"))
    parts += box3d(810, 240, 50, 20, 80, shade(GREEN, -0.45))
    parts.append(text(838, 300, "Cluster", 11, GREEN, weight="bold"))
    return svg(w, h, "\n".join(parts),
               "Three Flux resources. The OCIRepository, the source, polls the enterprise registry for new semver tags. "
               "When an artifact is available, a Kustomization applies its manifests to the cluster; a HelmRelease "
               "does the same when the app ships as a chart.")


# day_one/reading_flux_status.md ---------------------------------------------------------------------------------
def check_order():
    w, h = 900, 380
    parts = frame(w, h, "Read status upstream first: a reconciler can't apply what its source never fetched")
    box(parts, 40, 150, 260, "OCIRepository", "Is Flux fetching the artifact?", TEAL, hh=76)
    parts.append(code(170, 214, "kubectl get ocirepository -n flux-system", AMBER_LIGHT, 9))
    parts.append(curve("M302,175 C380,175 380,120 456,120", BLUE, wdt=2.5))
    parts.append(curve("M302,205 C380,205 380,270 456,270", GREY, wdt=2.5, dash="6 4"))
    parts.append(label(380, 196, "artifact fetched", MUTED, 10, italic=True))
    box(parts, 460, 84, 400, "Kustomization", "Are your manifests being applied?", BLUE, hh=76)
    parts.append(code(660, 148, "kubectl get kustomization -n flux-system", AMBER_LIGHT, 10))
    box(parts, 460, 232, 400, "HelmRelease", "Are your Helm releases reconciling? (chart-based apps)", GREY, hh=76,
        dash="6 4")
    parts.append(code(660, 296, "kubectl get helmrelease -n <your-app-namespace>", AMBER_LIGHT, 10))
    parts.append(text(w / 2, 350, "READY: False upstream explains everything below it; start on the left.", 12, TEXT))
    return svg(w, h, "\n".join(parts),
               "The order for reading Flux status. First the OCIRepository: is Flux fetching the artifact? Check with "
               "kubectl get ocirepository -n flux-system. Once the artifact is fetched, the Kustomization: are your "
               "manifests being applied? Check with kubectl get kustomization -n flux-system. For chart-based apps, the "
               "HelmRelease: are your Helm releases reconciling? Check with kubectl get helmrelease in your app's "
               "namespace. READY: False upstream explains everything below it.")


FIGURES = {
    "what_is_gitops": {"release_pipeline.svg": release_pipeline, "reconcile_loop.svg": reconcile_loop,
                       "flux_controllers.svg": flux_controllers},
    "deploying_the_edge_stack": {"pipeline.svg": edge_pipeline},
    "your_flux_workflow": {"two_repos.svg": two_repos, "cluster_pulls.svg": cluster_pulls,
                           "developer_role.svg": developer_role},
    "flux_resources": {"full_picture.svg": full_picture},
    "reading_flux_status": {"check_order.svg": check_order},
}

if __name__ == "__main__":
    for folder, figs in FIGURES.items():
        render_all(figs, IMG / folder)
