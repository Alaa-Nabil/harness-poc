@REQ-3
Feature: Monthly budgets
  A budget limits the monthly spending of one expense category.

  @AC-3.2 @BR-5 @BR-6
  Scenario Outline: Spent, remaining, percentage and status
    Given an empty app
    And a budget of "<limit>" for "Food" in "2026-11"
    And an expense of "<spent>" on "2026-11-10" in "Food"
    When I open the report for "2026-11"
    Then the budget line of "Food" is spent "<spent>" remaining "<remaining>" percentage "<percent>" status "<status>"

    Examples: status borders
      | limit   | spent   | remaining | percent | status |
      | 1000.00 | 0.01    | 999.99    | 0.0     | under  |
      | 1000.00 | 799.00  | 201.00    | 79.9    | under  |
      | 1000.00 | 800.00  | 200.00    | 80.0    | near   |
      | 1000.00 | 1000.00 | 0.00      | 100.0   | near   |
      | 1000.00 | 1000.01 | -0.01     | 100.0   | over   |
      | 1000.00 | 1100.00 | -100.00   | 110.0   | over   |

    Examples: rounding half up to one decimal
      | limit | spent | remaining | percent | status |
      | 3.00  | 1.00  | 2.00      | 33.3    | under  |
      | 3.00  | 2.00  | 1.00      | 66.7    | under  |
      | 16.00 | 1.00  | 15.00     | 6.3     | under  |
      | 8.00  | 1.00  | 7.00      | 12.5    | under  |

    Examples: zero limit
      | limit | spent | remaining | percent | status |
      | 0.00  | 10.00 | -10.00    | —       | over   |

  @AC-3.2 @BR-5
  Scenario: A budget without spending is under
    Given an empty app
    And a budget of "50.00" for "Food" in "2026-11"
    When I open the report for "2026-11"
    Then the budget line of "Food" is spent "0.00" remaining "50.00" percentage "0.0" status "under"

  @AC-3.2 @BR-5
  Scenario: Only expenses of the month count as spent
    Given an empty app
    And a budget of "100.00" for "Food" in "2026-11"
    And an expense of "30.00" on "2026-11-30" in "Food"
    And an expense of "40.00" on "2026-12-01" in "Food"
    And an expense of "20.00" on "2026-10-31" in "Food"
    And an expense of "5.00" on "2026-11-02" in "Transport"
    When I open the report for "2026-11"
    Then the budget line of "Food" is spent "30.00" remaining "70.00" percentage "30.0" status "under"

  @AC-3.2
  Scenario: Worked example of the sample month
    Given the sample data
    When I open the report for "2026-11"
    Then the budget lines are:
      | category      | limit   | spent   | remaining | percent | status |
      | Housing       | 1500.00 | 1500.00 | 0.00      | 100.0   | near   |
      | Food          | 400.00  | 390.30  | 9.70      | 97.6    | near   |
      | Transport     | 150.00  | 165.00  | -15.00    | 110.0   | over   |
      | Utilities     | 120.00  | 95.25   | 24.75     | 79.4    | under  |
      | Entertainment | 50.00   | 15.99   | 34.01     | 32.0    | under  |
      | Health        | 60.00   | 40.00   | 20.00     | 66.7    | under  |
    And the total budget is "2280.00" and the total spent is "2206.54"

  @AC-3.1
  Scenario: A month without budgets uses the latest earlier month
    Given an empty app
    And a budget of "100.00" for "Food" in "2026-09"
    And a budget of "200.00" for "Food" in "2026-06"
    When I open the report for "2026-11"
    Then the budget lines are:
      | category | limit  | spent | remaining | percent | status |
      | Food     | 100.00 | 0.00  | 100.00    | 0.0     | under  |

  @AC-3.1
  Scenario: A month with its own budgets does not mix with earlier ones
    Given an empty app
    And a budget of "100.00" for "Food" in "2026-09"
    And a budget of "80.00" for "Transport" in "2026-09"
    And a budget of "150.00" for "Food" in "2026-11"
    When I open the report for "2026-11"
    Then the budget lines are:
      | category | limit  | spent | remaining | percent | status |
      | Food     | 150.00 | 0.00  | 150.00    | 0.0     | under  |

  @AC-3.1
  Scenario: Before the first budget month there are no budget lines
    Given an empty app
    And a budget of "100.00" for "Food" in "2026-09"
    When I open the report for "2026-08"
    Then there are no budget lines

  @AC-3.1
  Scenario Outline: Budget limits must not be negative
    When I validate a budget limit "<limit>" for "<category>"
    Then the validation message is "<message>"

    Examples:
      | limit | category | message                                  |
      | 0.00  | Food     | OK                                       |
      | 10.50 | Food     | OK                                       |
      | -0.01 | Food     | limit must be 0.00 or more               |
      | 10.505 | Food    | limit must have at most 2 decimals       |
      | 10.00 | Salary   | Salary is not an expense category        |
      | 10.00 | Nowhere  | category Nowhere does not exist          |
