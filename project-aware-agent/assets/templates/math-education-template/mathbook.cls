\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{mathbook}[2026/12/21 v2.5.0 Persian math education]
\LoadClass[12pt,a4paper]{article}
\RequirePackage{iftex}
\RequireXeTeX
% Preserve logical Unicode in PDF text extraction (including shaped Persian).
\ifdefined\XeTeXgenerateactualtext\XeTeXgenerateactualtext=1\relax\fi
\RequirePackage[inner=24mm,outer=23mm,top=23mm,bottom=24mm,headheight=18pt,headsep=6mm,footskip=11mm]{geometry}
\RequirePackage{amsmath,amssymb,mathtools}
\RequirePackage{fontspec,xcolor,graphicx,array,booktabs,longtable,tabularx}
\RequirePackage{tikz,pgfplots,tcolorbox}
\usetikzlibrary{arrows.meta,positioning,calc,shapes.geometric}
\pgfplotsset{compat=1.18}
\tcbuselibrary{skins,breakable}
\RequirePackage{etoolbox,needspace}
\RequirePackage{hyperref}
\input{config/colors.tex}
\input{styles/typography.sty}
\input{styles/pagelayout.sty}
\input{styles/mathboxes.sty}
\input{styles/exam.sty}
\input{styles/tables.sty}
\input{styles/infographics.sty}
\input{styles/diagrams.sty}
