-- Customer-level percentages by gender, rounded only after division.
WITH Counts AS (
    SELECT Gender, COUNT(*) AS TotalCustomer, SUM(CAST(Churned AS INT)) AS TotalChurn
    FROM dbo.demographic
    GROUP BY Gender
)
SELECT Gender, TotalCustomer, TotalChurn,
       ROUND(100.0 * TotalChurn / NULLIF(TotalCustomer, 0), 2) AS ChurnRatePct
FROM Counts
ORDER BY Gender;
