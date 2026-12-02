# data/external - optional inputs that improve the science

Nothing here is required to start the app, but without it some panels show an explicit "not available" message.

## cell_expression.csv  (strongly recommended)
Baseline gene expression of each cancer cell line (rows = cell lines, columns = gene symbols). Without it the models fall
back to a GDSC IC50 profile as cell-line context (shown in the app as the context source).

1. Download from https://depmap.org/portal/download/all/ (current release):
   `OmicsExpressionProteinCodingGenesTPMLogp1.csv` and `Model.csv`; save both in this folder.
2. From the project root: `python src/15_make_cell_expression_from_depmap.py`
   It keeps the 978 LINCS landmark genes, matches cell-line names, and prints how many of your DrugComb cell lines are covered.
   (Written against the documented DepMap layout and tested on a mock file; layouts change between releases, so read its printed checks.)

## gene_sets.gmt  (optional, enables pathway enrichment)
Any GMT gene-set library with gene symbols, e.g. MSigDB Hallmark (free account required): https://www.gsea-msigdb.org/gsea/msigdb
Save as `data/external/gene_sets.gmt`.

## external_validation.csv  (optional, goes in results/)
Only if you evaluate on an independent dataset (e.g. NCI-ALMANAC, O'Neil). The app shows "not evaluated" until it exists.
