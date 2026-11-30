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

d.add_heading("8. Tebogo: slides 6, 7, 8 and 11 in detail", level=1)
P("Tebogo speaks on slides 6, 7, 8 and 11 (about 3:53 in total) and owns the design basis (Chapter 4). He receives the floor from Mkhonto on slide 6 and from Jeff on slide 11, and hands over to Ngesi after slide 8 and to Jeff after slide 11. For each slide this section gives what is on the screen, where the numbers come from, the calculation in plain steps, a sentence-by-sentence map of the script, a live demonstration he can run, and the questions to expect.")
T([
    ["Slide", "Title", "Time", "Report chapter", "Code (in SAF_Run_Package)", "Result files (results/model)"],
    ["6", "Mass balance", "1:12", "8", "model/safmodel/massbalance.py, run by model/run_increment2.py; Octave: matlab/saf_massbalance_I2.m", "I2_mass_balance, I2_balance_residuals, I2_mass_balance_kpis"],
    ["7", "How the optimisation was achieved", "1:03", "8 (8.8)", "model/safmodel/optimise.py; Octave: matlab/saf_optimum_I2.m", "I2_optimisation_minT, I2_montecarlo_summary, I2_tornado"],
    ["8", "Robust design", "0:35", "8 (8.8.4)", "optimise.py, function robust_T", "I2_robust_optimisation"],
    ["11", "Alternatives, C1 and investment", "1:02", "12, 14, 15, 19", "model/safmodel/scenarios.py (scenario table); economics in run_sensitivity_ch16.py", "CH16_base_case, I1_scenario_results"],
], [1.1, 3.0, 1.1, 1.8, 5.8, 3.8], size=8.5)

