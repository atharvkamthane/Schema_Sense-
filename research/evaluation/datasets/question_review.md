# Evaluation Question Set — Human Review Checklist

> **Approval Record:** All 40 questions (20 Northwind, 20 Chinook), their Gold SQL queries, and canonical expected results were personally reviewed and approved by the project owner on **7 December 2026** (`review_status: approved_for_evaluation`).

Each candidate question and its Gold SQL below has been automatically validated via SQLGlot
and executed against a read-only copy of the corresponding SQLite database.
To approve a question for final evaluation, change its `review_status` in the `.jsonl` file
from `pending_human_review` to `approved_for_evaluation`.

## NW-001 (northwind | easy | aggregation)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 1, order_matters: `False`)
- **Question:** How many customers are in the database?
- **Gold SQL:** `SELECT COUNT(*) AS customer_count FROM Customers;`
- **Expected tables:** `['Customers']`
- **Sample result (first 3 rows):** `[[93]]`

## NW-002 (northwind | easy | sorting)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 8, order_matters: `True`)
- **Question:** List all category names ordered alphabetically.
- **Gold SQL:** `SELECT CategoryName FROM Categories ORDER BY CategoryName ASC;`
- **Expected tables:** `['Categories']`
- **Sample result (first 3 rows):** `[['Beverages'], ['Condiments'], ['Confections']]`

## NW-003 (northwind | easy | filtering)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 8, order_matters: `False`)
- **Question:** Which products are currently discontinued? Return their product IDs and names.
- **Gold SQL:** `SELECT ProductID, ProductName FROM Products WHERE Discontinued = '1' ORDER BY ProductID ASC;`
- **Expected tables:** `['Products']`
- **Sample result (first 3 rows):** `[[5, "Chef Anton's Gumbo Mix"], [9, 'Mishi Kobe Niku'], [17, 'Alice Mutton']]`

## NW-004 (northwind | easy | single_table_retrieval)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 3, order_matters: `False`)
- **Question:** Show the company names and phone numbers of all shippers.
- **Gold SQL:** `SELECT CompanyName, Phone FROM Shippers;`
- **Expected tables:** `['Shippers']`
- **Sample result (first 3 rows):** `[['Speedy Express', '(503) 555-9831'], ['United Package', '(503) 555-3199'], ['Federal Shipping', '(503) 555-9931']]`

## NW-005 (northwind | easy | top_n)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 5, order_matters: `True`)
- **Question:** What are the top 5 most expensive products by unit price? Return product name and unit price.
- **Gold SQL:** `SELECT ProductName, UnitPrice FROM Products ORDER BY UnitPrice DESC, ProductID ASC LIMIT 5;`
- **Expected tables:** `['Products']`
- **Sample result (first 3 rows):** `[['Côte de Blaye', 263.5], ['Thüringer Rostbratwurst', 123.79], ['Mishi Kobe Niku', 97]]`

## NW-006 (northwind | easy | filtering)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 4, order_matters: `False`)
- **Question:** Find all employees whose city is London, returning their first name and last name.
- **Gold SQL:** `SELECT FirstName, LastName FROM Employees WHERE City = 'London';`
- **Expected tables:** `['Employees']`
- **Sample result (first 3 rows):** `[['Steven', 'Buchanan'], ['Michael', 'Suyama'], ['Robert', 'King']]`

## NW-007 (northwind | easy | aggregation)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 1, order_matters: `False`)
- **Question:** What is the average unit price of all products?
- **Gold SQL:** `SELECT AVG(UnitPrice) AS avg_unit_price FROM Products;`
- **Expected tables:** `['Products']`
- **Sample result (first 3 rows):** `[[28.866363636363637]]`

## NW-008 (northwind | medium | group_by)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 22, order_matters: `True`)
- **Question:** Count the number of customers in each country, sorted from highest count to lowest.
- **Gold SQL:** `SELECT Country, COUNT(*) AS customer_count FROM Customers GROUP BY Country ORDER BY customer_count DESC, Country ASC;`
- **Expected tables:** `['Customers']`
- **Sample result (first 3 rows):** `[['USA', 13], ['France', 11], ['Germany', 11]]`

