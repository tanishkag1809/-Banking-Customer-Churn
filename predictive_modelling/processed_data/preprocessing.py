# =============================================
# Import packages and libraries
# =============================================
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyodbc
from sklearn.preprocessing import StandardScaler
import joblib

# =============================================
# Read data from SQL Server Database
# =============================================
conn = pyodbc.connect(os.environ.get(
    "BANK_CHURN_CONNECTION",
    "Driver={ODBC Driver 18 for SQL Server};Server=.\\SQLEXPRESS;"
    "Database=BankChurn;Trusted_Connection=yes;TrustServerCertificate=yes;",
))

query = """
SELECT
    d.Gender, d.Age, d.Salary, l.[Geography] , 
    a.Tenure, a.Balance, a.NumProducts, a.HasCreditCard, a.IsActive,
    d.Churned
FROM demographic d
JOIN account a ON a.CustomerId = d.CustomerId
JOIN [location] l ON l.LocationId = d.LocationId
ORDER BY d.CustomerId
"""

try:
    df = pd.read_sql(query, conn)
finally:
    conn.close()


# =============================================
# Split Train and Test Dataset
# =============================================
FRAC = 0.8
SEED = 200

df_train = df.sample(frac = FRAC, random_state = SEED)

df_test = df.drop(df_train.index)
print(len(df_train))
print(len(df_test))


# =============================================
# Feature Engineering in Training
# =============================================
df_train['BalanceSalaryRatio'] = df_train.Balance / df_train.Salary
df_train['TenureByAge'] = df_train.Tenure / df_train.Age


# =============================================
# Scaling Numerical Features in Training
# =============================================
num_cols = df_train.select_dtypes(include=['int64','float64']).columns
scaler = StandardScaler()
df_train[num_cols] = scaler.fit_transform(df_train[num_cols])


# =============================================
# Encoding Categorical Features in Training
# =============================================
cat_cols = df_train.select_dtypes(include=['object', 'string', 'bool']).columns.drop(['Churned'])

training_levels = {col: df_train[col].unique() for col in cat_cols}

for col in cat_cols:
    for val in training_levels[col]:
        df_train[f"{col}_{val}"] = np.where(df_train[col] == val, 1, 0)

df_train = df_train.drop(cat_cols, axis=1)


# =============================================
# Preprocessing Pipeline in Testing
# =============================================
def DfTestPipeline(df_test):
    df_test['BalanceSalaryRatio'] = df_test.Balance / df_test.Salary
    df_test['TenureByAge'] = df_test.Tenure / df_test.Age

    df_test[num_cols] = scaler.transform(df_test[num_cols])

    for col in cat_cols:
        for val in training_levels[col]:
         df_test[f"{col}_{val}"] = np.where(df_test[col] == val, 1, 0)

    df_test = df_test.drop(cat_cols, axis=1)

    return df_test

df_test = DfTestPipeline(df_test)


# =============================================
# Re-order columns in Testing and Training
# =============================================
df_test = df_test[df_train.columns]


# =============================================
# Declare Features and Targets
# =============================================
df_train_x = df_train.drop('Churned', axis=1)
df_train_y = df_train['Churned']

df_test_x = df_test.drop('Churned', axis=1)
df_test_y = df_test['Churned']


# =============================================
# Save Data
# =============================================
artifacts = {
    "X_train": df_train_x,
    "y_train": df_train_y,
    "X_test": df_test_x,
    "y_test": df_test_y
}

joblib.dump(artifacts, Path(__file__).with_name('dataset_bundle.pkl'))