d.add_heading("8.1 Slide 6: Mass balance (1:12)", level=2)
P("On the screen: the reconciled mass-balance figure, the chromium distribution figure, the table of rates, and three cards.", italic=True)
d.add_heading("What the work is, in five steps", level=3)
B([
    ("1. The problem. ", "The plant workbook gives the composition of every stream (ore, reductant, quartz, limestone, alloy, slag) but no flow rates. So the flows have to be found from the compositions. This is called data reconciliation."),
    ("2. The unknowns. ", "Five masses per tonne of alloy: ore blend (80 % pellets, 20 % lumpy ore), dry reductant (10 % coke, 54 % anthracite 1, 36 % anthracite 2), quartz, limestone and slag."),
    ("3. The seven equations. ", "Al₂O₃, MgO and CaO: what goes in leaves in the slag. SiO₂: feed = slag + the silica reduced to silicon in the alloy. Cr: feed = alloy + slag. Fe: feed = alloy + slag. C: fixed carbon fed = carbon in alloy + carbon in slag + carbon that leaves as CO taking away the oxygen removed."),
    ("4. Seven equations, five unknowns. ", "The system is over-determined, so there is no exact solution. We found the best one by weighted non-negative least squares (scipy lsq_linear, bounds 0 to infinity). Each equation is divided by its own size so the residuals are relative and every element carries equal weight."),
    ("5. What comes out. ", "The five masses, the residual of each balance (a measure of how consistent the plant data are), the chromium recovery (an output, not an input), the off-gas, and the mass closure."),
])
d.add_heading("The numbers behind the slide", level=3)
T([
    ["Balance", "Feed (kg/t alloy)", "Residual (kg/t)", "Residual (% of feed)"],
    ["Al₂O₃", "354.1", "-5.05", "-1.43"],
    ["MgO", "219.7", "3.21", "1.46"],
    ["CaO", "87.2", "-2.54", "-2.91"],
    ["SiO₂", "401.8", "0.47", "0.12"],
    ["Cr", "579.9", "-1.85", "-0.32"],
    ["Fe", "414.2", "0.78", "0.19"],
    ["C", "354.6", "1.60", "0.45"],
], [3.5, 4.0, 4.0, 4.5])
T([
    ["Stream (per tonne of alloy)", "kg/t", "Existing 393.65 t/d", "C1 454.6 t/d"],
    ["Ore blend", "2 143.6", "843.8 t/d", "974.5 t/d"],
    ["Reductant, dry", "433.4", "170.6 t/d", "197.0 t/d"],
    ["Quartz + limestone (flux)", "366.3", "144.2 t/d", "166.5 t/d"],
    ["Slag", "1 188.0", "467.7 t/d", "540.1 t/d"],
    ["Off-gas (CO + CO₂ + H₂O)", "597.3 Nm³/t", "9 797 Nm³/h", "11 315 Nm³/h"],
], [5.4, 3.0, 4.2, 4.0])
P("Closure: mass in 2 971.6 kg, mass out 2 959.4 kg, closure -0.41 %. Chromium recovery: 504.2 kg of the 579.9 kg Cr fed ends in the alloy, so 86.9 %; 77.5 kg goes to the slag; -1.9 kg is unaccounted for (a slight over-closure, within measurement error).")
d.add_heading("Script, sentence by sentence", level=3)
T([
    ["What Tebogo says", "Where it comes from"],
    ["The plant data give the analyses of every stream but no flows", "Workbook sheets for ore, reductant, flux, alloy and slag have compositions only"],
    ["Seven balances, five unknowns", "build_system() in massbalance.py returns a 7 × 5 matrix A and vector b"],
    ["Weighted non-negative least squares in Python, repeated in MATLAB", "solve() in massbalance.py (lsq_linear); matlab/saf_massbalance_I2.m uses lsqnonneg; crossval_I2.py compares them"],
    ["Closes to -0.41 %, every residual within 3 %", "I2_mass_balance (closure) and I2_balance_residuals (largest is CaO at -2.91 %)"],
    ["2.144 t ore, 0.433 t reductant, 0.366 t flux, 1.188 t slag", "I2_mass_balance_kpis"],
    ["Recovery 86.9 %, not 78", "Recovery = Cr in alloy / Cr in feed; 78 % is the workbook assumption (Assumptions sheet, C19)"],
    ["Daily duties rise 15.5 %, auxiliaries at 105 %", "454.6 / 393.65 = 1.155; with a 10 % design margin (assumption A-22) the utilisation is 1.155 / 1.10 = 105 %, above the 90 % limit of DC-06"],
], [6.3, 10.3], size=9)
d.add_heading("Live demonstration (about 20 seconds)", level=3)
P("Run from the package root. This prints the seven balances and the recovery on screen:")
CODE("""
python3 - <<'EOF'
import sys; sys.path.insert(0, "model")
from safmodel import data_io, massbalance as mb
inp = data_io.load_inputs()
res, eqs, (A, b, names, x) = mb.full_balance(inp)
print("ore %.1f  reductant %.1f  quartz %.1f  limestone %.1f  slag %.1f kg/t" % tuple(x))
for e in eqs:
    print(e["equation"], round(e["feed_kg"], 1), round(e["residual_kg"], 2), round(e["residual_rel_pct"], 2))
print("Cr recovery %.2f %%  closure %.3f %%" % (100*res["Cr_recovery"], res["closure_pct"]))
EOF
""")
P("On Windows, save the lines between the two EOF markers in a file called demo_mb.py and run python demo_mb.py from the package root.", italic=True)
d.add_heading("Questions to expect on this slide", level=3)
T([
    ["Question", "Answer"],
    ["Why least squares and not just solving the equations?", "There are seven equations for five unknowns, and the plant analyses are means with measurement error, so no exact solution exists. Least squares gives the flows that disagree least with all seven balances; the size of the residuals then tells us how good the data are."],
    ["Why is recovery 86.9 % and not 78 %?", "78 % is an assumption in the workbook. The measured analyses close at about 87 %. With 78 % the slag rate would have to be about 2.2 t/t, which no analysis supports. Recovery is an output of the balance, not something we typed in."],
    ["What is not in the balance?", "Dust and fume (not measured), and the minor alloy elements Ti, Mn, P, S and V. Reductant analyses are taken on a dry basis (A-26) and all reduction gas is taken as CO (closed furnace, reducing conditions)."],
    ["Why is your flux rate 0.366 and the earlier figure 0.449?", "The earlier figure was a team estimate. The balance gives 0.366 t/t, and shows the flux was more than the slag needs. The economics now use 0.366 (Chapter 16)."],
    ["What does the 105 % mean?", "At C1 every duty rises 15.5 %. If the existing systems were built with 10 % spare capacity (assumed, not known), they would run at 105 % of design. They would pass criterion DC-06 (90 %) only with at least 28 % spare capacity, so upgrades are allowed for (R30 M)."],
], [5.6, 11.0], size=9)

