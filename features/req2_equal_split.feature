@REQ-2
Feature: Record expenses split equally
  As an organiser I want to record who paid how much for what, split equally between chosen participants.

  Background:
    Given a group "Ana, Bo, Cy"

  @AC-2.1 @AC-2.4 @BR-1
  Scenario: A valid equal expense is accepted
    Given an expense "Lunch" of "30.00" paid by "Ana" split equally between "Ana, Bo, Cy"
    When I settle up
    Then the request is accepted
    And the shares of expense 1 are "Ana 10.00, Bo 10.00, Cy 10.00"

  @AC-2.1
  Scenario Outline: Description length
    Given an expense with a description of <length> characters of "10.00" paid by "Ana" split equally between "Ana, Bo"
    When I settle up
    Then the request is <outcome>

    Examples:
      | length | outcome  |
      | 0      | rejected |
      | 1      | accepted |
      | 60     | accepted |
      | 61     | rejected |

  @AC-2.1
  Scenario: A missing description explains the rule
    Given an expense "  " of "10.00" paid by "Ana" split equally between "Ana, Bo"
    When I settle up
    Then there is an error at "expenses[0].description" saying "1 to 60"

  @AC-2.1
  Scenario: The payer must be in the group
    Given an expense "Taxi" of "10.00" paid by "Zed" split equally between "Ana, Bo"
    When I settle up
    Then there is an error at "expenses[0].payer" saying "not in the group"

  @AC-2.1
  Scenario: Participants must be in the group
    Given an expense "Taxi" of "10.00" paid by "Ana" split equally between "Ana, Zed"
    When I settle up
    Then there is an error at "expenses[0].split.participants[1]" saying "not in the group"

  @AC-2.1
  Scenario: At least one participant is needed
    Given an expense "Taxi" of "10.00" paid by "Ana" split equally between ""
    When I settle up
    Then there is an error at "expenses[0].split.participants" saying "at least one"

  @AC-2.1
  Scenario: A participant cannot be listed twice
    Given an expense "Taxi" of "10.00" paid by "Ana" split equally between "Bo, bo"
    When I settle up
    Then there is an error at "expenses[0].split.participants[1]" saying "listed twice"

  @AC-2.2
  Scenario: The payer pays for others only
    Given an expense "Gift" of "20.00" paid by "Ana" split equally between "Bo, Cy"
    When I settle up
    Then the request is accepted
    And the balance of "Ana" is "20.00"
    And the balance of "Bo" is "-10.00"
    And the balance of "Cy" is "-10.00"

  @AC-2.3
  Scenario Outline: Amount limits
    Given an expense "Big" of "<amount>" paid by "Ana" split equally between "Ana, Bo"
    When I settle up
    Then the request is <outcome>

    Examples:
      | amount     | outcome  |
      | 0.01       | accepted |
      | 1000000.00 | accepted |
      | 12.5       | accepted |
      | 0.00       | rejected |
      | -5.00      | rejected |
      | 1000000.01 | rejected |
      | 1.234      | rejected |
      | abc        | rejected |
      |            | rejected |

  @AC-2.3
  Scenario: Amount errors are explained
    Given an expense "Big" of "1000000.01" paid by "Ana" split equally between "Ana, Bo"
    When I settle up
    Then there is an error at "expenses[0].amount" saying "at most 1,000,000.00"

  @AC-2.3
  Scenario: Too many decimals are explained
    Given an expense "Big" of "1.234" paid by "Ana" split equally between "Ana, Bo"
    When I settle up
    Then there is an error at "expenses[0].amount" saying "2 decimal places"

  @AC-2.4 @BR-2
  Scenario: Leftover cents go to the first participants in listed order
    Given an expense "Dinner" of "10.00" paid by "Ana" split equally between "Ana, Bo, Cy"
    When I settle up
    Then the shares of expense 1 are "Ana 3.34, Bo 3.33, Cy 3.33"

  @AC-2.4 @BR-2
  Scenario: The listing order of the expense decides, not the group order
    Given an expense "Dinner" of "10.00" paid by "Ana" split equally between "Cy, Bo, Ana"
    When I settle up
    Then the shares of expense 1 are "Cy 3.34, Bo 3.33, Ana 3.33"

  @AC-2.4 @BR-2
  Scenario: Several leftover cents
    Given an expense "Snack" of "0.05" paid by "Ana" split equally between "Ana, Bo, Cy"
    When I settle up
    Then the shares of expense 1 are "Ana 0.02, Bo 0.02, Cy 0.01"

  @AC-2.4 @BR-2
  Scenario: One cent between three people
    Given an expense "Gum" of "0.01" paid by "Ana" split equally between "Ana, Bo, Cy"
    When I settle up
    Then the shares of expense 1 are "Ana 0.01, Bo 0.00, Cy 0.00"

  @AC-2.1
  Scenario: Several errors are all reported and nothing is computed
    Given an expense "" of "0.00" paid by "Zed" split equally between "Ana"
    When I settle up
    Then the request is rejected
    And there is an error at "expenses[0].description" saying "1 to 60"
    And there is an error at "expenses[0].amount" saying "greater than 0"
    And there is an error at "expenses[0].payer" saying "not in the group"
    And no balances or payments are returned