## NW-009 (northwind | medium | multiple_table_joins)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 8, order_matters: `False`)
- **Question:** List each category name along with the number of products in that category.
- **Gold SQL:** `SELECT c.CategoryName, COUNT(p.ProductID) AS product_count FROM Categories c JOIN Products p ON c.CategoryID = p.CategoryID GROUP BY c.CategoryID, c.CategoryName ORDER BY c.CategoryName ASC;`
- **Expected tables:** `['Categories', 'Products']`
- **Sample result (first 3 rows):** `[['Beverages', 12], ['Condiments', 12], ['Confections', 13]]`

## NW-010 (northwind | medium | having)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 5, order_matters: `False`)
- **Question:** Which countries have more than 5 customers? Return the country and customer count.
- **Gold SQL:** `SELECT Country, COUNT(*) AS customer_count FROM Customers GROUP BY Country HAVING COUNT(*) > 5 ORDER BY customer_count DESC, Country ASC;`
- **Expected tables:** `['Customers']`
- **Sample result (first 3 rows):** `[['USA', 13], ['France', 11], ['Germany', 11]]`

## NW-011 (northwind | medium | date_condition)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 1, order_matters: `False`)
- **Question:** How many orders were placed in the year 2017?
- **Gold SQL:** `SELECT COUNT(*) AS order_count FROM Orders WHERE strftime('%Y', OrderDate) = '2017';`
- **Expected tables:** `['Orders']`
- **Sample result (first 3 rows):** `[[408]]`

## NW-012 (northwind | medium | relationship_navigation)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 3, order_matters: `False`)
- **Question:** For each shipper, show the shipper company name and total number of orders shipped via that shipper.
- **Gold SQL:** `SELECT s.CompanyName, COUNT(o.OrderID) AS order_count FROM Shippers s JOIN Orders o ON s.ShipperID = o.ShipVia GROUP BY s.ShipperID, s.CompanyName ORDER BY order_count DESC;`
- **Expected tables:** `['Shippers', 'Orders']`
- **Sample result (first 3 rows):** `[['United Package', 326], ['Federal Shipping', 255], ['Speedy Express', 249]]`

## NW-013 (northwind | medium | multi_condition)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 8, order_matters: `False`)
- **Question:** Find all products that are not discontinued and have fewer than 10 units in stock, returning product name and units in stock.
- **Gold SQL:** `SELECT ProductName, UnitsInStock FROM Products WHERE Discontinued = '0' AND UnitsInStock < 10 ORDER BY UnitsInStock ASC, ProductName ASC;`
- **Expected tables:** `['Products']`
- **Sample result (first 3 rows):** `[['Gorgonzola Telino', 0], ["Sir Rodney's Scones", 3], ['Longlife Tofu', 4]]`

## NW-014 (northwind | medium | multiple_table_joins)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 9, order_matters: `False`)
- **Question:** Show each employee's full name (first and last) and the total number of orders they handled.
- **Gold SQL:** `SELECT e.FirstName, e.LastName, COUNT(o.OrderID) AS order_count FROM Employees e JOIN Orders o ON e.EmployeeID = o.EmployeeID GROUP BY e.EmployeeID, e.FirstName, e.LastName ORDER BY order_count DESC;`
- **Expected tables:** `['Employees', 'Orders']`
- **Sample result (first 3 rows):** `[['Margaret', 'Peacock', 156], ['Janet', 'Leverling', 127], ['Nancy', 'Davolio', 123]]`

## NW-015 (northwind | hard | top_n)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 5, order_matters: `True`)
- **Question:** What are the top 5 customers by total freight cost across all their orders? Return customer company name and total freight.
- **Gold SQL:** `SELECT c.CompanyName, SUM(o.Freight) AS total_freight FROM Customers c JOIN Orders o ON c.CustomerID = o.CustomerID GROUP BY c.CustomerID, c.CompanyName ORDER BY total_freight DESC, c.CompanyName ASC LIMIT 5;`
- **Expected tables:** `['Customers', 'Orders']`
- **Sample result (first 3 rows):** `[['Save-a-lot Markets', 6683.700000000001], ['Ernst Handel', 6205.39], ['QUICK-Stop', 5605.63]]`

