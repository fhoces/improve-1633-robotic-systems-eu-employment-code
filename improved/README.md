# Code for Table 4-3, written from the report

The study is "Analysis of the impact of robotic systems on employment in the European Union" (Jäger, Moll, Som, Zanker, Kinkel and Lichtner,
final report for the European Commission, 2015). The code goes from a firm-level file of the European Manufacturing Survey 2009 to the standardized
coefficients, significance, corrected R2 and block R2 changes of Table 4-3 (positive employment growth) and of TableAnnex 13, model 2 (negative
employment growth). **It has never been run on the authors' data. It has no result.** What was done and checked: [the report](../IMPROVEMENT-REPORT.md).

## The chain
1. `code/chain.py`: builds each variable from the survey items, splits the firms by the sign of employment growth, drops firms with a blank
   (listwise), fits the regression, standardizes the coefficients and computes the R2 change of each block.
2. `code/run_all.py`: runs both models and writes `main.txt`, `table_positive.tsv`, `constructs_positive.tsv` and the same for the negative model.

`code/settings.json` holds every setting for the 2015 report; `code/settings-2012-update.json` the same for the 2016 data update.
`out/choices.tsv` gives each setting its place in the report.

## How to run it on the survey file

    python3 code/run_all.py <folder with ems2009_firms.csv> --out <output folder>

Set the column names and the answer codes of the survey file in `code/settings.json` first.

## The tests, on made-up files

    python3 test/run_tests.py code <scratch folder>
    python3 test/planted.py code <scratch folder>
    python3 test/make_fake.py <folder>               # writes one made-up file

The made-up firms and their answers are invented and say nothing about the study.
