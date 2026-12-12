@REQ-1
Feature: Transaction list
  Search, filter, sort and page through the transactions of the selected month (section 4.3).

  @AC-1.3 @BR-9
  Scenario: Default order is newest first, equal dates by description then amount
    Given an empty app
    And the transactions:
      | date       | description | category | amount | type    | note |
      | 2026-11-02 | Beta        | Food     | 5.00   | expense |      |
      | 2026-11-02 | Alpha       | Food     | 9.00   | expense |      |
      | 2026-11-02 | Alpha       | Food     | 3.00   | expense |      |
      | 2026-11-05 | Zed         | Food     | 1.00   | expense |      |
      | 2026-10-31 | Old         | Food     | 1.00   | expense |      |
    When I list the transactions of "2026-11" with:
      | key | value |
    Then the descriptions are "Zed, Alpha, Alpha, Beta"
    And the amounts are "1.00, 3.00, 9.00, 5.00"

  @AC-1.3 @BR-9
  Scenario: Sorting by amount keeps a deterministic order for equal amounts
    Given an empty app
    And the transactions:
      | date       | description | category | amount | type    | note |
      | 2026-11-02 | Beta        | Food     | 5.00   | expense |      |
      | 2026-11-09 | Gamma       | Food     | 5.00   | expense |      |
      | 2026-11-02 | Alpha       | Food     | 5.00   | expense |      |
      | 2026-11-03 | Delta       | Food     | 7.00   | expense |      |
    When I list the transactions of "2026-11" with:
      | key  | value  |
      | sort | amount |
      | dir  | asc    |
    Then the descriptions are "Gamma, Alpha, Beta, Delta"

  @AC-1.3
  Scenario Outline: Sorting by each column
    Given the sample data
    When I list the transactions of "2026-11" with:
      | key  | value  |
      | sort | <sort> |
      | dir  | <dir>  |
    Then the first description is "<first>"

    Examples:
      | sort        | dir  | first                  |
      | amount      | desc | Salary                 |
      | amount      | asc  | Streaming subscription |
      | description | asc  | Bakery and market      |
      | description | desc | Taxi to airport        |
      | date        | asc  | Rent                   |
      | date        | desc | Gym membership         |
      | category    | asc  | Streaming subscription |

  @AC-1.3
  Scenario: Search is case-insensitive and looks in description and note
    Given an empty app
    And the transactions:
      | date       | description | category | amount | type    | note          |
      | 2026-11-02 | SuperMarket | Food     | 5.00   | expense |               |
      | 2026-11-03 | Fuel        | Transport| 9.00   | expense | super unleaded|
      | 2026-11-04 | Rent        | Housing  | 9.00   | expense |               |
    When I list the transactions of "2026-11" with:
      | key    | value |
      | search | SUPER |
    Then the descriptions are "Fuel, SuperMarket"

  @AC-1.3
  Scenario Outline: Filters
    Given the sample data
    When I list the transactions of "2026-11" with:
      | key      | value      |
      | type     | <type>     |
      | category | <category> |
      | min      | <min>      |
      | max      | <max>      |
    Then the list shows <count> rows of <count>

    Examples:
      | type    | category  | min    | max    | count |
      | income  |           |        |        | 1     |
      | expense |           |        |        | 11    |
      |         | Food      |        |        | 5     |
      | expense | Transport |        |        | 2     |
      |         |           | 100.00 | 120.40 | 2     |
      |         |           | 1500   |        | 2     |
      |         |           |        | 15.99  | 1     |
      |         | Food      | 70     | 100    | 2     |

  @AC-1.3
  Scenario: Paging shows twenty rows and the range label
    Given an empty app
    And 57 expenses in "Food" in "2026-11"
    When I list the transactions of "2026-11" with:
      | key  | value |
      | page | 2     |
    Then the list shows 20 rows of 57
    And the range label is "Showing 21–40 of 57"

  @AC-1.3
  Scenario Outline: First and last page
    Given an empty app
    And 57 expenses in "Food" in "2026-11"
    When I list the transactions of "2026-11" with:
      | key  | value  |
      | page | <page> |
    Then the list shows <rows> rows of 57
    And the range label is "<label>"

    Examples:
      | page | rows | label               |
      | 1    | 20   | Showing 1–20 of 57  |
      | 3    | 17   | Showing 41–57 of 57 |
      | 9    | 17   | Showing 41–57 of 57 |

  @AC-1.3
  Scenario: An empty list
    Given an empty app
    When I list the transactions of "2026-11" with:
      | key | value |
    Then the list shows 0 rows of 0
    And the range label is "Showing 0 of 0"

  @AC-1.3
  Scenario: The footer totals cover the filtered rows
    Given the sample data
    When I list the transactions of "2026-11" with:
      | key      | value |
      | category | Food  |
    Then the footer shows income "0.00" expenses "390.30" and net "-390.30"

  @AC-1.3
  Scenario: The footer totals cover all pages, not only the visible one
    Given the sample data
    When I list the transactions of "2026-11" with:
      | key | value |
    Then the footer shows income "5000.00" expenses "2206.54" and net "2793.46"
    And the list shows 12 rows of 12
