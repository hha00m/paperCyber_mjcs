#!/bin/bash
# render each equation .tex fragment to a cropped 600dpi PNG
set -e
cd "$(dirname "$0")"
render() {
  name="$1"; body="$2"
  cat > tmp.tex << TEX
\\documentclass[border=2pt]{standalone}
\\usepackage{mathptmx}
\\usepackage{amsmath,amssymb}
\\begin{document}
\$\\displaystyle $body\$
\\end{document}
TEX
  pdflatex -interaction=nonstopmode tmp.tex > /dev/null 2>&1
  pdftoppm -png -r 600 tmp.pdf "../figures/$name" > /dev/null 2>&1
  mv "../figures/$name-1.png" "../figures/$name.png" 2>/dev/null || true
  echo "rendered $name"
}
render eq1 '\phi(\Delta t)=\big[\cos(\omega_1\Delta t+b_1),\dots,\cos(\omega_{d_\tau}\Delta t+b_{d_\tau})\big]^{\top}'
render eq2 'm_i(t)=\big[\,s_i(t^-)\,\Vert\,s_j(t^-)\,\Vert\,e_{ij}\,\Vert\,\phi(\Delta t_i)\,\big]'
render eq3 's_i(t)=\mathrm{GRU}\!\big(m_i(t),\,s_i(t^-)\big)'
render eq4 '\alpha_{ik}=\frac{\exp\!\big(q_i^{\top}k_{ik}/\sqrt{d_h}\big)}{\sum_{k^{\prime}\in\mathcal{N}_i^{K}(t)}\exp\!\big(q_i^{\top}k_{ik^{\prime}}/\sqrt{d_h}\big)},\qquad h_i=\sum_{k\in\mathcal{N}_i^{K}(t)}\alpha_{ik}\,v_{ik}'
render eq5 'z_i(t)=\mathrm{ReLU}\!\big(W_o\,[\,h_i\,\Vert\,s_i(t)\,\Vert\,\eta_i\,]+b_o\big)'
render eq6 'p_{ij}(t)=\sigma\!\big(w_2^{\top}\,\mathrm{ReLU}(W_1[\,z_i(t)\Vert z_j(t)\,]+b_1)+b_2\big)'
render eq7 '\mathcal{L}=-\!\!\sum_{(i,j,t)\in\mathcal{E}_{\mathrm{tr}}}\!\Big[\log p_{ij}(t)+\log\big(1-p_{ij^{-}}(t)\big)\Big]'
render eq8 'a_{ij}(t)=1-p_{ij}(t),\qquad \hat{y}_{ij}=\mathbb{1}\!\left[a_{ij}(t)\ge\tau_{\mathrm{FPR}}\right]'
echo "ALL EQ DONE"