d.add_heading("8.2 Slide 7: How the optimisation was achieved (1:03)", level=2)
P("On the screen: three step boxes, the optimisation map (required preheat against load factor and power factor), and the Monte Carlo histogram.", italic=True)
d.add_heading("The question and the model", level=3)
P("Question: what is the least intervention that still gives 450 t/d? The hot-charging system is the largest capital item (R200 M), so the objective is to minimise the preheat temperature T.")
B([
    "Production: M = 24 × S × PF × LF / SEC(T), with S = 65 MVA.",
    "Specific energy with hot charging: SEC(T) = SEC₀ - s × (T - T_ref) / 100, with SEC₀ = 3.50 MWh/t, saving s = 0.070 MWh/t per 100 °C (vendor rule of thumb, assumption A-24) and T_ref = 25 °C (ambient, the conservative choice AF-14).",
    "Constraints: M ≥ 450 t/d (DC-14), transformer at or below 65 MVA (DC-01), 0.93 ≤ PF ≤ 0.95 (DC-02), 0.95 ≤ LF ≤ LF_max (the uptime that can be achieved).",
])
P("Worked hand check (this is the closed-form answer the numerical solver is compared against):")
CODE("""
power-limited energy   24 x 65 x 0.95 x 0.972  = 1 440.5 MWh/d
SEC needed for 450 t/d 1 440.5 / 450           = 3.2011 MWh/t
saving needed          3.50 - 3.2011           = 0.2989 MWh/t
temperature rise       0.2989 / 0.070 x 100    = 427.0 degrees
T* = 25 + 427.0                                = 452.0 degrees C
""")
d.add_heading("Three steps (what the three boxes on the slide mean)", level=3)
B([
    ("Step 1, deterministic. ", "Sequential quadratic programming (scipy SLSQP, three starting points) finds PF = 0.95, LF = 0.972, T = 452.0 °C. It agrees with the closed form to 0.0 °C and with MATLAB (crossval_I2.py: 18 of 18)."),
    ("Step 2, Monte Carlo. ", "100 000 samples of the uncertain inputs (assumption A-27): saving s uniform 0.035 to 0.070 MWh/t per 100 °C, achieved preheat triangular 450 / 500 / 550 °C, load factor triangular 0.95 / 0.972 / 0.98, power factor triangular 0.93 / 0.95 / 0.95, cold-charge SEC normal 3.50 ± 0.035 MWh/t (1 % standard deviation). At a design preheat of 500 °C only 9.85 % of samples reach 450 t/d. Production: P5 423.8, P50 438.0, P95 452.9 t/d, mean 438.1 t/d."),
    ("Step 3, robust optimisation. ", "Find the smallest design preheat T_d for which P(M ≥ 450) reaches a stated probability. This is slide 8."),
])
T([
    ["Load factor achieved", "Least preheat for 450 t/d (ambient reference)"],
    ["0.950", "555.5 °C"],
    ["0.960", "508.4 °C"],
    ["0.965", "484.9 °C"],
    ["0.972 (C1)", "452.0 °C"],
    ["0.975", "437.9 °C"],
    ["0.980", "414.3 °C"],
], [5.0, 11.0])
P("Every 0.01 of load factor is worth about 48 °C of preheat. This is the left-hand figure on the slide.")
T([
    ["Input (one at a time, others at base)", "Production at low", "Production at high", "Swing (t/d)"],
    ["Hot-charge saving 0.035 to 0.070", "432.1", "454.8", "22.7"],
    ["Cold-charge SEC ±2 %", "465.1", "444.9", "20.2"],
    ["Load factor 0.95 to 0.98", "444.5", "458.5", "14.0"],
    ["Preheat 450 to 550 °C", "449.8", "459.9", "10.1"],
    ["Power factor 0.93 to 0.95", "445.2", "454.8", "9.6"],
    ["Preheat reference 0 or 25 °C", "457.3", "454.8", "2.5"],
], [7.0, 3.2, 3.2, 3.2], size=9)
d.add_heading("Script, sentence by sentence", level=3)
T([
    ["What Tebogo says", "Where it comes from"],
    ["Least intervention that still meets 450 t/d; minimise the preheat", "Problem O-1 in the header of optimise.py"],
    ["Sequential quadratic programme, checked against a closed-form equation and MATLAB, gives 452 °C", "solve_min_T() and T_closed_form(); I2_optimisation_minT (difference 0.0 °C); saf_optimum_I2.m"],
    ["Monte Carlo, 100 000 samples, only about ten percent of cases reach 450", "monte_carlo(); I2_montecarlo_summary: P(≥ 450) = 0.0985"],
    ["The saving rests on a vendor rule of thumb", "Assumption A-24, source Metso (n.d.); it is the largest line in the tornado"],
    ["Third, a robust optimisation", "robust_T(); I2_robust_optimisation (slide 8)"],
], [6.3, 10.3], size=9)
d.add_heading("Live demonstration (about 10 seconds)", level=3)
CODE("""
python3 - <<'EOF'
import sys; sys.path.insert(0, "model")
from safmodel import data_io, optimise as op
inp = data_io.load_inputs()
S = inp["wb.transformer_capacity"].value
SEC0 = inp["wb.specific_energy_baseline"].value
s = inp["asm.hot_charge_sec_saving_per_100C"].value
for LF in (0.95, 0.96, 0.972, 0.98):
    print("LF", LF, "least preheat", round(op.T_closed_form(0.95, LF, S, SEC0, s, 25.0), 1), "C")
r = op.solve_min_T(S, SEC0, s, 25.0, 0.972)
print("SLSQP: PF %.3f LF %.3f T %.1f C" % tuple(r.x))
print("production at 500 C:", round(op.production(0.95, 0.972, 500, S, SEC0, s, 25.0), 1), "t/d")
EOF
""")
d.add_heading("Questions to expect on this slide", level=3)
T([
    ["Question", "Answer"],
    ["What does 452 °C mean when you design for 500 °C?", "452 °C is the least preheat that meets 450 t/d if every input is at its nominal value. 500 °C leaves a margin of 48 °C. The Monte Carlo study shows that this margin is not enough while the saving is unverified (about 10 % success)."],
    ["Why minimise temperature and not maximise production?", "The brief fixes the target at 450 t/d and the hot-charging system is the largest cost, so the cheapest way to reach the target is the lowest preheat that does it. Maximum production for given limits is problem O-2 in the same module."],
    ["Why is the solver checked against a formula?", "With PF and LF at their upper limits the problem has a closed-form solution, so the numerical optimiser can be tested exactly. They agree to 0.0 °C."],
    ["What is the 0 °C versus 25 °C reference?", "The project's first screening measured the preheat from 0 °C (SEC 3.15, 457 t/d). The verified model measures it from ambient 25 °C (SEC 3.1675, 454.6 t/d), which is the conservative choice. It moves the optimum from 427 °C to 452 °C."],
    ["Where do the Monte Carlo distributions come from?", "Assumption A-27: they are engineering judgement around the plant values, not measured distributions. The result should be read as a risk indicator."],
], [5.6, 11.0], size=9)

