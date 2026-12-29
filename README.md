# Improvement of "Analysis of the impact of robotic systems on employment in the European Union" (Jäger, Moll, Som, Zanker, Kinkel and Lichtner)

Final report for the European Commission, DG CONNECT, Publications Office of the European Union, 2015. The version used is the final report, and its 2012 data update of March 2016.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the report
by the census project, for the main regression of the report (Table 4-3, the standardized coefficient on intensive robot use in the regression of the
logarithm of positive employment growth). **It holds code and no result.** The firm-level survey data are not public, so the code has been run only on
made-up files, and no result was compared with the report. **It has never run on the authors' data.**
Everything is in `improved/`. It holds none of the authors' materials and no data.

## Where to get the original materials

- **The report**: https://doi.org/10.2759/516348 (Publications Office of the European Union, 2015). No code and no data of the authors were found for it.
  Section 2 of the report lists the places searched.
- **The 2012 data update** (March 2016): https://publica.fraunhofer.de/handle/publica/298206.
- **The European Manufacturing Survey 2009** (firm-level records of seven countries): held by the survey's consortium, which Fraunhofer ISI coordinates.
  Neither report says how outside researchers can obtain the records. The code needs one firm file with the items listed in sections 3 and 5 of the report;
  the survey weights (TableAnnex 1 of the report) come with the file or are left out.

## Running

Python 3 with numpy, pandas and scipy (statsmodels for the tests). From `improved/`:

    python3 test/run_tests.py code <scratch folder>    # nine checks on made-up files
    python3 test/planted.py code <scratch folder>      # six errors planted in copies of the code; each must fail

The command for a holder of the data is in `improved/README.md`.
