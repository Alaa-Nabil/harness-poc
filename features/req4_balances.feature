@REQ-4
Feature: See balances
  As a participant I want to see each person's total paid, total share and balance.

  @AC-4.1 @BR-4
  Scenario: Paid, share and balance per person
    Given a group "Ana, Bo, Cy"
    And an expense "Lunch" of "30.00" paid by "Ana" split equally between "Ana, Bo"
    When I settle up
    Then "Ana" paid "30.00" has a share of "15.00" and a balance of "15.00"
    And "Bo" paid "0.00" has a share of "15.00" and a balance of "-15.00"

  @AC-4.1
  Scenario: People without expenses are listed with balance 0.00
    Given a group "Ana, Bo, Cy"
    And an expense "Lunch" of "30.00" paid by "Ana" split equally between "Ana, Bo"
    When I settle up
    Then the people listed are "Ana, Bo, Cy"
    And the balance of "Cy" is "0.00"

  @AC-4.1
  Scenario: A group with no expenses at all
    Given a group "Ana, Bo"
    When I settle up
    Then the people listed are "Ana, Bo"
    And the balance of "Ana" is "0.00"
    And the balance of "Bo" is "0.00"

  @AC-4.2 @BR-1
  Scenario: Balances of the worked example
    Given the worked example
    When I settle up
    Then the balance of "Ana" is "250.00"
    And the balance of "Bo" is "-83.34"
    And the balance of "Cy" is "-113.33"
    And the balance of "Dee" is "-53.33"
    And the balances add up to "0.00"

  @AC-4.2 @BR-4
  Scenario: Total shares of the worked example
    Given the worked example
    When I settle up
    Then the share of "Ana" is "160.00"
    And the share of "Bo" is "173.34"
    And the share of "Cy" is "173.33"
    And the share of "Dee" is "173.33"

  @AC-4.2 @BR-1
  Scenario: Balances add up to zero when cents are awkward
    Given a group "Ana, Bo, Cy"
    And an expense "A" of "0.01" paid by "Ana" split equally between "Ana, Bo, Cy"
    And an expense "B" of "100.00" paid by "Bo" split by weights "Ana 1, Bo 6, Cy 6"
    And an expense "C" of "33.33" paid by "Cy" split equally between "Ana, Bo, Cy"
    When I settle up
    Then the balances add up to "0.00"