## NW-016 (northwind | hard | multiple_table_joins)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 8, order_matters: `True`)
- **Question:** Calculate the total net revenue (UnitPrice * Quantity * (1 - Discount)) for each product category, ordered from highest revenue to lowest.
- **Gold SQL:** `SELECT cat.CategoryName, SUM(od.UnitPrice * od.Quantity * (1 - od.Discount)) AS total_revenue FROM Categories cat JOIN Products p ON cat.CategoryID = p.CategoryID JOIN "Order Details" od ON p.ProductID = od.ProductID GROUP BY cat.CategoryID, cat.CategoryName ORDER BY total_revenue DESC;`
- **Expected tables:** `['Categories', 'Products', 'Order Details']`
- **Sample result (first 3 rows):** `[['Beverages', 267868.17999999993], ['Dairy Products', 234507.285], ['Confections', 167357.22499999995]]`

## NW-017 (northwind | hard | having)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 4, order_matters: `False`)
- **Question:** Which suppliers supply more than 3 products? Return the supplier company name and product count.
- **Gold SQL:** `SELECT s.CompanyName, COUNT(p.ProductID) AS product_count FROM Suppliers s JOIN Products p ON s.SupplierID = p.SupplierID GROUP BY s.SupplierID, s.CompanyName HAVING COUNT(p.ProductID) > 3 ORDER BY product_count DESC, s.CompanyName ASC;`
- **Expected tables:** `['Suppliers', 'Products']`
- **Sample result (first 3 rows):** `[['Pavlova, Ltd.', 5], ['Plutzer Lebensmittelgroßmärkte AG', 5], ['New Orleans Cajun Delights', 4]]`

## NW-018 (northwind | hard | date_condition)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 12, order_matters: `True`)
- **Question:** List the number of orders placed per month in 2017 (format YYYY-MM), sorted chronologically.
- **Gold SQL:** `SELECT strftime('%Y-%m', OrderDate) AS order_month, COUNT(*) AS order_count FROM Orders WHERE strftime('%Y', OrderDate) = '2017' GROUP BY order_month ORDER BY order_month ASC;`
- **Expected tables:** `['Orders']`
- **Sample result (first 3 rows):** `[['2017-01', 33], ['2017-02', 29], ['2017-03', 30]]`

## NW-019 (northwind | hard | relationship_navigation)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 4, order_matters: `False`)
- **Question:** For each region, count how many distinct employees are assigned to territories in that region. Return region description and employee count.
- **Gold SQL:** `SELECT r.RegionDescription, COUNT(DISTINCT et.EmployeeID) AS employee_count FROM Regions r JOIN Territories t ON r.RegionID = t.RegionID JOIN EmployeeTerritories et ON t.TerritoryID = et.TerritoryID GROUP BY r.RegionID, r.RegionDescription ORDER BY r.RegionDescription ASC;`
- **Expected tables:** `['Regions', 'Territories', 'EmployeeTerritories']`
- **Sample result (first 3 rows):** `[['Eastern', 4], ['Northern', 2], ['Southern', 1]]`

## NW-020 (northwind | hard | top_n)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 3, order_matters: `True`)
- **Question:** Which top 3 products had the highest total quantity ordered in 2018? Return product name and total quantity.
- **Gold SQL:** `SELECT p.ProductName, SUM(od.Quantity) AS total_quantity FROM Products p JOIN "Order Details" od ON p.ProductID = od.ProductID JOIN Orders o ON od.OrderID = o.OrderID WHERE strftime('%Y', o.OrderDate) = '2018' GROUP BY p.ProductID, p.ProductName ORDER BY total_quantity DESC, p.ProductName ASC LIMIT 3;`
- **Expected tables:** `['Products', 'Order Details', 'Orders']`
- **Sample result (first 3 rows):** `[['Konbu', 659], ['Guaraná Fantástica', 546], ['Camembert Pierrot', 542]]`

