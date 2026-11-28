-- Run in the project database. Existing tables and their contents are preserved.
SET XACT_ABORT ON;
BEGIN TRANSACTION;

IF OBJECT_ID(N'dbo.location', N'U') IS NULL
    CREATE TABLE dbo.location (
        LocationId INT PRIMARY KEY,
        Geography NVARCHAR(40) NOT NULL UNIQUE
    );

IF OBJECT_ID(N'dbo.demographic', N'U') IS NULL
    CREATE TABLE dbo.demographic (
        CustomerId INT PRIMARY KEY,
        Gender NVARCHAR(20) NOT NULL,
        Age INT NOT NULL CHECK (Age > 0),
        Salary DECIMAL(10,2) NOT NULL,
        LocationId INT NOT NULL REFERENCES dbo.location(LocationId),
        Churned BIT NOT NULL
    );

-- In this snapshot there is one account row per customer.
IF OBJECT_ID(N'dbo.account', N'U') IS NULL
    CREATE TABLE dbo.account (
        CustomerId INT PRIMARY KEY REFERENCES dbo.demographic(CustomerId),
        Tenure INT NOT NULL CHECK (Tenure >= 0),
        Balance DECIMAL(10,2) NOT NULL,
        NumProducts INT NOT NULL CHECK (NumProducts >= 0),
        HasCreditCard BIT NOT NULL,
        IsActive BIT NOT NULL
    );

COMMIT TRANSACTION;
