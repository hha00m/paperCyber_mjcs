#!/bin/bash
# equations added or changed in the revision (same toolchain as render.sh)
set -e
cd "$(dirname "$0")"
source <(sed -n '/^render() {/,/^}/p' render.sh)
render eq8 'a_{ij}(t)=1-p_{ij}(t)'
render eq9 'h_i^{\mathrm{ID+R}}=\sum_{k\in\mathcal{N}_i^{K}(t)}\frac{e^{-\Delta t_{ik}/\tau_r}}{\sum_{k^{\prime}}e^{-\Delta t_{ik^{\prime}}/\tau_r}}\,W_v\big[e_{ik}\,\Vert\,\phi(\Delta t_{ik})\big],\qquad z_i^{\mathrm{ID+R}}=\mathrm{ReLU}\!\big(W_o[\,h_i^{\mathrm{ID+R}}\Vert\,\mathbf{0}\,\Vert\,\eta_i\,]+b_o\big)'
render eq10 'z_i^{\mathrm{ID}}=\mathrm{ReLU}\!\big(W_o[\,\mathbf{0}\,\Vert\,\mathbf{0}\,\Vert\,\eta_i\,]+b_o\big)'
render eq11 '\hat{y}_{ij}=\begin{cases}1, & a_{ij}>b_\alpha\\ \mathrm{Bernoulli}(q_\alpha), & a_{ij}=b_\alpha\\ 0, & a_{ij}<b_\alpha\end{cases}\qquad q_\alpha=\frac{\lfloor\alpha n_0\rfloor-\#\{a^{0}>b_\alpha\}}{\#\{a^{0}=b_\alpha\}}'
echo "REV EQ DONE"
