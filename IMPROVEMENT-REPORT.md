# Improvement report: Analysis of the impact of robotic systems on employment in the European Union

| | |
|---|---|
| Study | Analysis of the impact of robotic systems on employment in the European Union. Final report |
| Authors | Angela Jäger, Cornelius Moll, Oliver Som, Christoph Zanker (Fraunhofer ISI), Steffen Kinkel, Ralph Lichtner (Karlsruhe University of Applied Sciences), for the European Commission, DG CONNECT, 2015 |
| Version used | Final report, Publications Office of the European Union, 2015, https://doi.org/10.2759/516348; and its 2012 data update (2016), https://publica.fraunhofer.de/handle/publica/298206 |
| Census score before | 2 of 6: method described with no materials: data and sample in full, variables, calculation and cases kept in part; the survey data are not published and no code is posted |
| Census score after | 3 of 6: code written from the report, from the firm-level survey records to Table 4-3, tested on made-up files; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 5.65 dollars at API list prices: 3.24 for the searches, the code and its checks and 2.41 for the second check and this repository |

## 1. Summary
The authors published no code and no data, and the firm-level survey behind the main result (European Manufacturing Survey 2009) is not public. This repository adds code, written from the report, that goes from a firm-level survey file to the main result: the standardized coefficient on intensive robot use in the regression of the logarithm of positive employment growth (Table 4-3: 0.030, not significant, N 1,260). The code has run only on made-up files, so it reproduces no number of the report; anyone who holds the survey data can run it and compare.

## 2. What the authors published
The report and its 2012 data update, both as PDFs. Neither has a data availability statement, code or data file. Searched on 28 December 2026: DataCite (title, authors, the report's DOI as a related identifier), 0 candidates; GitHub repositories ("robotic systems employment European Union", "European Manufacturing Survey"), 0; Zenodo ("European Manufacturing Survey"), 2 records, neither of them data or code of this study; OpenAlex (the report's DOI), no data or code location; the Fraunhofer ISI page of the Manufacturing Survey, which describes results published as articles, brochures and a benchmark for firms, and no access to the microdata. Harvard Dataverse was not searched again (unavailable that week; the census found nothing there on 12 December 2026).

## 3. What was improved
`code/chain.py` builds each variable of Table 4-3 from the survey items the report names (questionnaire in TableAnnex 4, page 76, and the variable list on pages 21 to 24): employment growth 2006 to 2008 in percent, its logarithm for growing firms, intensive robot use from the rated extent of use, firm size, sector groups, export share and a non-exporter flag, vertical range with a flag for missing values, the main competition factor, firm age, the share of new products, and the annual turnover trend. It then fits the linear regression and reports standardized coefficients, their significance, the corrected R2, and the change in R2 of each block of variables, as the table does (page 51 says the coefficients are standardized).

`code/settings.json` holds every choice the report leaves open as a named switch, and the names of the columns of the survey file. `code/settings-2012-update.json` holds the same for the 2016 data update (weighted, employees 2011 against 2009, NACE Rev. 2 sector groups, six countries). `code/run_all.py` runs both the positive-growth model (the main result) and the negative-growth model (TableAnnex 13, model 2).

## 4. How it was checked
All checks ran on made-up firm files shaped like the survey as the report describes it: 3,228 firms in the seven countries with the country sizes of Table 1-1, three more survey countries that must be dropped, firms of at least 20 employees, blanks heaviest on inputs. Nine checks pass (`out/checks.txt`): a hand case of eight firms (38 values); every built variable against the generator's own record (3,228 firms, no difference); standardized coefficients, significance and corrected R2 against statsmodels on z-scored data (gaps below 1e-13); a weighted run against statsmodels weighted least squares; the R2 change of each block against separate fits; recovery of the generator's coefficients on about 16,000 made-up firms (all within 1.3 standard errors); clear stops when the file or a column is missing; the switches; and a run of the update's settings. Six planted errors (intensive use widened to medium, the employment years swapped, unstandardized coefficients, firms with a blank vertical range dropped, weights ignored, machinery put among the other sectors) are all caught. The same results came from a clean copy. In a second check, a new agent wrote its own version of the positive-growth model from the report and the note of choices written before the build, before it read this code, and ran it on the same made-up file: the same 25 standardized coefficients (within 0.0001), the same N and corrected R2. Three more errors it planted (the fill mean of vertical range taken over all ten survey countries, unweighted standard deviations in a weighted standardization, the country filter left out) are also caught.

## 5. What it does not do
It gives no number of the report: the survey data are not public, and made-up data say nothing about robots and jobs. It does not rebuild the descriptive shares, the logistic models of chapter 3 and TableAnnex 12 or the productivity models (Tables 4-1 and 4-2). It does not build the survey weights (TableAnnex 1); a weighted run needs the weight column. Survey items that the questionnaire annex does not print (export share, share of new products, competition factor, founding year) must come with the file; their codes go in the settings.

## 6. Choices the paper does not state
Each is a switch, listed with its place in the report in `out/choices.tsv`. The ones most likely to move the coefficient: intensive use means the answer "high" only (the report says "compared to no or only partial use"; switch to medium or high); firms with unchanged employment are left out of both models; firm size is measured in 2008; the turnover trend is the annual compound rate; blank vertical range and blank new-product shares are filled with means and kept; the 2015 table is unweighted (the update's table is weighted). The report's table gives N 1,260 and its text 1,261; no switch can settle that.

## 7. How to get the data
The European Manufacturing Survey 2009 is run by a consortium of research institutes that Fraunhofer ISI coordinates. Neither report says whether or how outside researchers can obtain the firm-level records; the institute's page names no access route. Nothing was obtained in this improvement. The repository holds no data, only a generator of made-up files for the tests.

## 8. How to run it
Python 3.11 with numpy, pandas, scipy and statsmodels (statsmodels only for the tests). From the folder `improved/`: put the firm-level file, as CSV, in a folder, set its name and its column names and codes in `code/settings.json`, then run `python3 code/run_all.py <folder>`. Tests: `python3 test/run_tests.py code <scratch folder>` and `python3 test/planted.py code <scratch folder>`. A made-up file: `python3 test/make_fake.py <folder>`.

## 9. Files
In `improved/`: `code/`, the chain, the runner and the two settings files; `test/`, the generator of made-up files, the checks and the planted errors; `out/`, the results of the checks and the planted errors and the list of choices; `inputs/SOURCES.tsv`, the sources. Nothing of the authors is included.
