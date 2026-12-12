@REQ-2
Feature: Recurring rules
  A rule creates one transaction every month between its start and end month.

  @AC-2.1
  Scenario Outline: Rule fields
    When I validate a recurring rule with category "Health" amount "40.00" type "expense" day <day> start "<start>" end "<end>"
    Then the validation message is "<message>"

    Examples:
      | day | start   | end     | message                                  |
      | 1   | 2026-06 |         | OK                                       |
      | 31  | 2026-06 | 2026-08 | OK                                       |
      | 0   | 2026-06 |         | day must be between 1 and 31             |
      | 32  | 2026-06 |         | day must be between 1 and 31             |
      | 5   | 2026-6  |         | start must be a month written YYYY-MM    |
      | 5   | 2026-06 | 2026-05 | end must not be before start             |

  @AC-2.2 @BR-3
  Scenario Outline: A short month moves the day to the last day
    Given a recurring rule "Gym" in "Health" for "40.00" as "expense" on day <day> from "2026-01"
    When I generate the rule for "<month>"
    Then the generated date is "<date>"

    Examples:
      | day | month   | date       |
      | 31  | 2026-11 | 2026-11-30 |
      | 31  | 2026-12 | 2026-12-31 |
      | 31  | 2026-02 | 2026-02-28 |
      | 31  | 2028-02 | 2028-02-29 |
      | 29  | 2026-02 | 2026-02-28 |
      | 29  | 2028-02 | 2028-02-29 |
      | 30  | 2026-04 | 2026-04-30 |
      | 5   | 2026-11 | 2026-11-05 |

  @AC-2.2
  Scenario Outline: One transaction from start to end month, both included
    Given a recurring rule "Streaming" in "Entertainment" for "15.99" as "expense" on day 5 from "2026-06" until "2026-08"
    When I generate the rule for "<month>"
    Then <outcome>

    Examples:
      | month   | outcome                           |
      | 2026-05 | nothing is generated              |
      | 2026-06 | the generated date is "2026-06-05" |
      | 2026-07 | the generated date is "2026-07-05" |
      | 2026-08 | the generated date is "2026-08-05" |
      | 2026-09 | nothing is generated              |

  @AC-2.2
  Scenario: A rule without end month keeps producing
    Given a recurring rule "Streaming" in "Entertainment" for "15.99" as "expense" on day 5 from "2026-06"
    When I generate the rule for "2035-01"
    Then the generated date is "2035-01-05"

  @AC-2.3 @BR-2
  Scenario: Generated transactions are marked recurring and counted in the totals
    Given the sample data
    When I open the report for "2026-11"
    Then the generated transactions are:
      | date       | description            | category      | amount |
      | 2026-11-05 | Streaming subscription | Entertainment | 15.99  |
      | 2026-11-30 | Gym membership         | Health        | 40.00  |
    And every generated transaction is marked as recurring
    And the expenses are "2206.54"

  @AC-2.3
  Scenario: Generated transactions show up in the transaction list
    Given the sample data
    When I list the transactions of "2026-11" searching "gym"
    Then the list shows 1 row of 1
    And the first row is recurring

  @AC-2.4
  Scenario: Editing a rule changes the current and future months only
    Given the sample data
    When I edit the rule "Streaming subscription" from "2026-11" setting the amount to "17.99"
    And I open the report for "2026-10"
    Then the generated transactions are:
      | date       | description            | category      | amount |
      | 2026-10-05 | Streaming subscription | Entertainment | 15.99  |
      | 2026-10-31 | Gym membership         | Health        | 40.00  |
    When I open the report for "2026-12"
    Then the generated transactions are:
      | date       | description            | category      | amount |
      | 2026-12-05 | Streaming subscription | Entertainment | 17.99  |
      | 2026-12-31 | Gym membership         | Health        | 40.00  |

  @AC-2.4
  Scenario: Editing a rule that has not started yet changes it in place
    Given a recurring rule "Course" in "Other" for "20.00" as "expense" on day 1 from "2027-01"
    When I edit that rule from "2026-11" setting the amount to "25.00"
    Then there is exactly 1 rule and its amount is "25.00"