d.add_heading("8.3 Slide 8: Robust design (0:35)", level=2)
P("On the screen: the robust-design curve and a table of temperatures.", italic=True)
P("Method: for each candidate design preheat T_d from 400 to 1 000 °C, sample the uncertain inputs (the achieved temperature varies ±50 °C around T_d) and count how often production reaches 450 t/d. The robust design is the smallest T_d whose success probability reaches the required level.")
T([
    ["Case", "T_d for 50 % success", "T_d for 90 % success", "Success at 500 °C"],
    ["Saving unverified, uniform 0.035 to 0.070", "670 °C", "925 °C", "9.8 %"],
    ["Saving verified at about 0.070 by a plant trial", "520 °C", "610 °C", "38.7 %"],
    ["Saving verified at about 0.0525 (75 % of vendor)", "670 °C", "780 °C", "2.6 %"],
], [7.2, 3.0, 3.0, 3.4], size=9)
P("The message in one line: nothing we can build removes the uncertainty about the saving; a plant trial does. If the trial confirms the vendor saving, a preheater designed for about 610 °C gives 90 % success, and every 0.01 of extra load factor lowers the needed preheat by about 48 °C, so uptime and preheating are interchangeable.")
P("Questions to expect:", bold=True)
T([
    ["Question", "Answer"],
    ["So 500 °C is not enough?", "Not with an unverified saving. At 500 °C success is about 10 % if the saving is uncertain and 39 % even if the vendor value is confirmed. This is why the plan has a plant trial at gate G1 before capital is released and why the hot-charging system is sized by feed heat (832 MJ/t), not by one temperature."],
    ["Is 610 °C achievable?", "It is the design value if the full vendor saving is proved. Whether a pellet preheater can deliver it is a vendor and cost question for the next stage; the report allows R200 M for hot charging as an early-stage estimate (-40 % to +40 %)."],
    ["Why is the 90 % column 925 °C if the saving is unverified?", "With the saving anywhere between half and full vendor value, only a very hot feed guarantees 450 t/d in nine cases out of ten. That is not practical, which is why the slide says no practical temperature gives 90 %."],
], [5.6, 11.0], size=9)

