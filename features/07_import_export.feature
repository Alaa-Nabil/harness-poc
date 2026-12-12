@REQ-7
Feature: CSV import and export
  Import shows a preview before anything is saved; export can be imported again without loss.

  @AC-7.1 @AC-7.2 @AC-7.3 @AC-7.4
  Scenario: Worked example of the import preview
    Given the sample data
    And the CSV file:
      """
      date,description,category,amount,type,note
      2026-11-28,Cinema,Entertainment,24.00,expense,
      2026-11-28,Cinema,Entertainment,24.00,expense,
      2026-11-29,Logo design,Consulting,750.00,income,"Logo, 2 rounds"
      2026-11-31,Bookshop,Shopping,18.50,expense,
      2026-11-30,Pharmacy,Health,-12.00,expense,
      """
    When I preview the import
    Then the preview has 2 valid rows, 1 duplicates and 2 errors
    And the valid rows are:
      | date       | description | category      | amount | type    | note           |
      | 2026-11-28 | Cinema      | Entertainment | 24.00  | expense |                |
      | 2026-11-29 | Logo design | Consulting    | 750.00 | income  | Logo, 2 rounds |
    And the duplicate rows are "3"
    And the errors are:
      | row | message                        |
      | 5   | 2026-11-31 is not a real date  |
      | 6   | amount must be greater than 0  |
    And the new categories are "Consulting (income)"

  @AC-7.1
  Scenario: Columns may come in any order and the note is optional
    Given an empty app
    And the CSV file:
      """
      type,amount,category,description,date
      expense,12.50,Food,Lunch,2026-11-03
      income,100.00,Salary,Pay,2026-11-01
      """
    When I preview the import
    Then the preview has 2 valid rows, 0 duplicates and 0 errors
    And the valid rows are:
      | date       | description | category | amount | type    | note |
      | 2026-11-03 | Lunch       | Food     | 12.50  | expense |      |
      | 2026-11-01 | Pay         | Salary   | 100.00 | income  |      |

  @AC-7.1
  Scenario: Quoted fields may contain commas, quotes and line breaks
    Given an empty app
    And a CSV file with a quoted note
    When I preview the import
    Then the preview has 1 valid rows, 0 duplicates and 0 errors
    And the first valid note is 'He said "hi", then left' followed by a line break and "bye"

  @AC-7.1
  Scenario: Windows line endings and a byte order mark are accepted
    Given an empty app
    And a CSV file written with a byte order mark and Windows line endings
    When I preview the import
    Then the preview has 1 valid rows, 0 duplicates and 0 errors

  @AC-7.1
  Scenario Outline: A header without a required column is rejected
    Given an empty app
    And a CSV file with the header "<header>"
    When I preview the import
    Then the import is rejected with "<message>"

    Examples:
      | header                              | message                     |
      | date,description,category,amount    | missing column: type        |
      | date,description,amount,type        | missing column: category    |
      | description,category,amount,type    | missing column: date        |

  @AC-7.2
  Scenario Outline: Each row is validated like a transaction
    Given an empty app
    And the CSV row "<row>"
    When I preview the import
    Then the errors are:
      | row | message   |
      | 2   | <message> |

    Examples:
      | row                                      | message                                          |
      | 2026-02-30,Lunch,Food,5.00,expense,      | 2026-02-30 is not a real date                    |
      | 2026-11-03,,Food,5.00,expense,           | description must have 1 to 80 characters         |
      | 2026-11-03,Lunch,Food,0,expense,         | amount must be greater than 0                    |
      | 2026-11-03,Lunch,Food,1000000.01,expense, | amount must be at most 1,000,000.00             |
      | 2026-11-03,Lunch,Food,1.234,expense,     | amount must have at most 2 decimals              |
      | 2026-11-03,Lunch,Food,five,expense,      | amount must be a number                          |
      | 2026-11-03,Lunch,Food,5.00,spend,        | type must be income or expense                   |
      | 2026-11-03,Lunch,Salary,5.00,expense,    | Salary is an income category and cannot be used for an expense |

  @AC-7.2
  Scenario: Valid rows are imported although other rows fail
    Given an empty app
    And the CSV file:
      """
      date,description,category,amount,type,note
      2026-11-03,Lunch,Food,5.00,expense,
      nonsense,Dinner,Food,9.00,expense,
      2026-11-05,Coffee,Food,2.50,expense,
      """
    When I preview the import
    Then the preview has 2 valid rows, 0 duplicates and 1 errors
    And the errors are:
      | row | message                         |
      | 3   | date must be written YYYY-MM-DD |

  @AC-7.3
  Scenario: A row equal to an existing transaction is a duplicate
    Given the sample data
    And the CSV file:
      """
      date,description,category,amount,type,note
      2026-11-03,Supermarket,Food,120.40,expense,
      2026-11-03,Supermarket,Food,120.41,expense,
      2026-11-03,Supermarket,Health,120.40,expense,
      """
    When I preview the import
    Then the preview has 2 valid rows, 1 duplicates and 0 errors
    And the duplicate rows are "2"

  @AC-7.4
  Scenario: Unknown categories are created with the type of the row
    Given an empty app
    And the CSV file:
      """
      date,description,category,amount,type,note
      2026-11-03,Rent share,Roommates,300.00,income,
      2026-11-04,Gift,Presents,30.00,expense,
      2026-11-05,Gift 2,presents,20.00,expense,
      2026-11-06,Lunch,food,8.00,expense,
      """
    When I preview the import
    Then the preview has 4 valid rows, 0 duplicates and 0 errors
    And the new categories are "Roommates (income), Presents (expense)"
    And the valid rows use the categories "Roommates, Presents, Presents, Food"

  @AC-7.4
  Scenario: A row with errors does not create a category
    Given an empty app
    And the CSV row "2026-11-31,Gift,Presents,30.00,expense,"
    When I preview the import
    Then the new categories are "none"

  @AC-7.5
  Scenario: Export and import give back the same transactions
    Given an empty app
    And the transactions:
      | date       | description        | category      | amount  | type    | note                |
      | 2026-11-01 | Salary             | Salary        | 5000.00 | income  |                     |
      | 2026-11-03 | Dinner, "late"     | Food          | 45.50   | expense | He said "hi", ok    |
      | 2026-11-04 | Café ☕            | Entertainment | 3.20    | expense | été                 |
    When I export the transactions as CSV
    Then the CSV starts with the header "date,description,category,amount,type,note"
    When I preview importing that CSV into an empty app
    Then the previewed transactions equal the original ones

  @AC-7.5
  Scenario: The sample data survives an export and import round trip
    Given the sample data
    When I export the transactions as CSV
    And I preview importing that CSV into an empty app
    Then the previewed transactions equal the original ones

  @AC-7.6
  Scenario: A file above 1 MB is rejected
    Given an empty app
    And a CSV file of 1048577 bytes
    When I preview the import
    Then the import is rejected with "file is larger than 1 MB"

  @AC-7.6
  Scenario Outline: The row limit is 5000
    Given an empty app
    And a CSV file with <rows> distinct rows
    When I preview the import
    Then <outcome>

    Examples:
      | rows | outcome                                                    |
      | 5000 | the preview has 5000 valid rows, 0 duplicates and 0 errors |
      | 5001 | the import is rejected with "file has more than 5000 rows" |
