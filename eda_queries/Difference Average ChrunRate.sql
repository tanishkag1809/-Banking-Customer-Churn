-- Compare an age band's churn proportion with the customer-weighted country proportion.
WITH Segments AS (
    SELECT l.Geography AS Country,
           CASE WHEN d.Age < 30 THEN 'Under 30'
                WHEN d.Age <= 50 THEN 'Between 30-50'
                ELSE 'Above 50' END AS AgeGroup,
           CAST(d.Churned AS INT) AS Churned
    FROM dbo.demographic AS d
    JOIN dbo.location AS l ON l.LocationId = d.LocationId
), Counts AS (
    SELECT Country, AgeGroup, COUNT(*) AS TotalCustomer, SUM(Churned) AS TotalChurn
    FROM Segments
    GROUP BY Country, AgeGroup
), Rates AS (
    SELECT Country, AgeGroup, TotalCustomer,
           1.0 * TotalChurn / TotalCustomer AS AverageChurnRate,
           1.0 * SUM(TotalChurn) OVER (PARTITION BY Country)
               / SUM(TotalCustomer) OVER (PARTITION BY Country) AS AverageChurnCountry
    FROM Counts
)
SELECT Country, AgeGroup, TotalCustomer, AverageChurnRate, AverageChurnCountry,
       AverageChurnCountry - AverageChurnRate AS Diff
FROM Rates
ORDER BY Country, AgeGroup;