d.add_heading("8.4 Slide 11: Alternatives, selected design C1 and investment (1:02)", level=2)
P("On the screen: the table of alternatives and the investment table.", italic=True)
d.add_heading("How the alternatives were generated", level=3)
P("Production is M = 24 × S × PF × LF / SEC, so there are three levers: power factor, load factor and specific energy. Seven alternatives follow (report Chapter 12, Tables 12.1 and 12.2):")
T([
    ["Code", "Alternative", "Mean power", "SEC (MWh/t)", "Production (t/d)", "450 t/d gate"],
    ["E0", "Existing operation (reference)", "55", "3.50", "393.8", "Fail"],
    ["E1", "Raise PF from 0.93 to 0.95", "58.66", "3.50", "402.3", "Fail"],
    ["E2", "E1 plus load factor 0.972", "60.00", "3.50", "411.4", "Fail"],
    ["P1", "Hot charging of sintered pellets at about 500 °C", "55", "3.15", "437.5", "Fail"],
    ["P2", "Hot charging of pre-reduced pellets (40 to 50 % metallisation)", "55", "2.41", "571.9", "Pass"],
    ["C1", "E2 plus P1 (selected)", "60.00", "3.15", "457.1", "Pass"],
    ["C2", "E2 plus P2", "60.00", "2.41", "597.5", "Pass (upper bound)"],
], [1.2, 6.2, 2.0, 2.2, 2.6, 2.4], size=8.5)
P("Production in this table uses the project's first screening basis (preheat measured from 0 °C), so C1 shows 457.1 t/d here and 454.6 t/d in the verified model.")
d.add_heading("How C1 was chosen", level=3)
B([
    "Step 1, mandatory gates first. An alternative that fails a mandatory criterion is not scored. E2 and P1 fail DC-14 (production), P2 and C2 depend on pre-reduction, which would overload the gas, tapping and slag systems and is not the 60 MW brief.",
    "Step 2, weighted matrix (Table 12.3). Criteria and weights: production 25 %, compliance with the 60 MW brief 15 %, capital cost 20 %, technical risk 15 %, impact on existing infrastructure 15 %, technology maturity 10 %. C1 scores 3.65 out of 5, ahead of P2 at 2.35.",
    "Step 3, sensitivity. With the capital-cost weight raised to 35 %, C1 scores 3.43 against 2.03 for P2; with equal weights, 3.67 against 2.17. C1 stays first among the alternatives that pass the gate.",
])
d.add_heading("The investment (R402 M)", level=3)
T([
    ["Package", "Content", "R million"],
    ["WP-A Conductor works", "Rearrange busbars and flexibles to lower reactance by about 20 %, so PF rises from 0.93 to 0.95", "45"],
    ["WP-B Transformer monitoring", "Loading, winding and oil temperature, tap position on the 65 MVA transformers", "25"],
    ["WP-C Controls and metering", "Power-quality meters, electrode baking and slip monitors, hearth temperature", "10"],
    ["WP-D Auxiliary upgrades", "Gas cleaning, slag handling, tapping and cooling, to the C1 duties", "30"],
    ["WP-E Hot-charging system", "Insulated conveyance, hot-rated feed bins, charging equipment, dust control", "200"],
    ["Subtotal", "", "310"],
    ["Contingency, 20 %", "", "62"],
    ["Production lost in the tie-in shutdown", "", "30"],
    ["Total investment", "", "402"],
], [4.6, 9.4, 2.6], size=9)
P("The estimate has an accuracy of about -40 % to +40 %, because it is an early-stage estimate and not supplier quotations.")
d.add_heading("Script, sentence by sentence", level=3)
T([
    ["What Tebogo says", "Where it comes from"],
    ["Seven alternatives from three levers", "Table 12.1 (E0, E1, E2, P1, P2, C1, C2); levers from M = 24 S PF LF / SEC"],
    ["Only two combinations reach 450 t/d, and one, pre-reduction, would overload the gas, tapping and slag systems", "Table 12.2: three alternatives pass the screening (P2, C1, C2). See the wording note below."],
    ["C1 raises PF to 0.95, LF to 0.972 and hot-charges pellets at about 500 °C", "Table 12.1, row C1"],
    ["It ranked first under every weighting", "Table 12.3, with the wording note below"],
    ["Keeps the transformers, shell and electrodes", "Chapters 3, 4 and 14: the brief is an uprate of the existing furnace"],
    ["402 million: 45, 25, 10, 30, 200, 62, 30", "Table 19.1; check: 310 + 62 + 30 = 402"],
    ["Accuracy minus 40 to plus 40 percent", "Chapter 15 (early-stage estimate)"],
], [6.3, 10.3], size=9)
d.add_heading("Two wording points to settle before the presentation", level=3)
B([
    ("\"Only two combinations reach 450 tonnes a day.\" ", "In Table 12.2 three of the seven alternatives pass the production gate: P2 (pre-reduction alone), C1 and C2. Safer sentence: \"Three of the seven reach 450 tonnes a day, but two of them depend on pre-reduction, which would overload the gas, tapping and slag systems and is not the 60 megawatt brief. That leaves C1.\""),
    ("\"It ranked first under every weighting.\" ", "In Table 12.3, E2 scores higher than C1 when the capital-cost weight is raised (3.69 against 3.43) and with equal weights (3.83 against 3.67), but E2 gives only 411 t/d and fails the mandatory production gate, so it is eliminated before weighting. Safer sentence: \"Among the alternatives that pass the production gate, C1 ranked first under every weighting we tested.\""),
])
d.add_heading("Questions to expect on this slide", level=3)
T([
    ["Question", "Answer"],
    ["Why not E2, which scores higher on capital cost?", "E2 gives 411 t/d at the present 3.5 MWh/t. The 450 t/d target is a mandatory gate (DC-14), so E2 cannot be selected however cheap it is."],
    ["Why not pre-reduction (P2 or C2), which gives far more production?", "It moves part of the reduction upstream: it needs a new pre-reduction plant (the highest capital), 40 to 50 % metallisation is above what is proved, and the extra production would overload the gas, tapping and slag systems. It is kept as a longer-term option."],
    ["Why is the weighted score only 3.65 out of 5?", "C1 is a compromise: strong on brief compliance (5) and production (4), average on capital, risk and infrastructure (3). The matrix is preliminary and shows ranking, not absolute quality."],
    ["Where does the R200 M for hot charging come from?", "It is an allowance for pellet handling only (insulated or covered conveyance, hot-rated bins and charging equipment, dust control), not a vendor quotation. It is the largest package and the one a plant trial must justify."],
    ["Is the R402 M reliable?", "It is an early-stage estimate, -40 % to +40 %. The NPV stays positive even if capital is 40 % higher (R1 339 M), and break-even needs a fivefold overrun (about R1 620 M)."],
], [5.6, 11.0], size=9)

