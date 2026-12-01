# Third-Party Notices

This repository contains original selection/analysis code (MIT-licensed, see `LICENSE`),
designed to be used **with** — but not containing — the following third-party software.
Their licenses apply to their own code and to any derivative code.

## Deform3DGS

- Upstream: https://github.com/jinlab-imvr/Deform3DGS
- Used at pinned commit `b06f0a5` as the reconstruction/training framework.
- `patches/deform3dgs_endo_loader.patch` modifies `scene/endo_loader.py` of that
  repository. The patched file is a derivative of upstream code and remains subject to the
  upstream license terms.
- Upstream itself builds on **3D Gaussian Splatting** (Inria / MPI Informatik), distributed
  under the *Gaussian-Splatting License*: **research and non-commercial use only**.
  See `LICENSE.md` in the upstream repository.

**Implication:** anything you build by combining this repository with Deform3DGS /
3D Gaussian Splatting inherits the research-only, non-commercial restriction of the base
framework. The MIT license of this repository covers only its original code.

## EndoNeRF benchmark data

- The `pulling` / `cutting` endoscopic sequences are **not** distributed here. Obtain them
  from the official EndoNeRF release and follow its terms of use.

## Python dependencies

Standard PyPI packages (`numpy`, `matplotlib`, `opencv-python`, `lpips`, `torch`, …) are
used under their respective licenses; see each package for terms.
