@REQ-4
Feature: Dashboard figures
  The dashboard shows exact figures for the selected month.

  Background:
    Given the sample data

  @AC-4.1 @BR-2 @BR-4
  Scenario: Worked example, November 2026
    When I open the report for "2026-11"
    Then the income is "5000.00"
    And the expenses are "2206.54"
    And the net is "2793.46"
    And the savings rate is "55.9" in the API and "55.87" on the dashboard

  @AC-4.1 @BR-4
  Scenario: Worked example, October 2026
    When I open the report for "2026-10"
    Then the income is "5000.00"
    And the expenses are "1905.99"
    And the net is "3094.01"

  @AC-4.2
  Scenario: Spending by category, largest first
    When I open the report for "2026-11"
    Then the spending by category is:
      | category      | amount  | percent |
      | Housing       | 1500.00 | 68.0    |
      | Food          | 390.30  | 17.7    |
      | Transport     | 165.00  | 7.5     |
      | Utilities     | 95.25   | 4.3     |
      | Health        | 40.00   | 1.8     |
      | Entertainment | 15.99   | 0.7     |

  @AC-4.2 @BR-9
  Scenario: Categories with the same amount are ordered by name
    Given an empty app
    And an expense of "10.00" on "2026-11-02" in "Transport"
    And an expense of "10.00" on "2026-11-03" in "Food"
    And an expense of "10.00" on "2026-11-04" in "Health"
    When I open the report for "2026-11"
    Then the spending by category lists "Food, Health, Transport" in that order

  @AC-4.2
  Scenario: Categories without spending are not listed
    Given an empty app
    And an expense of "10.00" on "2026-11-02" in "Food"
    And an income of "99.00" on "2026-11-02" in "Salary"
    When I open the report for "2026-11"
    Then the spending by category lists "Food" in that order

  @AC-4.3
  Scenario: Six months ending with the selected month, oldest first
    When I open the report for "2026-11"
    Then the series is:
      | month   | income  | expenses |
      | 2026-06 | 5000.00 | 1855.99  |
      | 2026-07 | 5000.00 | 1875.99  |
      | 2026-08 | 5000.00 | 1835.99  |
      | 2026-09 | 5000.00 | 1865.99  |
      | 2026-10 | 5000.00 | 1905.99  |
      | 2026-11 | 5000.00 | 2206.54  |

  @AC-4.3
  Scenario: Months without data are zero
    Given an empty app
    And an expense of "10.00" on "2026-11-02" in "Food"
    When I open the report for "2026-11"
    Then the series is:
      | month   | income | expenses |
      | 2026-06 | 0.00   | 0.00     |
      | 2026-07 | 0.00   | 0.00     |
      | 2026-08 | 0.00   | 0.00     |
      | 2026-09 | 0.00   | 0.00     |
      | 2026-10 | 0.00   | 0.00     |
      | 2026-11 | 0.00   | 10.00    |

  @AC-4.3
  Scenario: The series crosses the year boundary
    Given an empty app
    When I open the report for "2027-02"
    Then the series months are "2026-09, 2026-10, 2026-11, 2026-12, 2027-01, 2027-02"

  @AC-4.4 @BR-7
  Scenario: Worked example of the change against October
    When I open the report for "2026-11"
    Then the income change is "0.0"
    And the expenses change is "15.8"
    And the net change is "-9.7"

  @AC-4.4 @BR-7
  Scenario Outline: Change against the previous month
    Given an empty app
    And the October expenses are "<previous>" and the November expenses are "<current>"
    When I open the report for "2026-11"
    Then the expenses change is "<change>"

    Examples:
      | previous | current | change |
      | 100.00   | 150.00  | 50.0   |
      | 300.00   | 100.00  | -66.7  |
      | 3.00     | 4.00    | 33.3   |
      | 2000.00  | 2001.00 | 0.1    |
      | 2000.00  | 1999.00 | -0.1   |
      | 100.00   | 100.00  | 0.0    |
      | 0.00     | 10.00   | new    |
      | 0.00     | 0.00    | 0.0    |

  @AC-4.4 @BR-7
  Scenario: A negative previous net still shows a rise as a rise
    Given an empty app
    And an expense of "100.00" on "2026-10-10" in "Food"
    And an income of "50.00" on "2026-11-10" in "Salary"
    When I open the report for "2026-11"
    Then the net change is "150.0"

  @BR-4
  Scenario Outline: Savings rate rounding
    Given an empty app
    And an income of "<income>" on "2026-11-01" in "Salary"
    And an expense of "<expense>" on "2026-11-02" in "Food"
    When I open the report for "2026-11"
    Then the savings rate is "<api>" in the API and "<ui>" on the dashboard

    Examples:
      | income  | expense | api   | ui     |
      | 800.00  | 799.00  | 0.1   | 0.13   |
      | 5000.00 | 2206.54 | 55.9  | 55.87  |
      | 100.00  | 100.00  | 0.0   | 0.00   |
      | 100.00  | 150.00  | -50.0 | -50.00 |
      | 3.00    | 1.00    | 66.7  | 66.67  |

  @BR-4
  Scenario: Without income the savings rate is a dash
    Given an empty app
    And an expense of "10.00" on "2026-11-02" in "Food"
    When I open the report for "2026-11"
    Then the savings rate is "—" in the API and "—" on the dashboard

  @AC-4.1
  Scenario: An empty month reports zeros
    Given an empty app
    When I open the report for "2026-11"
    Then the income is "0.00"
    And the expenses are "0.00"
    And the net is "0.00"
    And there are no alerts