d.add_heading("8.5 If Tebogo is asked about the design basis (Chapter 4)", level=2)
B([
    ("What it is. ", "The fixed foundation of the study: the system boundary (the furnace electrical boundary: transformers, secondary circuit, electrodes and furnace), the hierarchy of design data, the scenarios and the acceptance criteria."),
    ("Hierarchy of data (Table 4.2). ", "Rank 1 supervisor-confirmed plant data (the workbook), rank 2 the project brief, rank 3 published literature, rank 4 documented assumptions; values calculated in the study carry their own tag. Where sources conflict, the higher rank governs, and every number carries its tag."),
    ("Scenarios (Table 4.3). ", "A the existing furnace at 55 MW; B the electrical uprate to 60 MW on the same transformers; T the production target: at least 450 t/d, which needs a specific energy of at most 3.06 MWh/t at 55 MW or 3.20 MWh/t at 60 MW."),
    ("Acceptance criteria (Table 4.10). ", "Fifteen criteria, DC-01 to DC-15. The ones the slides lean on: DC-01 transformer apparent power not above 65 MVA; DC-02 power factor not above 0.95; DC-06 cooling-water and auxiliary utilisation not above 90 % of design; DC-14 production at least 450 t/d. Mandatory criteria are applied before any weighting."),
    ("Limits of the data. ", "No secondary voltage or electrode current is measured, so they are estimated (Westly relation) and flagged as such; this is why the report asks for metering at gate G1."),
])

d.add_heading("9. Simphiwe: CAD slides 13 and 14 in detail", level=1)
P("Simphiwe speaks on the two CAD slides (about 1:56 in total): slide 13 (1:12) and slide 14 (0:44). The floor comes from Jeff after slide 12, and goes to Ngesi after slide 14. The CAD geometry is also the geometry of the temperature study that Ngesi presents next (slides 15 and 16, Appendix A of the report). Everything below was rebuilt from a fresh unzip: the CAD, the views and the validation run in about 20 seconds.")
T([
    ["Slide", "On the screen", "Picture files (furnace_cad/images)", "Code (furnace_cad)", "Report"],
    ["13", "Section A-A drawing (open cut through the axis and electrode 1) and the quarter-cut render", "view_section_open_cut.png, iso_open_cut_quarter.png, furnace_drawing_sheet.png", "params.py, build_cad.py, render_iso.py", "Appendix A (A.1 to A.3), Figures A.1 and A.2"],
    ["14", "Top, side and bottom views with dimensions in metres", "view_top.png, view_side.png, view_bottom.png", "drawings.py", "Appendix A, Figure A.1"],
], [1.1, 5.2, 4.6, 3.0, 2.7], size=8.5)