## CH-001 (chinook | easy | aggregation)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 1, order_matters: `False`)
- **Question:** How many tracks are in the database?
- **Gold SQL:** `SELECT COUNT(*) AS track_count FROM Track;`
- **Expected tables:** `['Track']`
- **Sample result (first 3 rows):** `[[3503]]`

## CH-002 (chinook | easy | sorting)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 25, order_matters: `True`)
- **Question:** List all genre names ordered alphabetically.
- **Gold SQL:** `SELECT Name FROM Genre ORDER BY Name ASC;`
- **Expected tables:** `['Genre']`
- **Sample result (first 3 rows):** `[['Alternative'], ['Alternative & Punk'], ['Blues']]`

## CH-003 (chinook | easy | filtering)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 5, order_matters: `False`)
- **Question:** Find all customers located in Brazil, returning their first name, last name, and city.
- **Gold SQL:** `SELECT FirstName, LastName, City FROM Customer WHERE Country = 'Brazil';`
- **Expected tables:** `['Customer']`
- **Sample result (first 3 rows):** `[['Luís', 'Gonçalves', 'São José dos Campos'], ['Eduardo', 'Martins', 'São Paulo'], ['Alexandre', 'Rocha', 'São Paulo']]`

## CH-004 (chinook | easy | single_table_retrieval)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 5, order_matters: `False`)
- **Question:** Show the names of all media types.
- **Gold SQL:** `SELECT Name FROM MediaType;`
- **Expected tables:** `['MediaType']`
- **Sample result (first 3 rows):** `[['MPEG audio file'], ['Protected AAC audio file'], ['Protected MPEG-4 video file']]`

## CH-005 (chinook | easy | top_n)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 5, order_matters: `True`)
- **Question:** What are the 5 longest tracks by duration in milliseconds? Return track name and milliseconds.
- **Gold SQL:** `SELECT Name, Milliseconds FROM Track ORDER BY Milliseconds DESC, TrackId ASC LIMIT 5;`
- **Expected tables:** `['Track']`
- **Sample result (first 3 rows):** `[['Occupation / Precipice', 5286953], ['Through a Looking Glass', 5088838], ['Greetings from Earth, Pt. 1', 2960293]]`

## CH-006 (chinook | easy | aggregation)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 1, order_matters: `False`)
- **Question:** What is the total sum of all invoice totals?
- **Gold SQL:** `SELECT SUM(Total) AS total_sales FROM Invoice;`
- **Expected tables:** `['Invoice']`
- **Sample result (first 3 rows):** `[[2328.600000000004]]`

## CH-007 (chinook | easy | filtering)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 3, order_matters: `False`)
- **Question:** List all employees whose title is Sales Support Agent, returning their first name and last name.
- **Gold SQL:** `SELECT FirstName, LastName FROM Employee WHERE Title = 'Sales Support Agent';`
- **Expected tables:** `['Employee']`
- **Sample result (first 3 rows):** `[['Jane', 'Peacock'], ['Margaret', 'Park'], ['Steve', 'Johnson']]`

## CH-008 (chinook | medium | group_by)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 24, order_matters: `True`)
- **Question:** Count the number of customers per country, ordered from highest customer count to lowest.
- **Gold SQL:** `SELECT Country, COUNT(*) AS customer_count FROM Customer GROUP BY Country ORDER BY customer_count DESC, Country ASC;`
- **Expected tables:** `['Customer']`
- **Sample result (first 3 rows):** `[['USA', 13], ['Canada', 8], ['Brazil', 5]]`

## CH-009 (chinook | medium | having)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 7, order_matters: `False`)
- **Question:** Show each artist's name and the number of albums they have, for artists with at least 5 albums.
- **Gold SQL:** `SELECT ar.Name, COUNT(al.AlbumId) AS album_count FROM Artist ar JOIN Album al ON ar.ArtistId = al.ArtistId GROUP BY ar.ArtistId, ar.Name HAVING COUNT(al.AlbumId) >= 5 ORDER BY album_count DESC, ar.Name ASC;`
- **Expected tables:** `['Artist', 'Album']`
- **Sample result (first 3 rows):** `[['Iron Maiden', 21], ['Led Zeppelin', 14], ['Deep Purple', 11]]`

