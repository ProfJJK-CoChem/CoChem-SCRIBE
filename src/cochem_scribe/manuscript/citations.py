"""Method-driven BibTeX citation delegation to `cochem_base.provenance.citations` (R11).

Delegates to `CoChem-BASE`'s authoritative `CitationTracker` when installed, and
provides a clean DOI-verified built-in fallback catalog when `cochem_base` is absent.
Contains zero hardcoded legacy MPQC 4.0.0 entries.
"""

from __future__ import annotations

import importlib
import os
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cochem_scribe.schema.package import compute_file_sha256

_BIBTEX_KEY_RE = re.compile(r"@\w+\s*\{\s*([^,\s]+)\s*,")


@dataclass(frozen=True)
class FallbackCitation:
    engine_id: str
    name: str
    category: str
    doi: str
    bibtex: str


# Clean DOI-verified built-in fallback catalog used only when optional `cochem_base` is not installed.
_BUILTIN_FALLBACK_CATALOG: dict[str, FallbackCitation] = {
    "orca_v6": FallbackCitation(
        engine_id="orca_v6",
        name="ORCA 6 Quantum Chemistry Program",
        category="Quantum Chemistry Engine",
        doi="10.1063/5.0004608",
        bibtex=(
            "@article{Neese2020ORCA,\n"
            "  author = {Neese, Frank and Wennmohs, Frank and Becker, Ute and Riplinger, Christoph},\n"
            "  title = {The {ORCA} quantum chemistry program package},\n"
            "  journal = {J. Chem. Phys.},\n"
            "  volume = {152},\n"
            "  pages = {224108},\n"
            "  year = {2020},\n"
            "  doi = {10.1063/5.0004608}\n"
            "}"
        ),
    ),
    "orca": FallbackCitation(
        engine_id="orca",
        name="ORCA Quantum Chemistry Program",
        category="Quantum Chemistry Engine",
        doi="10.1002/wcms.1606",
        bibtex=(
            "@article{Neese2022ORCA,\n"
            "  author = {Neese, Frank},\n"
            "  title = {Software update: The {ORCA} program system---Version 5.0},\n"
            "  journal = {WIREs Comput. Mol. Sci.},\n"
            "  volume = {12},\n"
            "  pages = {e1606},\n"
            "  year = {2022},\n"
            "  doi = {10.1002/wcms.1606}\n"
            "}"
        ),
    ),
    "cfour": FallbackCitation(
        engine_id="cfour",
        name="CFOUR Coupled-Cluster Suite",
        category="Coupled Cluster Suite",
        doi="10.1063/5.0004837",
        bibtex=(
            "@article{Matthews2020CFOUR,\n"
            "  author = {Matthews, Devin A. and Cheng, Lan and Harding, Michael E. and Lipparini, Filippo and Stopkowicz, Stella and Jagau, Thomas-C. and Szalay, P{\\'e}ter G. and Gauss, J{\\\"u}rgen and Stanton, John F.},\n"
            "  title = {Coupled-cluster techniques for computational chemistry: The {CFOUR} program package},\n"
            "  journal = {J. Chem. Phys.},\n"
            "  volume = {152},\n"
            "  pages = {214108},\n"
            "  year = {2020},\n"
            "  doi = {10.1063/5.0004837}\n"
            "}"
        ),
    ),
    "revdsd_pbep86_d4": FallbackCitation(
        engine_id="revdsd_pbep86_d4",
        name="revDSD-PBEP86-D4 Double-Hybrid Functional",
        category="Density Functional",
        doi="10.1021/acs.jpca.9b03157",
        bibtex=(
            "@article{Santra2019revDSD,\n"
            "  author = {Santra, Golokesh and Sylvetsky, Nitai and Martin, Jan M. L.},\n"
            "  title = {Minimally Empirical Double-Hybrid Functionals Trained against the {GMTKN55} Database: {revDSD-PBEP86-D4}, {revDOD-PBE-D4}, and {DOD-SCAN-D4}},\n"
            "  journal = {J. Phys. Chem. A},\n"
            "  volume = {123},\n"
            "  pages = {5129--5143},\n"
            "  year = {2019},\n"
            "  doi = {10.1021/acs.jpca.9b03157}\n"
            "}"
        ),
    ),
    "dlpno_ccsd_t": FallbackCitation(
        engine_id="dlpno_ccsd_t",
        name="DLPNO-CCSD(T1) Domain-Based Local Pair Natural Orbital Coupled Cluster",
        category="Wavefunction Theory",
        doi="10.1063/1.5011798",
        bibtex=(
            "@article{Guo2018DLPNO,\n"
            "  author = {Guo, Yang and Riplinger, Christoph and Becker, Ute and Liakos, Dimitrios G. and Minenkov, Yury and Cavallo, Luigi and Neese, Frank},\n"
            "  title = {Communication: An improved linear scaling perturbative triples correction for the domain based local pair-natural orbital based singles and doubles coupled cluster method [{DLPNO-CCSD(T)}]},\n"
            "  journal = {J. Chem. Phys.},\n"
            "  volume = {148},\n"
            "  pages = {011101},\n"
            "  year = {2018},\n"
            "  doi = {10.1063/1.5011798}\n"
            "}"
        ),
    ),
    "dlpno_led": FallbackCitation(
        engine_id="dlpno_led",
        name="DLPNO-CCSD(T) Local Energy Decomposition (LED)",
        category="Energy Decomposition",
        doi="10.1021/acs.jctc.6b00523",
        bibtex=(
            "@article{Schneider2016LED,\n"
            "  author = {Schneider, Wolfgang B. and Bistoni, Giovanni and Sparta, Manuel and Saitow, Masaaki and Riplinger, Christoph and Auer, Alexander A. and Neese, Frank},\n"
            "  title = {Decomposition of Intermolecular Interaction Energies within the Local Pair Natural Orbital Coupled Cluster Framework},\n"
            "  journal = {J. Chem. Theory Comput.},\n"
            "  volume = {12},\n"
            "  pages = {4778--4792},\n"
            "  year = {2016},\n"
            "  doi = {10.1021/acs.jctc.6b00523}\n"
            "}"
        ),
    ),
    "wb97x_v": FallbackCitation(
        engine_id="wb97x_v",
        name="wB97X-V Range-Separated Hybrid GGA",
        category="Density Functional",
        doi="10.1039/C3CP54374A",
        bibtex=(
            "@article{Mardirossian2014wB97XV,\n"
            "  author = {Mardirossian, Narbe and Head-Gordon, Martin},\n"
            "  title = {{$\\omega$B97X-V}: A 10-parameter, range-separated hybrid, generalized gradient approximation density functional with nonlocal correlation, designed by a survival-of-the-fittest strategy},\n"
            "  journal = {Phys. Chem. Chem. Phys.},\n"
            "  volume = {16},\n"
            "  pages = {9904--9924},\n"
            "  year = {2014},\n"
            "  doi = {10.1039/C3CP54374A}\n"
            "}"
        ),
    ),
    "r2scan_3c": FallbackCitation(
        engine_id="r2scan_3c",
        name="r2SCAN-3c Composite Electronic Structure Method",
        category="Composite DFT",
        doi="10.1063/5.0040021",
        bibtex=(
            "@article{Grimme2021r2SCAN3c,\n"
            "  author = {Grimme, Stefan and Hansen, Andreas and Ehlert, Sebastian and Mewes, Jan-Michael},\n"
            "  title = {{$r^2$SCAN-3c}: A ``Swiss army knife'' composite electronic-structure method},\n"
            "  journal = {J. Chem. Phys.},\n"
            "  volume = {154},\n"
            "  pages = {064103},\n"
            "  year = {2021},\n"
            "  doi = {10.1063/5.0040021}\n"
            "}"
        ),
    ),
    "dft_d4": FallbackCitation(
        engine_id="dft_d4",
        name="DFT-D4 Atomic-Charge Dependent Dispersion Correction",
        category="Dispersion Model",
        doi="10.1063/1.5090222",
        bibtex=(
            "@article{Caldeweyher2019D4,\n"
            "  author = {Caldeweyher, Eike and Ehlert, Sebastian and Hansen, Andreas and Neugebauer, Hagen and Spicher, Sebastian and Bannwarth, Christoph and Grimme, Stefan},\n"
            "  title = {A generally applicable atomic-charge dependent London dispersion correction},\n"
            "  journal = {J. Chem. Phys.},\n"
            "  volume = {150},\n"
            "  pages = {154122},\n"
            "  year = {2019},\n"
            "  doi = {10.1063/1.5090222}\n"
            "}"
        ),
    ),
    "gfn2_xtb": FallbackCitation(
        engine_id="gfn2_xtb",
        name="GFN2-xTB Semiempirical Method",
        category="Semiempirical Method",
        doi="10.1021/acs.jctc.8b01176",
        bibtex=(
            "@article{Bannwarth2019GFN2xTB,\n"
            "  author = {Bannwarth, Christoph and Ehlert, Sebastian and Grimme, Stefan},\n"
            "  title = {{GFN2-xTB}---An Accurate and Broadly Parametrized Fast Semiempirical Molecular Orbital Method},\n"
            "  journal = {J. Chem. Theory Comput.},\n"
            "  volume = {15},\n"
            "  pages = {1652--1671},\n"
            "  year = {2019},\n"
            "  doi = {10.1021/acs.jctc.8b01176}\n"
            "}"
        ),
    ),
    "gfn_ff": FallbackCitation(
        engine_id="gfn_ff",
        name="GFN-FF Generic Force Field",
        category="Force Field",
        doi="10.1002/anie.202004239",
        bibtex=(
            "@article{Spicher2020GFNFF,\n"
            "  author = {Spicher, Sebastian and Grimme, Stefan},\n"
            "  title = {Robust and Accurate Semiempirical {GFN-FF} Method for Molecules},\n"
            "  journal = {Angew. Chem. Int. Ed.},\n"
            "  volume = {59},\n"
            "  pages = {15665--15673},\n"
            "  year = {2020},\n"
            "  doi = {10.1002/anie.202004239}\n"
            "}"
        ),
    ),
    "crest": FallbackCitation(
        engine_id="crest",
        name="CREST Conformer-Rotamer Ensemble Sampling Tool",
        category="Conformational Sampling",
        doi="10.1039/C9CP06869D",
        bibtex=(
            "@article{Pracht2020CREST,\n"
            "  author = {Pracht, Philipp and Bohle, Fabian and Grimme, Stefan},\n"
            "  title = {Automated exploration of the low-energy chemical space with fast quantum chemical methods},\n"
            "  journal = {Phys. Chem. Chem. Phys.},\n"
            "  volume = {22},\n"
            "  pages = {7169--7192},\n"
            "  year = {2020},\n"
            "  doi = {10.1039/C9CP06869D}\n"
            "}"
        ),
    ),
    "mace_off23": FallbackCitation(
        engine_id="mace_off23",
        name="MACE-OFF Machine Learning Force Field",
        category="ML Force Field",
        doi="10.1021/jacs.4c07099",
        bibtex=(
            "@article{Kovacs2025MACEOFF,\n"
            "  author = {Kov{\\'a}cs, D{\\'a}vid P{\\'e}ter and Moore, J. Harry and Browning, Nicholas J. and Batatia, Ilyes and Horton, Joshua T. and Pu, Yixuan and Kapil, Venkat and Witt, William C. and Magd{\\u{a}}u, Ioan-Bogdan and Cole, Daniel J. and Cs{\\'a}nyi, G{\\'a}bor},\n"
            "  title = {{MACE-OFF}: Short-Range Transferable Machine Learning Force Fields for Organic Molecules},\n"
            "  journal = {J. Am. Chem. Soc.},\n"
            "  volume = {147},\n"
            "  pages = {17598--17611},\n"
            "  year = {2025},\n"
            "  doi = {10.1021/jacs.4c07099}\n"
            "}"
        ),
    ),
    "aimnet2": FallbackCitation(
        engine_id="aimnet2",
        name="AIMNet2 Neural Network Potential",
        category="ML Force Field",
        doi="10.1039/D4SC08572H",
        bibtex=(
            "@article{Anstine2025AIMNet2,\n"
            "  author = {Anstine, Dylan M. and Zubatyuk, Roman and Isayev, Olexandr},\n"
            "  title = {{AIMNet2}: a neural network potential to meet your neutral, charged, organic, and elemental-organic needs},\n"
            "  journal = {Chem. Sci.},\n"
            "  volume = {16},\n"
            "  pages = {10228--10244},\n"
            "  year = {2025},\n"
            "  doi = {10.1039/D4SC08572H}\n"
            "}"
        ),
    ),
    "gpu4pyscf": FallbackCitation(
        engine_id="gpu4pyscf",
        name="GPU4PySCF GPU-Accelerated Quantum Chemistry",
        category="Quantum Chemistry Engine",
        doi="10.1002/wcms.70008",
        bibtex=(
            "@article{Wu2025GPU4PySCF,\n"
            "  author = {Wu, Xiaojie and Sun, Qiming and Pu, Zhichen and Zheng, Tianze and Ma, Wenzhi and Yan, Wen and Yu, Xiaoyu and Wu, Zhengxiao and Huo, Mian and Li, Xiang and Ren, Weiluo and Gong, Sheng and Zhang, Yue and Gao, Weinan},\n"
            "  title = {Enhancing {GPU}-acceleration in the {Python}-based simulations of chemistry framework},\n"
            "  journal = {WIREs Comput. Mol. Sci.},\n"
            "  volume = {15},\n"
            "  pages = {e70008},\n"
            "  year = {2025},\n"
            "  doi = {10.1002/wcms.70008}\n"
            "}"
        ),
    ),
    "pyscf": FallbackCitation(
        engine_id="pyscf",
        name="PySCF Program Package",
        category="Quantum Chemistry Engine",
        doi="10.1002/wcms.1340",
        bibtex=(
            "@article{Sun2018PySCF,\n"
            "  author = {Sun, Qiming and Berkelbach, Timothy C. and Blunt, Nick S. and Booth, George H. and Guo, Sheng and Li, Zhendong and Liu, Jie and McClain, James D. and Sayfutyarova, Elvira R. and Sharma, Sandeep and Wouters, Sebastian and Chan, Garnet Kin-Lic},\n"
            "  title = {{PySCF}: the {Python}-based simulations of chemistry framework},\n"
            "  journal = {WIREs Comput. Mol. Sci.},\n"
            "  volume = {8},\n"
            "  pages = {e1340},\n"
            "  year = {2018},\n"
            "  doi = {10.1002/wcms.1340}\n"
            "}"
        ),
    ),
    "multiwfn": FallbackCitation(
        engine_id="multiwfn",
        name="Multiwfn Wavefunction Analyzer",
        category="Wavefunction Analysis",
        doi="10.1002/jcc.22885",
        bibtex=(
            "@article{Lu2012Multiwfn,\n"
            "  author = {Lu, Tian and Chen, Feiwu},\n"
            "  title = {{Multiwfn}: A multifunctional wavefunction analyzer},\n"
            "  journal = {J. Comput. Chem.},\n"
            "  volume = {33},\n"
            "  pages = {580--592},\n"
            "  year = {2012},\n"
            "  doi = {10.1002/jcc.22885}\n"
            "}"
        ),
    ),
    "igmh": FallbackCitation(
        engine_id="igmh",
        name="Independent Gradient Model based on Hirshfeld Partition (IGMH)",
        category="Wavefunction Analysis",
        doi="10.1002/jcc.26812",
        bibtex=(
            "@article{Lu2022IGMH,\n"
            "  author = {Lu, Tian and Chen, Qinxue},\n"
            "  title = {Independent gradient model based on {Hirshfeld} partition: A new method for visual study of interactions in chemical systems},\n"
            "  journal = {J. Comput. Chem.},\n"
            "  volume = {43},\n"
            "  pages = {539--555},\n"
            "  year = {2022},\n"
            "  doi = {10.1002/jcc.26812}\n"
            "}"
        ),
    ),
    "qtaim": FallbackCitation(
        engine_id="qtaim",
        name="Quantum Theory of Atoms in Molecules (QTAIM)",
        category="Wavefunction Analysis",
        doi="10.1021/cr00005a013",
        bibtex=(
            "@article{Bader1991QTAIM,\n"
            "  author = {Bader, Richard F. W.},\n"
            "  title = {A quantum theory of molecular structure and its applications},\n"
            "  journal = {Chem. Rev.},\n"
            "  volume = {91},\n"
            "  pages = {893--928},\n"
            "  year = {1991},\n"
            "  doi = {10.1021/cr00005a013}\n"
            "}"
        ),
    ),
    "nbo7": FallbackCitation(
        engine_id="nbo7",
        name="NBO 7 Natural Bond Orbital Analysis",
        category="Wavefunction Analysis",
        doi="10.1002/jcc.25855",
        bibtex=(
            "@article{Glendening2019NBO7,\n"
            "  author = {Glendening, Eric D. and Landis, Clark R. and Weinhold, Frank},\n"
            "  title = {{NBO 7.0}: New vistas in localized and delocalized chemical bonding theory},\n"
            "  journal = {J. Comput. Chem.},\n"
            "  volume = {40},\n"
            "  pages = {2234--2241},\n"
            "  year = {2019},\n"
            "  doi = {10.1002/jcc.25855}\n"
            "}"
        ),
    ),
    "helgaker_cbs": FallbackCitation(
        engine_id="helgaker_cbs",
        name="Helgaker Two-Point Complete Basis Set (CBS) Extrapolation",
        category="Basis Set Extrapolation",
        doi="10.1063/1.473863",
        bibtex=(
            "@article{Helgaker1997CBS,\n"
            "  author = {Helgaker, Trygve and Klopper, Wim and Koch, Henrik and Noga, Jozef},\n"
            "  title = {Basis-set convergence of correlated calculations on water},\n"
            "  journal = {J. Chem. Phys.},\n"
            "  volume = {106},\n"
            "  pages = {9639--9646},\n"
            "  year = {1997},\n"
            "  doi = {10.1063/1.473863}\n"
            "}"
        ),
    ),
    "boys_bernardi_cp": FallbackCitation(
        engine_id="boys_bernardi_cp",
        name="Boys-Bernardi Counterpoise BSSE Correction",
        category="Basis Set Error Correction",
        doi="10.1080/00268977000101561",
        bibtex=(
            "@article{Boys1970CP,\n"
            "  author = {Boys, S. F. and Bernardi, F.},\n"
            "  title = {The calculation of small molecular interactions by the differences of separate total energies. Some procedures with reduced errors},\n"
            "  journal = {Mol. Phys.},\n"
            "  volume = {19},\n"
            "  pages = {553--566},\n"
            "  year = {1970},\n"
            "  doi = {10.1080/00268977000101561}\n"
            "}"
        ),
    ),
    "spcat": FallbackCitation(
        engine_id="spcat",
        name="Pickett SPCAT/SPFIT Rotational Spectroscopy Suite",
        category="Rotational Spectroscopy",
        doi="10.1016/0022-2852(91)90124-S",
        bibtex=(
            "@article{Pickett1991SPFIT,\n"
            "  author = {Pickett, Herbert M.},\n"
            "  title = {The fitting and prediction of vibration-rotation spectra with spin interactions},\n"
            "  journal = {J. Mol. Spectrosc.},\n"
            "  volume = {148},\n"
            "  pages = {371--377},\n"
            "  year = {1991},\n"
            "  doi = {10.1016/0022-2852(91)90124-S}\n"
            "}"
        ),
    ),
    "colbert_miller_dvr": FallbackCitation(
        engine_id="colbert_miller_dvr",
        name="Colbert-Miller Sinc-DVR Method",
        category="Quantum Dynamics",
        doi="10.1063/1.462100",
        bibtex=(
            "@article{Colbert1992DVR,\n"
            "  author = {Colbert, Daniel T. and Miller, William H.},\n"
            "  title = {A novel discrete variable representation for quantum mechanical reactive scattering via the {S}-matrix {Kohn} method},\n"
            "  journal = {J. Chem. Phys.},\n"
            "  volume = {96},\n"
            "  pages = {1982--1991},\n"
            "  year = {1992},\n"
            "  doi = {10.1063/1.462100}\n"
            "}"
        ),
    ),
    "grimme_qrrho": FallbackCitation(
        engine_id="grimme_qrrho",
        name="Grimme Quasi-RRHO Thermochemistry",
        category="Thermochemistry",
        doi="10.1002/chem.201200497",
        bibtex=(
            "@article{Grimme2012qRRHO,\n"
            "  author = {Grimme, Stefan},\n"
            "  title = {Supramolecular Binding Thermodynamics by Dispersion-Corrected Density Functional Theory},\n"
            "  journal = {Chem. Eur. J.},\n"
            "  volume = {18},\n"
            "  pages = {9955--9964},\n"
            "  year = {2012},\n"
            "  doi = {10.1002/chem.201200497}\n"
            "}"
        ),
    ),
    "smd": FallbackCitation(
        engine_id="smd",
        name="SMD Implicit Continuum Solvation Model",
        category="Solvation",
        doi="10.1021/jp810292n",
        bibtex=(
            "@article{Marenich2009SMD,\n"
            "  author = {Marenich, Aleksandr V. and Cramer, Christopher J. and Truhlar, Donald G.},\n"
            "  title = {Universal Solvation Model Based on Solute Electron Density and on a Continuum Model of the Solvent Defined by the Bulk Dielectric Constant and Atomic Surface Tensions},\n"
            "  journal = {J. Phys. Chem. B},\n"
            "  volume = {113},\n"
            "  pages = {6378--6396},\n"
            "  year = {2009},\n"
            "  doi = {10.1021/jp810292n}\n"
            "}"
        ),
    ),
    "giao": FallbackCitation(
        engine_id="giao",
        name="GIAO NMR Chemical Shielding Method",
        category="NMR Spectroscopy",
        doi="10.1021/ja00179a005",
        bibtex=(
            "@article{Wolinski1990GIAO,\n"
            "  author = {Wolinski, Krzysztof and Hinton, James F. and Pulay, Peter},\n"
            "  title = {Efficient implementation of the gauge-independent atomic orbital method for {NMR} chemical shift calculations},\n"
            "  journal = {J. Am. Chem. Soc.},\n"
            "  volume = {112},\n"
            "  pages = {8251--8260},\n"
            "  year = {1990},\n"
            "  doi = {10.1021/ja00179a005}\n"
            "}"
        ),
    ),
    "sapt": FallbackCitation(
        engine_id="sapt",
        name="Symmetry-Adapted Perturbation Theory (SAPT)",
        category="Energy Decomposition",
        doi="10.1021/cr00031a008",
        bibtex=(
            "@article{Jeziorski1994SAPT,\n"
            "  author = {Jeziorski, Bogumi{\\l} and Moszynski, Robert and Szalewicz, Krzysztof},\n"
            "  title = {Perturbation Theory Approach to Intermolecular Potential Energy Surfaces of van der Waals Complexes},\n"
            "  journal = {Chem. Rev.},\n"
            "  volume = {94},\n"
            "  pages = {1887--1930},\n"
            "  year = {1994},\n"
            "  doi = {10.1021/cr00031a008}\n"
            "}"
        ),
    ),
    "qcxms": FallbackCitation(
        engine_id="qcxms",
        name="QCxMS Quantum Chemistry Electron Ionization Mass Spectrometry",
        category="Mass Spectrometry",
        doi="10.1021/jasms.1c00098",
        bibtex=(
            "@article{Koopman2021QCxMS,\n"
            "  author = {Koopman, Jeroen and Grimme, Stefan},\n"
            "  title = {From {QCEIMS} to {QCxMS}: A Tool to Routinely Calculate {CID} Mass Spectra Using Molecular Dynamics},\n"
            "  journal = {J. Am. Soc. Mass Spectrom.},\n"
            "  volume = {32},\n"
            "  pages = {1735--1751},\n"
            "  year = {2021},\n"
            "  doi = {10.1021/jasms.1c00098}\n"
            "}"
        ),
    ),
}

