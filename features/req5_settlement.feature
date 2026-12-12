@REQ-5
Feature: Get the settlement
  As a participant I want the list of payments that settles the group with as few payments as possible.

  @AC-5.1 @AC-5.2 @AC-5.3 @BR-5
  Scenario: Settlement of the worked example
    Given the worked example
    When I settle up
    Then the payments are:
      | from | to  | amount |
      | Cy   | Ana | 113.33 |
      | Bo   | Ana | 83.34  |
      | Dee  | Ana | 53.33  |
    And applying the payments leaves every balance at 0.00
    And there are at most 3 payments

  @AC-5.1 @BR-5
  Scenario: The biggest debtor pays the biggest creditor first
    Given a group "Ana, Bo, Cy, Dee"
    And an expense "Tickets" of "100.00" paid by "Ana" split by weights "Bo 3, Cy 1"
    And an expense "Snacks" of "20.00" paid by "Dee" split equally between "Bo"
    When I settle up
    Then the payments are:
      | from | to  | amount |
      | Bo   | Ana | 95.00  |
      | Cy   | Dee | 20.00  |
      | Cy   | Ana | 5.00   |
    And there are at most 3 payments

  @AC-5.4 @BR-5
  Scenario: Ties are broken by group order
    Given a group "Ana, Bo, Cy"
    And an expense "Hut" of "60.00" paid by "Cy" split equally between "Ana, Bo"
    When I settle up
    Then the payments are:
      | from | to | amount |
      | Ana  | Cy | 30.00  |
      | Bo   | Cy | 30.00  |

  @AC-5.2 @AC-5.4 @BR-5
  Scenario: Two independent pairs need two payments
    Given a group "Ana, Bo, Cy, Dee"
    And an expense "Coffee" of "10.00" paid by "Ana" split equally between "Bo"
    And an expense "Tea" of "10.00" paid by "Cy" split equally between "Dee"
    When I settle up
    Then the payments are:
      | from | to  | amount |
      | Bo   | Ana | 10.00  |
      | Dee  | Cy  | 10.00  |
    And there are at most 3 payments

  @AC-5.1 @AC-5.3
  Scenario: A person who pays and takes part is not asked to pay themselves
    Given a group "Ana, Bo"
    And an expense "Lunch" of "20.00" paid by "Ana" split equally between "Ana, Bo"
    When I settle up
    Then the payments are:
      | from | to  | amount |
      | Bo   | Ana | 10.00  |

  @AC-5.5
  Scenario: Everyone is already even
    Given a group "Ana, Bo"
    And an expense "Lunch" of "20.00" paid by "Ana" split equally between "Ana, Bo"
    And an expense "Dinner" of "20.00" paid by "Bo" split equally between "Ana, Bo"
    When I settle up
    Then the message is "Everyone is settled"
    And there are no payments

  @AC-5.5
  Scenario: No expenses means everyone is settled
    Given a group "Ana, Bo"
    When I settle up
    Then the message is "Everyone is settled"
    And there are no payments

  @AC-5.4 @NFR-2
  Scenario: The same input always gives the same output
    Given the worked example
    When I settle up twice
    Then both results are identical

  @AC-5.1 @AC-5.2 @AC-5.3
  Scenario: Many people and expenses still settle exactly
    Given a generated group of 20 people with 200 expenses
    When I settle up
    Then the balances add up to "0.00"
    And applying the payments leaves every balance at 0.00
    And no payment is from a person to themselves or for 0.00
    And the number of payments is less than the number of people with a balance
