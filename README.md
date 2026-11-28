# Banking Churn Drivers & Retention Analytics

A SQL Server and Python case study of 10,000 banking customers. The analysis asks which customer groups had higher observed churn and how much the choice of denominator changes a segment comparison. Each customer has one churn label and one account record in this snapshot.

## Results

| Cohort | Customers | Churned | Observed churn |
|---|---:|---:|---:|
| All customers | 10,000 | 2,037 | 20.4% |
| Inactive | 4,849 | 1,302 | 26.9% |
| Active | 5,151 | 735 | 14.3% |
| Under 30 | 1,641 | 124 | 7.6% |
| Over 50 | 1,261 | 563 | 44.6% |
| Age 50 and older | 1,395 | 634 | 45.4% |

Percentages are rounded directly from counts. The original SQL groups age 50 with ages 30 to 49. Moving the 134 customers aged exactly 50 (71 churned) into the older cohort changes its rate. The two older rows above overlap.

Inactive customers had a 12.6 percentage-point higher churn share than active customers. This difference motivates a retention pilot. The snapshot has no observation dates, interventions or campaign outcomes, so the rates describe this sample and the benefit of outreach remains unmeasured.

## Statistical analysis

| Question | Method | Result |
|---|---|---|
| Is account activity associated with churn? | Chi-square test of independence, Yates correction for a 2-by-2 table | Chi-square(1) = 242.99, p < 0.001. |
| Do mean balances differ by churn status? | Two-sided Welch's t-test on processed balances | t = 1.353, p = 0.176. The evidence is insufficient to establish a difference. |
| Does mean tenure vary across the six countries? | One-way ANOVA | F(5, 9994) = 0.915, p = 0.470. The evidence is insufficient to distinguish the means. |

The raw workbook has 3,617 missing balances. The existing descriptive workflow fills these with the mean observed balance. The statistical reproduction rounds amounts to cents, matching SQL Server storage. The customer counts, activity comparison and age rates do not depend on balance imputation.

## Reproduce the findings

From the repository root, using Python 3.12:

```console
python -m pip install -r requirements.txt
python statistical_testing/churn_summary.py
python -m unittest discover -s tests -v
```

This path needs only SciPy and the Python standard library. It reads the checked-in CSVs, verifies that joins preserve the customer grain, runs the shared [segment SQL](eda_queries/customer_churn_summary.sql) in memory using SQLite, and reproduces the notebook's tests. The same segment query runs against the SQL Server tables below.

## SQL Server workflow

1. Use a new project database named `BankChurn` on your SQL Server instance. In SQL Server Management Studio select that database, then execute [create_tables.sql](scripts/data_ingestion/create_tables.sql).
2. Install Microsoft ODBC Driver 18 for SQL Server. Install the Python client with `python -m pip install pyodbc`. The loader defaults to Windows authentication on the local SQL Express instance. To use another instance, set the `BANK_CHURN_CONNECTION` environment variable to your ODBC connection string.
3. Run `python scripts/data_ingestion/sql_connection.py`. It loads location, demographic and account in one transaction, preserves source IDs, and accepts a repeat load of an identical snapshot. It refuses to merge conflicting data. Use a fresh database for this schema if you previously installed the legacy identity-based tables.
4. Run [customer_churn_summary.sql](eda_queries/customer_churn_summary.sql), the [country and age comparison](eda_queries/Difference%20Average%20ChrunRate.sql), and the [gender comparison](eda_queries/ChurnRate%20Accross%20Genders.sql). The country query uses CTEs and a windowed sum of churners divided by a windowed sum of customers. For the UK the benchmark is 352 / 1,703 = 20.67%. Averaging three differently sized age-band rates would give 25.83%.

**Relational design.** The location dimension holds geography once per LocationId. Demographic holds the customer key, location foreign key and churn label. Account holds one row of account attributes per customer, with CustomerId serving as both its primary key and its foreign key to demographic. This constraint reflects the supplied snapshot. A multi-account extension would retain AccountId and define how to aggregate accounts to a customer before computing rates.

## Project files

| Path | Contents |
|---|---|
| [data](data) | Original three-sheet workbook and the three processed CSVs. |
| [scripts/data_cleaning](scripts/data_cleaning) | Excel-to-CSV preparation and diagnostic plots. Running these scripts regenerates the CSVs. |
| [scripts/data_ingestion](scripts/data_ingestion) | SQL Server schema and transactional loader. |
| [eda_queries](eda_queries) | Cohort counts, gender rates, country benchmarks and a parameterized account filter. |
| [statistical_testing](statistical_testing) | Original SQL-backed notebook with clarified interpretations, plus the standalone reproduction. |
| [predictive_modelling](predictive_modelling) | Five exploratory classifiers and the original saved split. |
| [data_visualization](data_visualization) | Historical Tableau workbook. Edit its SQL Server connection for your local instance. |
| [documentation](documentation) | Original project charter, field notes, ERD, dashboard mock-up and statistical diagram. |
| [tests](tests) | Regression checks for cohort boundaries, rates, country weighting and statistical results. |

The optional original Windows setup script in [scripts/utils](scripts/utils) installs notebook, plotting, SQL Server and modeling dependencies. The statistical notebook and model preprocessing use the same SQL connection setting as the loader. Open model notebooks from the experiments directory. The saved model evaluations are exploratory. In particular, the polynomial SVM's probability ranking is sensitive to the calibration seed. The Tableau workbook displays observed data; its counts answer a different question from the within-group rates above.

## Source and scope of this edition

This edition adapts the supplied *End-to-End Banking Customer Churn Analytics & Predictive Modeling* project. The original project included the workbook, three-table design, exploratory SQL, statistical notebook, modeling experiments, Tableau workbook and design documents. This edition updates the schema constraints and loader, balance-cleaning assignment, SQL denominators, connection and file paths, and statistical explanations. It adds the reproducible cohort query, Python analysis and numerical checks. The project materials do not identify a verified collection period or a redistribution license.

[Walkthrough linked in the original project](https://youtu.be/8sfXdtYft74)
