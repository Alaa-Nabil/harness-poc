@REQ-5
Feature: Savings goals
  Goals show progress and the month in which they will be reached.

  @AC-5.1
  Scenario Outline: Goal fields
    When I validate a goal named "<name>" with target "<target>" saved "<saved>" and monthly "<monthly>"
    Then the validation message is "<message>"

    Examples:
      | name  | target  | saved  | monthly | message                                  |
      | Trip  | 1000.00 | 0.00   | 0.00    | OK                                       |
      | Trip  | 0.01    | 0.00   | 0.00    | OK                                       |
      |       | 1000.00 | 0.00   | 0.00    | name must have 1 to 40 characters        |
      | Trip  | 0.00    | 0.00   | 0.00    | target must be greater than 0            |
      | Trip  | 1000.00 | -1.00  | 0.00    | saved must be 0.00 or more               |
      | Trip  | 1000.00 | 0.00   | -1.00   | monthly must be 0.00 or more             |

  @AC-5.1
  Scenario Outline: Goal name length
    When I validate a goal with a name of <length> characters
    Then the validation message is "<message>"

    Examples:
      | length | message                           |
      | 40     | OK                                |
      | 41     | name must have 1 to 40 characters |

  @AC-5.2 @BR-8
  Scenario: Worked example of the sample goals
    Given the sample data
    When I open the report for "2026-11"
    Then the goals are:
      | name           | progress | months remaining | projected | status      |
      | Emergency fund | 65.0     | 7                | 2027-06   | in progress |
      | New laptop     | 100.0    | 0                | —         | Reached     |

  @AC-5.2 @BR-8
  Scenario Outline: Progress and projection
    Given an empty app
    And a goal "Trip" with target "<target>" saved "<saved>" and monthly "<monthly>"
    When I open the report for "<month>"
    Then the goals are:
      | name | progress   | months remaining | projected   | status   |
      | Trip | <progress> | <months>         | <projected> | <status> |

    Examples:
      | target   | saved   | monthly | month   | progress | months | projected | status      |
      | 10000.00 | 6500.00 | 300.00  | 2026-11 | 65.0     | 12     | 2027-11   | in progress |
      | 10000.00 | 6500.00 | 500.00  | 2026-11 | 65.0     | 7      | 2027-06   | in progress |
      | 1000.00  | 999.99  | 100.00  | 2026-12 | 100.0    | 1      | 2027-01   | in progress |
      | 1000.00  | 1000.00 | 0.00    | 2026-11 | 100.0    | 0      | —         | Reached     |
      | 1000.00  | 1200.00 | 10.00   | 2026-11 | 100.0    | 0      | —         | Reached     |
      | 1000.00  | 250.00  | 0.00    | 2026-11 | 25.0     | —      | —         | no projection |
      | 3.00     | 1.00    | 1.00    | 2026-11 | 33.3     | 2      | 2027-01   | in progress |

@REQ-6
Feature: Alerts
  Alerts tell the user which budgets and goals need attention.

  @AC-6.1
  Scenario: Worked example of the sample month
    Given the sample data
    When I open the report for "2026-11"
    Then the alerts are:
      | message                              |
      | Transport is over budget by 15.00    |
      | Housing is at 100.0% of its budget   |
      | Food is at 97.6% of its budget       |

  @AC-6.1
  Scenario Outline: Which budgets raise an alert
    Given an empty app
    And a budget of "1000.00" for "Food" in "2026-11"
    And an expense of "<spent>" on "2026-11-10" in "Food"
    When I open the report for "2026-11"
    Then the alerts are "<alerts>"

    Examples:
      | spent   | alerts                                  |
      | 799.00  | none                                    |
      | 800.00  | Food is at 80.0% of its budget          |
      | 1000.00 | Food is at 100.0% of its budget         |
      | 1000.01 | Food is over budget by 0.01             |
      | 1250.50 | Food is over budget by 250.50           |

  @AC-6.1
  Scenario: Over-budget alerts come first, then the highest percentage
    Given an empty app
    And a budget of "100.00" for "Food" in "2026-11"
    And a budget of "100.00" for "Health" in "2026-11"
    And a budget of "100.00" for "Transport" in "2026-11"
    And a budget of "100.00" for "Utilities" in "2026-11"
    And an expense of "85.00" on "2026-11-10" in "Food"
    And an expense of "95.00" on "2026-11-10" in "Health"
    And an expense of "101.00" on "2026-11-10" in "Transport"
    And an expense of "150.00" on "2026-11-10" in "Utilities"
    When I open the report for "2026-11"
    Then the alerts are "Utilities is over budget by 50.00; Transport is over budget by 1.00; Health is at 95.0% of its budget; Food is at 85.0% of its budget"

  @AC-6.1
  Scenario: A zero limit with spending is an over-budget alert
    Given an empty app
    And a budget of "0.00" for "Food" in "2026-11"
    And an expense of "5.00" on "2026-11-10" in "Food"
    When I open the report for "2026-11"
    Then the alerts are "Food is over budget by 5.00"

  @AC-6.2 @BR-8
  Scenario Outline: A goal that takes more than ten years raises an alert
    Given an empty app
    And a goal "Boat" with target "<target>" saved "0.00" and monthly "<monthly>"
    When I open the report for "2026-11"
    Then the alerts are "<alerts>"

    Examples:
      | target    | monthly | alerts                                                       |
      | 12000.00  | 100.00  | none                                                         |
      | 12001.00  | 100.00  | Goal Boat will not be reached at the current contribution    |
      | 100000.00 | 100.00  | Goal Boat will not be reached at the current contribution    |

  @AC-6.2
  Scenario: A goal without contribution that is not reached does not raise the alert
    Given an empty app
    And a goal "Boat" with target "500.00" saved "10.00" and monthly "0.00"
    When I open the report for "2026-11"
    Then the alerts are "none"