_FALLBACK_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (r"(?i)\borca(?:\s*v(?:ersion)?\.?\s*6|\s+6(?:\.\d+)?|[-_]?v?6)\b|\bgoat\b", ("orca_v6",)),
    (r"(?i)\borca\b", ("orca",)),
    (r"(?i)\b(?:cfour|c4)\b", ("cfour",)),
    (r"(?i)\brevdsd[-_]?pbep86(?:[-_]?d4)?\b", ("revdsd_pbep86_d4", "dft_d4")),
    (r"(?i)\bdlpno[-_]?led\b|\blocal\s+energy\s+decomposition\b", ("dlpno_led", "orca_v6")),
    (r"(?i)\bdlpno(?:[-_]ccsd\(?t\d*\)?)?\b", ("dlpno_ccsd_t", "orca_v6")),
    (r"(?i)\b[w\u03c9]?b97x[-_]v\b", ("wb97x_v",)),
    (r"(?i)\br2scan[-_]3c\b", ("r2scan_3c", "dft_d4")),
    (r"(?i)\b(?:dft[-_]d4|d4)\b", ("dft_d4",)),
    (r"(?i)\b(?:gfn2(?:[-_]xtb)?|xtb2)\b", ("gfn2_xtb",)),
    (r"(?i)\b(?:gfn[-_]ff|gfnff)\b", ("gfn_ff",)),
    (r"(?i)\b(?:crest|imtd[-_]?gc)\b", ("crest",)),
    (r"(?i)\bmace(?:[-_]off(?:23|24[a-z]?)?)?\b", ("mace_off23",)),
    (r"(?i)\baimnet2?\b", ("aimnet2",)),
    (r"(?i)\bgpu4pyscf\b", ("gpu4pyscf", "pyscf")),
    (r"(?i)\bpyscf\b", ("pyscf",)),
    (r"(?i)\bmultiwfn\b", ("multiwfn",)),
    (r"(?i)\bigm[-_]?h\b", ("igmh", "multiwfn")),
    (r"(?i)\b(?:qtaim|bader)\b", ("qtaim",)),
    (r"(?i)\bnbo(?:[-_\s]?7(?:\.0)?)?\b", ("nbo7",)),
    (r"(?i)\b(?:helgaker|cbs)\b", ("helgaker_cbs",)),
    (r"(?i)\b(?:boys[-_\s]?bernardi|counterpoise|cp[-_]?bsse)\b", ("boys_bernardi_cp",)),
    (r"(?i)\b(?:spcat|spfit|pickett)\b", ("spcat",)),
    (r"(?i)\b(?:colbert[-_\s]?miller|sinc[-_]?dvr|1d[-_]?dvr)\b", ("colbert_miller_dvr",)),
    (r"(?i)\bqrrho\b", ("grimme_qrrho",)),
    (r"(?i)\bsmd\b", ("smd",)),
    (r"(?i)\bgiao\b", ("giao",)),
    (r"(?i)\bsapt(?:0|2\+?)?\b", ("sapt",)),
    (r"(?i)\bqcxms\b", ("qcxms",)),
)