d.add_heading("9.1 How the CAD model was made, in six steps", level=2)
B([
    ("1. Source. ", "We had a SolidWorks screenshot of the furnace with no dimensions. Dimensions were taken from the plant data and the design basis where they exist, and otherwise scaled from the proportions of the picture, anchored on the shell diameter."),
    ("2. One parameter file. ", "params.py holds every dimension, and each one has a tag: DATA (plant data or design basis), DERIVED (calculated from DATA), PICTURE (scaled from the screenshot) or ASSUMED (engineering assumption). Nothing is typed anywhere else."),
    ("3. 3D model. ", "build_cad.py builds the model in CadQuery (Python). The steel shell is a cylinder. The lining is a solid block from which the hearth cavity is cut. The roof is a slab with holes for the electrodes. Each of the three electrodes has a stub through the roof, an angled foot (built with the oblique() function) and a vertical hollow tube above the support plate. Two tap pipes leave the shell near the hearth floor. In total there are 21 bodies."),
    ("4. The revolve cut. ", "The cavity is a half-profile (radius 0 to 5.44 m, height 0 to 7.5 m) revolved 360 degrees about the furnace axis and subtracted from the lining block. This is the same operation as a Revolved Cut in SolidWorks."),
    ("5. Check. ", "The model checks itself: the volume of the lining in the CAD model is 616.1526 m³ and the analytic volume of the same revolve is 616.1526 m³ (they agree to 1e-16). This proves the revolve cut is built correctly."),
    ("6. Outputs from the same parameters. ", "build_cad.py exports the files. drawings.py draws the section, top, side and bottom views from the same parameters, and render_iso.py renders the isometric and the quarter-cut view. Change a value in params.py, run run_all.py, and every file and every view is rebuilt."),
])
d.add_heading("9.2 The dimensions, and how much of each is data", level=2)
T([
    ["Dimension", "Value", "Tag", "Source or note"],
    ["Shell inner diameter", "13.70 m", "DATA", "Chapter 3, existing furnace configuration"],
    ["Hearth diameter (cavity)", "10.88 m (radius 5.44 m)", "DATA", "Chapter 3"],
    ["Lining thickness", "1.41 m", "DERIVED", "(13.70 - 10.88) / 2"],
    ["Electrode diameter", "1.55 m", "DATA", "Design basis A-16, Søderberg electrode"],
    ["Pitch circle diameter", "4.19 m", "DATA", "Design basis A-19: pitch circle ratio 2.70 × 1.55 m"],
    ["Cavity height (hearth floor to roof)", "7.50 m", "PICTURE", "Scaled from the screenshot"],
    ["Roof slab, steel shell thickness", "0.60 m, 0.03 m", "ASSUMED", ""],
    ["Metal pad, slag top, burden stock line (above the hearth floor)", "0.50 m, 2.20 m, 6.00 m", "ASSUMED", "Used in the sectional views and the thermal model"],
    ["Electrode tip height", "1.50 m above the floor", "ASSUMED", "Immersed in the slag layer"],
    ["Support plate", "9.60 m diameter, 0.50 m thick", "PICTURE", "0.70 of the shell diameter"],
    ["Stub height, tube offset, tube length, tube wall", "1.00 m, 1.20 m, 8.00 m, 0.20 m", "PICTURE", "Hollow electrode casing in the screenshot"],
    ["Tap pipes", "1.20 m outer, 0.80 m bore, 2.00 m projection, axis 0.30 m above the floor", "PICTURE", ""],
    ["Electrode angles in plan", "0, 120 and 240 degrees", "PICTURE", "Three-phase symmetry"],
    ["Tap pipe angles in plan", "-145 and -35 degrees", "PICTURE", ""],
    ["Overall height", "19.04 m", "DERIVED", "Bottom of the floor to the top of the electrode tubes"],
], [5.2, 4.6, 2.0, 4.8], size=8.5)

d.add_heading("9.3 Slide 13 (1:12): script, sentence by sentence", level=2)
T([
    ["What Simphiwe says", "Where it comes from"],
    ["We rebuilt the furnace from the SolidWorks screenshot as a parametric CAD model", "build_cad.py; every value in params.py"],
    ["Shell, lining, roof, three electrodes with angled feet and two tap pipes", "The 21 bodies named in the STEP assembly (furnace_assembly.step)"],
    ["A true revolve cut: a cylinder of lining cut by the revolved half-profile, radius 5.44 m, height 7.5 m", "build_cad.py (cavity revolved 360 degrees and cut from the lining); R_hearth = 5.44, H_cavity = 7.5"],
    ["Left view: open cut through the axis and electrode 1. Right view: a quarter removed", "view_section_open_cut.png (Section A-A) and iso_open_cut_quarter.png"],
    ["Only four values are plant data; the others are estimates marked with an asterisk", "Tags in params.py (see Section 9.2); the asterisks are drawn on the views"],
    ["Replaced in one parameter file", "params.py; run run_all.py to rebuild"],
    ["Exported as a STEP assembly, STL files and a DXF of the half-section", "furnace_assembly.step, furnace_solid.step, furnace_open_cut_quarter.step, .stl files, revolve_cut_profile_half_section.dxf in cad_files"],
], [6.3, 10.3], size=9)

d.add_heading("9.4 Slide 14 (0:44): script, sentence by sentence", level=2)
T([
    ["What Simphiwe says", "Where it comes from"],
    ["Top, side and bottom views with dimensions in metres", "view_top, view_side, view_bottom (PNG, PDF and SVG), made by drawings.py"],
    ["Electrodes at 0, 120 and 240 degrees on a pitch circle of 4.19 m", "e_angles and PCD in params.py"],
    ["Tap pipes at minus 145 and minus 35 degrees", "tap_angles in params.py"],
    ["Each electrode has a stub through the roof, an angled foot and a vertical tube above the support plate", "Electrode construction in build_cad.py"],
    ["Drawn from the same parameters as the 3D model, so entering the SolidWorks dimensions rebuilds every view and file", "params.py is the only input of build_cad.py, drawings.py and render_iso.py"],
    ["Ngesi will now explain the temperature study that uses this geometry", "thermal_run.py reads the same params.py (hearth radius, levels, electrode)"],
], [6.3, 10.3], size=9)

