@REQ-1
Feature: Account and lines
  As an account holder I have one to five lines, each with a number, a user name, a plan and a plan history.

  Background:
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"

  @AC-1.1
  Scenario: A valid line is accepted
    When I request the overview of "Test"
    Then the request succeeds
    And the result "line.msisdn" is "0700 555 0001"

  @AC-1.1
  Scenario Outline: The MSISDN must have the format 4 digits, space, 3 digits, space, 4 digits
    When I edit line "Test" and set "msisdn" to "<msisdn>"
    And I request the overview of "Test"
    Then the request fails with status 400
    And the error at "account.lines[0].msisdn" says "MSISDN must look like 0700 555 0101"

    Examples:
      | msisdn         |
      | 07005550101    |
      | 0700 555 010   |
      | 0700 555 01011 |
      | 0700-555-0101  |
      | 070 0555 0101  |
      | abcd efg hijk  |

  @AC-1.1
  Scenario: The MSISDN must be unique in the account
    Given an account with 2 lines
    When I edit line "Line 2" and set "msisdn" to "0700 555 0001"
    And I request the overview of "Line 1"
    Then the request fails with status 400
    And the error at "account.lines[1].msisdn" says "MSISDN 0700 555 0001 is used by more than one line"

  @AC-1.1
  Scenario Outline: The user name has 1 to 30 characters
    When I edit line "Test" and set "name" to "<name>"
    And I request the overview of "<lookup>"
    Then the request <outcome>

    Examples:
      | name                            | lookup                          | outcome                  |
      | A                               | A                               | succeeds                 |
      | AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA  | AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA  | succeeds                 |
      | AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA | AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA | fails with status 400    |

  @AC-1.1
  Scenario: An empty user name is rejected
    When I edit line "Test" and set "name" to ""
    And I request the overview of ""
    Then the request fails with status 400

  @AC-1.1
  Scenario Outline: An account has 1 to 5 lines
    Given an account with <count> lines
    When I request the overview of "Line 1"
    Then the request <outcome>

    Examples:
      | count | outcome                |
      | 1     | succeeds               |
      | 5     | succeeds               |
      | 6     | fails with status 400  |

  @AC-1.1
  Scenario: An account without lines is rejected
    Given an account with 0 lines
    When I post "/api/bill" with body:
      """
      {"account": "$account", "cycle": "2026-10"}
      """
    Then the request fails with status 400
    And the error at "account.lines" says "An account has 1 to 5 lines"

  @AC-1.1
  Scenario: A line needs a plan history with a valid plan and date
    When I edit line "Test" and set "plan_history" to "[]"
    And I request the overview of "Test"
    Then the request fails with status 400
    And the error at "account.lines[0].plan_history" says "plan_history needs at least one entry"

  @AC-1.1
  Scenario: A plan history with an unknown plan is rejected
    When I set the plan history of "Test" to:
      """
      [{"plan": "gold", "from": "2026-01-01"}]
      """
    And I request the overview of "Test"
    Then the request fails with status 400
    And the error at "account.lines[0].plan_history[0].plan" says "plan must be one of start5, plus20, max"

  @AC-1.2
  Scenario: Each line has its own figures
    Given the sample account
    When I request the overview of "Sam"
    Then the result "used.data_mb" is "17408"
    When I request the overview of "Mia"
    Then the result "used.data_mb" is "1500"
    And the result "line.name" is "Mia"

  @AC-1.2
  Scenario: The account view sums all lines
    Given the sample account
    When I request the account bill for cycle "2026-10"
    Then the result "lines" has 2 items
    And the result "total" is "72.35"