def _try_import_cochem_base_citations() -> Any | None:
    try:
        return importlib.import_module("cochem_base.provenance.citations")
    except Exception:
        return None


def extract_bibtex_keys(bibtex_text: str) -> list[str]:
    """Return ordered unique BibTeX citation keys present in `bibtex_text`."""
    seen: set[str] = set()
    keys: list[str] = []
    for m in _BIBTEX_KEY_RE.finditer(bibtex_text):
        key = m.group(1).strip()
        if key and key not in seen:
            seen.add(key)
            keys.append(key)
    return keys


def _resolve_fallback_methods(method_tokens: Iterable[str]) -> tuple[list[FallbackCitation], list[str]]:
    matched_ids: list[str] = []
    seen_ids: set[str] = set()
    unmatched: list[str] = []

    for raw in method_tokens:
        token = str(raw).strip()
        if not token:
            continue
        direct_key = token.lower().replace("-", "_").replace(" ", "_")
        if direct_key in _BUILTIN_FALLBACK_CATALOG:
            if direct_key not in seen_ids:
                seen_ids.add(direct_key)
                matched_ids.append(direct_key)
            continue
        hit_any = False
        for pattern, targets in _FALLBACK_PATTERNS:
            if re.search(pattern, token):
                hit_any = True
                for tid in targets:
                    if tid in _BUILTIN_FALLBACK_CATALOG and tid not in seen_ids:
                        seen_ids.add(tid)
                        matched_ids.append(tid)
        if not hit_any:
            unmatched.append(token)

    entries = [_BUILTIN_FALLBACK_CATALOG[eid] for eid in matched_ids]
    return entries, unmatched