d.add_heading("9.5 Live demonstration (about 20 seconds)", level=2)
CODE("""
cd furnace_cad
python3 build_cad.py        # builds the 21 bodies, exports the files, prints the lining volume check
python3 drawings.py         # redraws the top, side, bottom and section views
python3 render_iso.py       # redraws the isometric and quarter-cut render (about 13 seconds)
""")
P("To show that the model is parametric: open params.py, change one PICTURE value (for example L_tap from 2.00 to 3.00, the tap pipe projection), save, and run the three commands again. The bounding box in the printout and the views change. Change it back afterwards.")
P("Needs cadquery (pip install cadquery). If it will not install, show the pictures in furnace_cad/images and open the STEP files in SolidWorks instead.", italic=True)
d.add_heading("To open the geometry in SolidWorks", level=3)
B([
    "File, Open, furnace_cad/cad_files/furnace_assembly.step: the full assembly with named bodies.",
    "furnace_open_cut_quarter.step: the same model with a quarter removed.",
    "To rebuild the revolve cut yourself: start a new part, open a sketch on the Front plane, insert revolve_cut_profile_half_section.dxf (the half-section, radius against height, in metres), and use Revolved Cut about the vertical centreline through 360 degrees.",
    "To use it in COMSOL: import furnace_solid.step; Table A.2 of the report lists the physics set-up.",
])
d.add_heading("9.6 Questions to expect on the CAD slides", level=2)
T([
    ["Question", "Answer"],
    ["Is this the real furnace?", "It is a reconstruction. The screenshot has no dimensions, so the shell, hearth, electrode and pitch circle come from plant data and the design basis, and the rest are estimates marked with an asterisk and tagged PICTURE or ASSUMED. If the real SolidWorks dimensions are entered in params.py, everything is rebuilt."],
    ["Why use Python and not SolidWorks?", "A script makes the model parametric, repeatable and checkable (the volume check), and it feeds the temperature model directly. The STEP files open in SolidWorks, so the geometry is not locked into our tools."],
    ["What is a revolve cut?", "A 2D half-profile is spun 360 degrees about an axis and subtracted from a solid. Here the half-profile of the hearth cavity is spun about the furnace axis and cut out of the lining block, leaving the hearth."],
    ["How do you know the CAD is correct?", "The lining volume from the CAD model equals the analytic volume of the revolve (616.1526 m³ against 616.1526 m³). We did not do a clash or interference check between bodies, and the electrode and tap pipe details are scaled from a picture."],
    ["Why are the electrodes at 0, 120 and 240 degrees?", "A three-phase furnace has three electrodes spaced equally on the pitch circle, 4.19 m in diameter, so the electrode axes are 2.095 m from the furnace centre."],
    ["Did you use COMSOL?", "No. COMSOL was not available. The geometry imports into COMSOL as a STEP file, and the report lists the set-up. We solved the temperature field in our own finite-volume solver, with the same geometry."],
    ["What did you use the CAD for besides the pictures?", "As the geometry of the temperature study: the hearth radius (5.44 m), the levels (metal 0.5 m, slag 2.2 m, stock line 6.0 m), the electrode diameter and tip height. The model gave 2.74 MW of Joule heat per electrode and a 500 °C isotherm at 9.94 m on the axis."],
], [5.6, 11.0], size=9)
d.add_heading("Wording point to settle before the presentation", level=3)
P("The script says \"only four values are plant data: the shell, the hearth, the electrode and the pitch circle\". In params.py the shell and hearth come from the plant data (Chapter 3), but the electrode diameter comes from the design basis (A-16) and the pitch circle of 4.19 m is calculated from an assumed ratio of 2.70 electrode diameters (A-19). Safer sentence: \"Only four values come from the plant data and the design basis: the shell at 13.70 metres, the hearth at 10.88, the electrode at 1.55 and the pitch circle at 4.19. All other values are estimates marked with an asterisk.\"")

d.add_heading("10. Open points to settle before the presentation", level=1)
B([
    "Run saf_dashboard once in MATLAB and keep the picture it produces.",
    "Chapter 10 of the compiled report still carries earlier figures (power factor 0.923, 374 t/d) while Chapters 8, 9 and 16 use PF 0.95 and 454.6 t/d. Agree with the compiler which figures the lecturer will see, and quote the verified ones.",
    "Chapters 11 and 12 quote 457 t/d; the verified model gives 454.6 t/d. Be ready to explain this (Section 6).",
    "Tebogo: settle the two wording points in Section 8.4 (three alternatives pass the production gate; C1 ranks first among those that pass the gate).",
    "Simphiwe: settle the wording point in Section 9.6 (which of the four CAD dimensions are plant data).",
    "Practise Steps 1 to 6 once on the laptop that will be used, from a fresh unzip.",
])

d.save(out)
print("saved", out)
