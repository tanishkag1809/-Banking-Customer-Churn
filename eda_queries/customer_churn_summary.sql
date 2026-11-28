-- Each segment has its own eligible-customer denominator.
-- The two older age bands overlap and answer separate questions.
WITH Customers AS (
    SELECT d.Age, CAST(d.Churned AS INT) AS Churned, a.IsActive
    FROM dbo.demographic AS d
    JOIN dbo.account AS a ON a.CustomerId = d.CustomerId
), Segments AS (
    SELECT 'All customers' AS Segment, Churned FROM Customers
    UNION ALL SELECT 'Inactive', Churned FROM Customers WHERE IsActive = 0
    UNION ALL SELECT 'Active', Churned FROM Customers WHERE IsActive = 1
    UNION ALL SELECT 'Age under 30', Churned FROM Customers WHERE Age < 30
    UNION ALL SELECT 'Age over 50', Churned FROM Customers WHERE Age > 50
    UNION ALL SELECT 'Age 50 and older', Churned FROM Customers WHERE Age >= 50
)
SELECT Segment, COUNT(*) AS Customers, SUM(Churned) AS Churned,
       ROUND(100.0 * SUM(Churned) / COUNT(*), 2) AS ChurnPct
FROM Segments
GROUP BY Segment
ORDER BY Segment;