## CH-010 (chinook | medium | multiple_table_joins)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 25, order_matters: `False`)
- **Question:** For each genre, return the genre name and the number of tracks in that genre.
- **Gold SQL:** `SELECT g.Name, COUNT(t.TrackId) AS track_count FROM Genre g JOIN Track t ON g.GenreId = t.GenreId GROUP BY g.GenreId, g.Name ORDER BY track_count DESC, g.Name ASC;`
- **Expected tables:** `['Genre', 'Track']`
- **Sample result (first 3 rows):** `[['Rock', 1297], ['Latin', 579], ['Metal', 374]]`

## CH-011 (chinook | medium | date_condition)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 1, order_matters: `False`)
- **Question:** How many invoices were issued in the year 2023?
- **Gold SQL:** `SELECT COUNT(*) AS invoice_count FROM Invoice WHERE strftime('%Y', InvoiceDate) = '2023';`
- **Expected tables:** `['Invoice']`
- **Sample result (first 3 rows):** `[[83]]`

## CH-012 (chinook | medium | having)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 6, order_matters: `False`)
- **Question:** Which billing countries have total invoice sales greater than 100? Return the billing country and total sales.
- **Gold SQL:** `SELECT BillingCountry, SUM(Total) AS total_sales FROM Invoice GROUP BY BillingCountry HAVING SUM(Total) > 100 ORDER BY total_sales DESC;`
- **Expected tables:** `['Invoice']`
- **Sample result (first 3 rows):** `[['USA', 523.0600000000003], ['Canada', 303.9599999999999], ['France', 195.09999999999994]]`

## CH-013 (chinook | medium | multi_condition)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 1, order_matters: `False`)
- **Question:** Find all tracks that cost more than 1.00 and are shorter than 300000 milliseconds, returning track name and unit price.
- **Gold SQL:** `SELECT Name, UnitPrice FROM Track WHERE UnitPrice > 1.00 AND Milliseconds < 300000 ORDER BY Name ASC;`
- **Expected tables:** `['Track']`
- **Sample result (first 3 rows):** `[['LOST Season 4 Trailer', 1.99]]`

## CH-014 (chinook | medium | relationship_navigation)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 18, order_matters: `False`)
- **Question:** For each playlist, show the playlist name and the number of tracks it contains.
- **Gold SQL:** `SELECT p.Name, COUNT(pt.TrackId) AS track_count FROM Playlist p LEFT JOIN PlaylistTrack pt ON p.PlaylistId = pt.PlaylistId GROUP BY p.PlaylistId, p.Name ORDER BY track_count DESC, p.Name ASC;`
- **Expected tables:** `['Playlist', 'PlaylistTrack']`
- **Sample result (first 3 rows):** `[['Music', 3290], ['Music', 3290], ['90’s Music', 1477]]`

## CH-015 (chinook | hard | top_n)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 5, order_matters: `True`)
- **Question:** What are the top 5 customers by total spending? Return customer first name, last name, and total spent.
- **Gold SQL:** `SELECT c.FirstName, c.LastName, SUM(i.Total) AS total_spent FROM Customer c JOIN Invoice i ON c.CustomerId = i.CustomerId GROUP BY c.CustomerId, c.FirstName, c.LastName ORDER BY total_spent DESC, c.CustomerId ASC LIMIT 5;`
- **Expected tables:** `['Customer', 'Invoice']`
- **Sample result (first 3 rows):** `[['Helena', 'Holý', 49.620000000000005], ['Richard', 'Cunningham', 47.620000000000005], ['Luis', 'Rojas', 46.62]]`

