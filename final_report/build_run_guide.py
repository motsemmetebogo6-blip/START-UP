#!/usr/bin/env python3
"""Builds the lecturer demonstration guide (Word)."""
import sys
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Pt, Cm, RGBColor

out = sys.argv[1]
d = Document()
sec = d.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
for a in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, a, Cm(2.2))
st = d.styles["Normal"]
st.font.name = "Arial"
st.font.size = Pt(11)
st.element.rPr.rFonts.set("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia", "Arial")
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.25
for name, size in (("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11.5)):
    h = d.styles[name]
    h.font.name = "Arial"
    h.font.size = Pt(size)
    h.font.bold = True
    h.font.color.rgb = RGBColor(0, 0, 0)
    h.element.rPr.rFonts.set("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}ascii", "Arial")
    h.element.rPr.rFonts.set("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}hAnsi", "Arial")
    h.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10)
    h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True


def P(text="", bold=False, italic=False, align=None, size=None):
    p = d.add_paragraph()
    r = p.add_run(text)
    r.bold, r.italic = bold, italic
    if size:
        r.font.size = Pt(size)
    if align:
        p.alignment = align
    return p


def B(items, style="List Bullet"):
    for it in items:
        p = d.add_paragraph(style=style)
        if isinstance(it, tuple):
            r = p.add_run(it[0])
            r.bold = True
            p.add_run(it[1])
        else:
            p.add_run(it)
        p.paragraph_format.space_after = Pt(2)


def CODE(lines):
    for ln in lines.strip("\n").split("\n"):
        p = d.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.left_indent = Cm(0.4)
        pPr = p._p.get_or_add_pPr()
        pPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="F2F2F2"/>'))
        r = p.add_run(ln if ln else " ")
        r.font.name = "Courier New"
        r.font.size = Pt(9.5)
    d.add_paragraph().paragraph_format.space_after = Pt(2)


def T(rows, widths, header=True, size=9.5):
    t = d.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"
    t.autofit = False
    for j, col in enumerate(t.columns):
        col.width = Cm(widths[j])
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.width = Cm(widths[j])
            c.text = ""
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run(val)
            r.font.size = Pt(size)
            if header and i == 0:
                r.bold = True
                c._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="E7E6E6"/>'))
    d.add_paragraph().paragraph_format.space_after = Pt(2)


def STEP(n, title, say=None):
    d.add_heading(f"Step {n}: {title}", level=2)


# ------------------------------------------------------------------------------------------------
t = P("Lecturer Demonstration Guide", bold=True, size=22, align=WD_ALIGN_PARAGRAPH.CENTER)
P("How to run the models of the SAF scale-up project, step by step, and how to explain how the work was done",
  align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
P("MPG 118S: Design and scale-up of a closed ferrochrome submerged arc furnace from 55 MW to 60 MW on 65 MVA transformers",
  italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=10)

d.add_heading("1. The short answer to give first", level=1)
P("If the lecturer says \"run your models\", say this and then start at Step 1:")
B([
    "Everything is in one folder, SAF_Run_Package, and every command is run from that folder.",
    "The reference model is in Python (package safmodel). It was repeated independently in MATLAB/Octave, and the two agree (104 of 104 electrical comparisons, 18 of 18 mass-balance and optimisation comparisons).",
    "The same calculations are also in a live Excel workbook, a Power BI dashboard, and a CAD and thermal model of one electrode.",
    "Every input carries a provenance tag: SUPPLIED (plant data), LITERATURE, ASSUMED, CALIBRATED, DERIVED or TARGET. The report never presents an assumption as plant data.",
])
P("The whole core run takes under 30 seconds. It was tested from a fresh unzip while preparing this guide.", italic=True)

d.add_heading("2. What you need on the laptop", level=1)
T([
    ["Tool", "Needed for", "Required?"],
    ["Python 3.10 to 3.13", "Reference model, tests, mass balance, optimisation, economics", "Yes"],
    ["GNU Octave or MATLAB", "Independent cross-validation of the numbers", "Recommended (the scripts were run in Octave 8.4)"],
    ["Excel", "SAF_Engineering_Model.xlsx with live formulas", "Recommended"],
    ["Power BI Desktop", "Dashboard (5 pages)", "Optional; screenshots are in the report, Appendix B"],
    ["SolidWorks (or any STEP viewer)", "CAD files and open cut", "Optional; images are in the report, Appendix A"],
], [4.2, 8.0, 4.4])

d.add_heading("3. Step by step", level=1)

STEP(0, "Unzip and open a terminal in the right folder")
P("Unzip SAF_Run_Package.zip anywhere. Open a terminal (Command Prompt, PowerShell or Terminal) and go into the folder so that README_RUN.md is visible there. All paths in the scripts are relative to this folder.")
CODE("""
cd SAF_Run_Package
dir          (Windows)        ls          (Linux, macOS)
""")
P("What to say: \"All scripts read the plant workbook and the input file in this folder and write their results to the results folder, so nothing depends on our computers.\"", italic=True)

STEP(1, "Install the Python packages (once)")
CODE("""
pip install -r requirements.txt
""")
P("If cadquery fails to install, ignore it. It is only needed to rebuild the CAD files. Everything else, including the thermal solver, runs without it (see Step 9).")

STEP(2, "Run the tests")
CODE("""
python3 -m pytest -q model/tests
""")
P("Expected: 7 passed. On Windows use python instead of python3.")
P("What to say: \"The tests check the electrical relations and that the model reproduces the plant numbers before any scenario is run.\"", italic=True)

STEP(3, "Electrical model and check against the team's chapters")
CODE("""
python3 model/run_increment1.py
""")
P("Expected last lines: Scenarios evaluated: 8; verification: 47/52 reproduced, followed by five lines starting DIFFERS. This is correct and intended. Explain it like this:")
T([
    ["Item that differs", "Team figure", "Model", "Why (tag in the output)"],
    ["C1 production, preheat measured from 25 °C", "457.1 t/d", "454.6 t/d", "AF-14: the team measured the preheat from the existing feed temperature; measured from ambient the production is lower, which is the conservative choice"],
    ["C1 apparent power on load", "63.2 MVA", "64.98 MVA", "AF-03: 63.2 MVA is the mean value; the transformers carry 64.98 MVA while on load (99.97 % of 65 MVA)"],
    ["Secondary voltage", "312 V", "292 V", "AF-04: 312 V is the value from the earlier power factor of 0.846"],
    ["Electrode current", "120.5 kA", "128.3 kA", "AF-04: same reason"],
    ["Current density", "6.38 A/cm²", "6.80 A/cm²", "AF-04: same reason"],
], [4.3, 2.3, 2.0, 8.0], size=9)
P("What to say: \"We did not force the model to agree with the earlier chapters. Where it disagrees, the audit tag explains why, and the report uses the model value.\"", italic=True)

STEP(4, "Mass balance, optimisation and Monte Carlo")
CODE("""
python3 model/run_increment2.py
""")
P("Expected (about 10 seconds):")
B([
    "Mass balance: ore 2143.6, reductant 433.4, quartz 218.6, limestone 147.7, slag 1188.0 kg per tonne of alloy; Cr recovery 86.95 %; closure -0.407 %.",
    "Optimum T* = 452.0 °C (LF 0.972, ambient reference); the numerical optimiser (SLSQP) and the closed-form solution differ by 0.00 °C.",
    "Monte Carlo: P(≥ 450 t/d) = 0.098; P5 / P50 / P95 of the required temperature = 423.8 / 438.0 / 452.9 °C.",
])
P("What to say: \"Seven mass balances for five unknown stream masses is over-determined, so we solved it as non-negative least squares. The residuals are within 3 % of every species fed, so the plant data are consistent. The chromium recovery comes out at 86.9 %, not the 78 % assumed in the data.\"", italic=True)

STEP(5, "Economics and sensitivity")
CODE("""
python3 model/run_sensitivity_ch16.py
""")
P("Expected: base case production 454.8 t/d, NPV R1 479 M, IRR 68.7 %, payback 1.46 years; the team's own basis reproduces R1 562 M (the report states about R1 540 M); top NPV drivers are alloy price, hot-charge saving, exchange rate and discount rate; break-even alloy price US$734/t and break-even capital about R1 622 M.")
P("What to say: \"One variable at a time, with the others fixed. The project stays profitable in every case, but three single deviations make the 450 t/d target fail, so the production target, not the economics, is the binding requirement.\"", italic=True)

STEP(6, "Repeat it independently in MATLAB or Octave")
P("Start MATLAB (or octave-cli) with the package root as the current folder, then type:")
CODE("""
addpath('matlab')
saf_electrical_I1()
saf_massbalance_I2()
saf_optimum_I2()
saf_npv_ch16()
""")
P("Then compare with Python from the normal terminal:")
CODE("""
python3 model/crossval_I1.py      # expect: 104 comparisons, 0 failures, worst relative difference about 3e-15
python3 model/crossval_I2.py      # expect: 18 comparisons, 0 failures, worst about 1e-4 (in the optimum)
""")
P("What to say: \"The MATLAB scripts read the same numeric input files but use their own code (lsqnonneg, fzero), so agreement is a real independent check, not the same code run twice.\"", italic=True)
P("Be honest about two points: the scripts were run in GNU Octave 8.4 because MATLAB itself was not available, and the plotting part of saf_dashboard.m was only tested for its data-reading step (saf_dashboard('dry')). Run saf_dashboard once in MATLAB before the presentation.", bold=False)

STEP(7, "Excel workbook (live formulas)")
P("Open deliverables/SAF_Engineering_Model.xlsx. Sheets: README, Inputs, MassBalance, Electrical, Optimisation, Verification.")
B([
    "Go to Inputs. Every parameter has a unit and a provenance (SUPPLIED, ASSUMED, CALIBRATED, LITERATURE, TARGET).",
    "Live demonstration: change the power factor from 0.95 to 0.93 (or the alloy price) and watch the Electrical and Optimisation sheets recalculate. At PF 0.93 the 60 MW mean power is no longer reached on the 65 MVA transformers.",
    "The Verification sheet compares the Excel values with the Python model.",
])

STEP(8, "Power BI dashboard")
B([
    "Open Power BI Desktop, Get Data, Excel workbook, choose powerbi/SAF_PowerBI_Dataset.xlsx and load all tables.",
    "Create the three relationships (the build guide in the submission ZIP lists them), paste the measures from SAF_measures.dax and apply SAF_theme.json.",
    "The five pages are: baseline against the selected design, transformer and electrical loading, mass balance and metallurgy, optimisation and robustness, model verification and data provenance. Screenshots of each page are in Appendix B of the report.",
])
P("The dashboard has no typed numbers: every value comes from the verified model through the dataset.", italic=True)

STEP(9, "CAD and thermal model of the electrode")
P("Option A, no CAD software needed (thermal model only):")
CODE("""
cd furnace_cad
python3 thermal_run.py
""")
P("Option B, rebuild the CAD files, views and thermal model (needs cadquery):")
CODE("""
cd furnace_cad
python3 run_all.py
""")
P("Expected thermal results: Joule heat about 2.74 MW per electrode, 500 °C isotherm at about 9.94 m on the axis. The independent Octave check is octave_check() run inside furnace_cad.")
P("To open the geometry in SolidWorks: File, Open, furnace_cad/cad_files/furnace_assembly.step (named bodies) or furnace_open_cut_quarter.step (revolve cut). The half-section sketch is revolve_cut_profile_half_section.dxf. All dimensions are in metres and each is tagged DATA, DERIVED, PICTURE or ASSUMED in furnace_cad/params.py; change one value there and run run_all.py to rebuild everything.")
P("Be clear that this is a single-electrode axisymmetric finite-volume model of the type that is set up in COMSOL. No COMSOL .mph file was produced; Table A.2 of the report lists the set-up for it.", bold=True)

d.add_heading("4. Quick reference: commands and expected results", level=1)
T([
    ["Command", "Expected result"],
    ["python3 -m pytest -q model/tests", "7 passed"],
    ["python3 model/run_increment1.py", "8 scenarios; 47/52 reproduced; 5 DIFFERS lines, all explained"],
    ["python3 model/run_increment2.py", "Cr recovery 86.95 %; T* = 452.0 °C; P(≥450 t/d) = 0.098"],
    ["python3 model/run_sensitivity_ch16.py", "NPV R1 479 M; IRR 68.7 %; payback 1.46 y; break-even US$734/t"],
    ["python3 model/crossval_I1.py", "104 comparisons, 0 failures"],
    ["python3 model/crossval_I2.py", "18 comparisons, 0 failures"],
    ["cd furnace_cad; python3 thermal_run.py", "2.74 MW per electrode; 500 °C isotherm at 9.94 m"],
], [7.6, 9.0])
P("Key results to quote: C1 = 60 MW mean power at PF 0.95 and load factor 0.972, plus hot charging at 500 °C; production 454.6 t/d (target 450); transformer loading 64.98 MVA on load; chromium recovery 86.9 %; least preheat 452 °C and about 610 °C for a robust design; investment R402 M.")

d.add_heading("5. How we did the work (explain it in this order)", level=1)
d.add_heading("5.1 Start from the data and say what each number is", level=2)
P("The governing source is the supervisor's Ferrochrome Data Workbook. Every input in the model (157 in model/inputs/model_inputs.csv) carries a provenance tag, so the reader can see what is measured, what is literature, and what is assumed. Where a value is missing (for example the electrode current and secondary voltage) we estimated it and labelled it as an estimate.")
d.add_heading("5.2 Frame the problem correctly", level=2)
P("The furnace is power-limited, not capacity-limited. The 65 MVA transformers are fixed, so the mean power is rating × power factor × load factor. This is why \"60 MW\" has two meanings, 60 MW while on load and 60 MW averaged over time, and why the design needs PF 0.95 and load factor 0.972 together (Chapters 2, 4 and 10).")
d.add_heading("5.3 Check the existing condition before changing anything", level=2)
P("Chapter 7 reproduces the plant's 393.65 t/d and 3.5 MWh/t from the data (within 0.04 %), and checks the data set for consistency. This gives a trusted baseline.")
d.add_heading("5.4 Balances", level=2)
B([
    ("Mass balance (Chapter 8). ", "Seven element and oxide balances for five unknown stream masses, solved by non-negative least squares. Closure -0.41 %, chromium recovery 86.9 % (the data assumed 78 %), ore 2.14 t/t, reductant 0.433 t/t, flux 0.366 t/t."),
    ("Energy balance (Chapter 9). ", "The 3.50 MWh/t divides into 2.90 MWh/t of process heat, 0.15 MWh/t of electrical loss and 0.46 MWh/t of thermal loss. Hot charging returns heat from the feed: pellets at 500 °C return 712 MJ/t."),
    ("Electrical analysis (Chapter 10). ", "Transformer loading, secondary current and voltage, power factor and losses."),
])
d.add_heading("5.5 Generate alternatives and choose by a weighted matrix", level=2)
P("Chapter 12 generates alternatives (full electrical uprate, lower specific energy through hot charging, and combinations), screens them against the mandatory criteria, and scores them. C1, the 60 MW electrical uprate combined with hot charging, wins and meets every mandatory gate.")
d.add_heading("5.6 Optimise and test for robustness", level=2)
P("Production at 60 MW depends on the hot-charge temperature. We found the least preheat that meets 450 t/d (452 °C) with a numerical optimiser and checked it against the closed-form solution. Then we propagated the uncertain inputs through 100 000 Monte Carlo samples, which showed that 500 °C meets the target in only about 10 % of cases if the vendor's saving is unverified. A chance-constrained design needs about 610 °C. This is why the report asks for a plant trial before capital is released.")
d.add_heading("5.7 Economics and sensitivity", level=2)
P("Chapters 15 and 16: incremental revenue, operating cost, investment of R402 M, NPV over 15 years at 12 %, and a one-variable-at-a-time sensitivity with a tornado chart. The updated base NPV is R1 479 M, about R80 M below the earlier R1 540 M, because the production estimate is now conservative.")
d.add_heading("5.8 Verify everything a second way", level=2)
B([
    "Automated tests (7).",
    "Independent MATLAB/Octave scripts (104 of 104 and 18 of 18 comparisons).",
    "A live Excel workbook with a Verification sheet.",
    "A Power BI dashboard fed from the same verified data.",
    "Hand checks in the report (for example S = P / PF = 64.98 MVA at 60 MW mean).",
])
d.add_heading("5.9 Look at the geometry and the temperatures", level=2)
P("A parametric CAD model of the furnace (shell, hearth, lining, electrodes) with an open cut, and a finite-volume temperature model of one electrode with a skin-effect Joule source, set up the way a COMSOL study is set up. It is a check on where the heat is generated and where the baking zone lies, not a replacement for plant measurements.")
d.add_heading("5.10 Risk, implementation and limits", level=2)
P("Chapters 17 to 19 give the risk register, the scope packages, the schedule over 26 months with decision gates G1 to G4, and the monitoring plan. State the limits openly: electrode current, voltage and temperatures are estimates; the thermal model is a single-electrode cell; the hot-charging saving rests on a vendor rule of thumb and must be proved on the plant.")

d.add_heading("6. Questions the lecturer is likely to ask", level=1)
T([
    ["Question", "Answer"],
    ["Why is your production 454.6 t/d in some places and 457 t/d in others?", "457 t/d measures the preheat from the existing feed temperature. The verified model measures it from ambient (25 °C), which is conservative: 454.6 t/d. Chapters 11 and 12 still quote 457 t/d from the earlier basis."],
    ["Why not just raise the transformer rating?", "The brief fixes the 65 MVA transformers. The design therefore works through power factor, load factor and specific energy."],
    ["Why 0.95 power factor and 0.972 load factor?", "At PF 0.95 the 65 MVA transformers carry 64.98 MVA on load at 60 MW mean power only if the load factor is 0.972 (65 × 0.95 × 0.972 = 60.02 MW). Below PF 0.95 the transformers overload."],
    ["Your chromium recovery is 86.9 %, the data say 78 %. Which is right?", "The balance of the supplied ore, flux, alloy and slag data closes only at about 87 %. 78 % would need a slag rate of about 2.2 t/t, which the plant data contradict. We treat 86.9 % as derived and ask for confirmation by sampling."],
    ["Is the thermal model COMSOL?", "No. It is our own finite-volume solver for one electrode, verified against an analytic solution (relative error 3.5 × 10⁻⁸) and an independent Octave solver. The CAD files import into COMSOL and Table A.2 lists the set-up. No .mph file was produced."],
    ["Did you run it in MATLAB?", "The scripts were run in GNU Octave 8.4, using only functions common to both. The plotting part of the dashboard script was not run in MATLAB itself."],
    ["What is assumed, not measured?", "Electrode current, secondary voltage, current density and electrode temperatures (Westly constant, material data), the 132 kV supply, auxiliary design margins and the hot-charging saving. They are tagged ASSUMED or LITERATURE and varied in the sensitivity chapter."],
    ["Why does 500 °C preheat not guarantee 450 t/d?", "The saving per 100 °C is a vendor rule of thumb. If only half is achieved, production falls to about 432 t/d. This is the largest technical uncertainty and is why Gate G1 is a plant trial."],
    ["What changes the recommendation?", "Three single deviations make the 450 t/d target fail: half the hot-charging saving, a load factor staying at 0.95, or a power factor staying at 0.93. The economics stay positive in every case tested."],
], [5.6, 11.0], size=9)

d.add_heading("7. If something goes wrong during the demonstration", level=1)
T([
    ["Problem", "Fix"],
    ["python3 not found (Windows)", "Use python instead of python3."],
    ["ModuleNotFoundError", "Run pip install -r requirements.txt again from the package root."],
    ["cadquery will not install", "Skip run_all.py; run cd furnace_cad then python3 thermal_run.py. The CAD pictures are already in furnace_cad/images."],
    ["File not found", "You are in the wrong folder. Go to the folder that contains README_RUN.md and run the command again."],
    ["Octave or MATLAB cannot find saf_electrical_I1", "Make the package root the current folder and run addpath('matlab') first."],
    ["A number differs from the report in the last digit", "Compare with the table in Section 4. Results are written to results/model and are the same as the report within rounding."],
    ["The lecturer asks for a different input", "Change it in Excel (Inputs sheet) and show the recalculation, or edit furnace_cad/params.py and run run_all.py for the geometry."],
], [6.0, 10.6], size=9)

d.add_heading("8. Open points to settle before the presentation", level=1)
B([
    "Run saf_dashboard once in MATLAB and keep the picture it produces.",
    "Chapter 10 of the compiled report still carries earlier figures (power factor 0.923, 374 t/d) while Chapters 8, 9 and 16 use PF 0.95 and 454.6 t/d. Agree with the compiler which figures the lecturer will see, and quote the verified ones.",
    "Chapters 11 and 12 quote 457 t/d; the verified model gives 454.6 t/d. Be ready to explain this (Section 6).",
    "Practise Steps 1 to 6 once on the laptop that will be used, from a fresh unzip.",
])

d.save(out)
print("saved", out)