def generate_citations_bundle(
    method_tokens: Iterable[str],
    out_dir: str | Path,
    *,
    bib_filename: str = "cochem_citations.bib",
    write_summary_md: bool = True,
    force_fallback: bool = False,
) -> dict[str, Any]:
    """Generate `cochem_citations.bib` delegating to `cochem_base.provenance.citations` when installed."""
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    bib_path = out_root / bib_filename
    tokens = [str(t).strip() for t in method_tokens if str(t).strip()]

    base_mod = None if force_fallback else _try_import_cochem_base_citations()
    unmatched: list[str] = []
    tracked_ids: list[str] = []

    if base_mod is not None and hasattr(base_mod, "CitationTracker"):
        backend = "cochem_base.provenance.citations"
        tracker = base_mod.CitationTracker()
        for tok in tokens:
            ok = tracker.register_engine(tok)
            if not ok:
                unmatched.append(tok)
        tracked_ids = list(tracker.get_tracked_engines())
        bib_text = tracker.generate_bibtex_string(deduplicate=True)
        # Ensure pure LF
        bib_text = bib_text.replace("\r\n", "\n").replace("\r", "\n")
        tmp_bib = bib_path.with_suffix(".bib.tmp")
        tmp_bib.write_text(bib_text, encoding="utf-8", newline="\n")
        os.replace(tmp_bib, bib_path)
        summary_path: Path | None = None
        if write_summary_md:
            summary_path = out_root / "references_summary.md"
            md_text = tracker.export_summary_markdown().replace("\r\n", "\n").replace("\r", "\n")
            tmp_md = summary_path.with_suffix(".md.tmp")
            tmp_md.write_text(md_text, encoding="utf-8", newline="\n")
            os.replace(tmp_md, summary_path)
    else:
        backend = "cochem_scribe.manuscript.builtin_fallback"
        entries, unmatched = _resolve_fallback_methods(tokens)
        tracked_ids = [e.engine_id for e in entries]
        header = [
            "%",
            "% CoChem-SCRIBE v1.0 Automated Scientific Citations Bibliography (built-in fallback)",
            "% Install CoChem-BASE to delegate to the full 58+ entry cochem_base.provenance.citations catalog.",
            "%",
            "",
        ]
        body = "\n\n".join(e.bibtex for e in entries)
        bib_text = "\n".join(header) + body + ("\n" if body else "")
        tmp_bib = bib_path.with_suffix(".bib.tmp")
        tmp_bib.write_text(bib_text, encoding="utf-8", newline="\n")
        os.replace(tmp_bib, bib_path)

        summary_path = None
        if write_summary_md:
            summary_path = out_root / "references_summary.md"
            md_lines = [
                "# CoChem-SCRIBE Scientific Provenance & Citations Summary",
                "",
                "| Component | Category | DOI |",
                "|---|---|---|",
            ]
            for e in entries:
                md_lines.append(f"| **{e.name}** | {e.category} | [{e.doi}](https://doi.org/{e.doi}) |")
            md_lines.append("")
            tmp_md = summary_path.with_suffix(".md.tmp")
            tmp_md.write_text("\n".join(md_lines), encoding="utf-8", newline="\n")
            os.replace(tmp_md, summary_path)

    cite_keys = extract_bibtex_keys(bib_text)
    return {
        "backend": backend,
        "bib_path": str(bib_path),
        "bib_sha256": compute_file_sha256(bib_path),
        "summary_md_path": str(summary_path) if summary_path is not None else None,
        "tracked_engines": tracked_ids,
        "cite_keys": cite_keys,
        "entry_count": len(cite_keys),
        "unmatched_tokens": unmatched,
    }


__all__ = [
    "FallbackCitation",
    "extract_bibtex_keys",
    "generate_citations_bundle",
]