## CH-016 (chinook | hard | multiple_table_joins)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 24, order_matters: `True`)
- **Question:** Calculate the total invoice line revenue (UnitPrice * Quantity) for each music genre, ordered from highest to lowest.
- **Gold SQL:** `SELECT g.Name, SUM(il.UnitPrice * il.Quantity) AS total_revenue FROM Genre g JOIN Track t ON g.GenreId = t.GenreId JOIN InvoiceLine il ON t.TrackId = il.TrackId GROUP BY g.GenreId, g.Name ORDER BY total_revenue DESC;`
- **Expected tables:** `['Genre', 'Track', 'InvoiceLine']`
- **Sample result (first 3 rows):** `[['Rock', 826.6500000000061], ['Latin', 382.14000000000203], ['Metal', 261.3600000000009]]`

## CH-017 (chinook | hard | top_n)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 5, order_matters: `True`)
- **Question:** Which top 5 artists have the highest total track sales revenue? Return artist name and total revenue.
- **Gold SQL:** `SELECT ar.Name, SUM(il.UnitPrice * il.Quantity) AS total_revenue FROM Artist ar JOIN Album al ON ar.ArtistId = al.ArtistId JOIN Track t ON al.AlbumId = t.AlbumId JOIN InvoiceLine il ON t.TrackId = il.TrackId GROUP BY ar.ArtistId, ar.Name ORDER BY total_revenue DESC, ar.Name ASC LIMIT 5;`
- **Expected tables:** `['Artist', 'Album', 'Track', 'InvoiceLine']`
- **Sample result (first 3 rows):** `[['Iron Maiden', 138.5999999999998], ['U2', 105.92999999999982], ['Metallica', 90.0899999999999]]`

## CH-018 (chinook | hard | relationship_navigation)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 3, order_matters: `False`)
- **Question:** For each support representative employee, show their first name, last name, and the total invoice sales of customers they support.
- **Gold SQL:** `SELECT e.FirstName, e.LastName, SUM(i.Total) AS total_sales FROM Employee e JOIN Customer c ON e.EmployeeId = c.SupportRepId JOIN Invoice i ON c.CustomerId = i.CustomerId GROUP BY e.EmployeeId, e.FirstName, e.LastName ORDER BY total_sales DESC;`
- **Expected tables:** `['Employee', 'Customer', 'Invoice']`
- **Sample result (first 3 rows):** `[['Jane', 'Peacock', 833.0400000000016], ['Margaret', 'Park', 775.4000000000005], ['Steve', 'Johnson', 720.1600000000011]]`

## CH-019 (chinook | hard | date_condition)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 5, order_matters: `True`)
- **Question:** Show the total invoice sales per year, sorted chronologically by year.
- **Gold SQL:** `SELECT strftime('%Y', InvoiceDate) AS invoice_year, SUM(Total) AS total_sales FROM Invoice GROUP BY invoice_year ORDER BY invoice_year ASC;`
- **Expected tables:** `['Invoice']`
- **Sample result (first 3 rows):** `[['2021', 449.4600000000003], ['2022', 481.45000000000033], ['2023', 469.5800000000003]]`

## CH-020 (chinook | hard | having)
- **Review status:** `approved_for_evaluation`
- **Gold execution status:** `verified_success` (rows: 3, order_matters: `False`)
- **Question:** Which media types have generated more than 100 in total invoice line revenue? Return media type name and total revenue.
- **Gold SQL:** `SELECT mt.Name, SUM(il.UnitPrice * il.Quantity) AS total_revenue FROM MediaType mt JOIN Track t ON mt.MediaTypeId = t.MediaTypeId JOIN InvoiceLine il ON t.TrackId = il.TrackId GROUP BY mt.MediaTypeId, mt.Name HAVING SUM(il.UnitPrice * il.Quantity) > 100 ORDER BY total_revenue DESC;`
- **Expected tables:** `['MediaType', 'Track', 'InvoiceLine']`
- **Sample result (first 3 rows):** `[['MPEG audio file', 1956.2400000000164], ['Protected MPEG-4 video file', 220.89000000000027], ['Protected AAC audio file', 144.53999999999985]]`
