@REQ-1
Feature: Record transactions
  As a household manager I record income and expenses that are valid and exact to the cent.

  @AC-1.1
  Scenario: A valid expense is accepted
    When I validate a transaction dated "2026-11-03" described "Supermarket" in "Food" for "120.40" as "expense"
    Then the transaction is valid

  @AC-1.1
  Scenario Outline: Field rules of a transaction
    When I validate a transaction dated "<date>" described "<description>" in "<category>" for "<amount>" as "<type>"
    Then the validation message is "<message>"

    Examples: dates
      | date       | description | category | amount | type    | message                         |
      | 2026-02-29 | Lunch       | Food     | 10.00  | expense | 2026-02-29 is not a real date   |
      | 2028-02-29 | Lunch       | Food     | 10.00  | expense | OK                              |
      | 2026-13-01 | Lunch       | Food     | 10.00  | expense | 2026-13-01 is not a real date   |
      | 03/11/2026 | Lunch       | Food     | 10.00  | expense | date must be written YYYY-MM-DD |
      |            | Lunch       | Food     | 10.00  | expense | date must be written YYYY-MM-DD |

    Examples: amounts
      | date       | description | category | amount     | type    | message                                    |
      | 2026-11-03 | Lunch       | Food     | 0.01       | expense | OK                                         |
      | 2026-11-03 | Lunch       | Food     | 0.00       | expense | amount must be greater than 0              |
      | 2026-11-03 | Lunch       | Food     | -5.00      | expense | amount must be greater than 0              |
      | 2026-11-03 | Lunch       | Food     | 1000000.00 | expense | OK                                         |
      | 2026-11-03 | Lunch       | Food     | 1000000.01 | expense | amount must be at most 1,000,000.00        |
      | 2026-11-03 | Lunch       | Food     | 10.001     | expense | amount must have at most 2 decimals        |
      | 2026-11-03 | Lunch       | Food     | abc        | expense | amount must be a number                    |

    Examples: description, category and type
      | date       | description | category | amount | type    | message                                          |
      | 2026-11-03 |             | Food     | 10.00  | expense | description must have 1 to 80 characters         |
      | 2026-11-03 | Lunch       | Nowhere  | 10.00  | expense | category Nowhere does not exist                  |
      | 2026-11-03 | Lunch       | Food     | 10.00  | refund  | type must be income or expense                   |

  @AC-1.1
  Scenario Outline: Description length limits
    When I validate a transaction with a description of <length> characters
    Then the validation message is "<message>"

    Examples:
      | length | message                                  |
      | 1      | OK                                       |
      | 80     | OK                                       |
      | 81     | description must have 1 to 80 characters |

  @AC-1.1
  Scenario Outline: Note length limits
    When I validate a transaction with a note of <length> characters
    Then the validation message is "<message>"

    Examples:
      | length | message                           |
      | 0      | OK                                |
      | 200    | OK                                |
      | 201    | note must have at most 200 characters |

  @AC-1.2
  Scenario Outline: Categories only fit their own type
    When I validate a transaction dated "2026-11-03" described "Test" in "<category>" for "10.00" as "<type>"
    Then the validation message is "<message>"

    Examples:
      | category   | type    | message                                                |
      | Food       | expense | OK                                                     |
      | Salary     | income  | OK                                                     |
      | Food       | income  | Food is an expense category and cannot be used for income |
      | Salary     | expense | Salary is an income category and cannot be used for an expense |
      | Other      | expense | OK                                                     |
      | Other income | income | OK                                                    |

  @AC-1.2
  Scenario: A custom category is accepted with its own type
    Given the custom expense category "Pets"
    When I validate a transaction dated "2026-11-03" described "Vet" in "Pets" for "55.00" as "expense"
    Then the transaction is valid

  @BR-1
  Scenario: Money adds up exactly to the cent
    Given an empty app
    And an expense of "0.10" on "2026-11-02" in "Food"
    And an expense of "0.20" on "2026-11-03" in "Food"
    When I open the report for "2026-11"
    Then the expenses are "0.30"

  @BR-1
  Scenario: Many small amounts do not drift
    Given an empty app
    And 1000 expenses of "0.01" in "Food" in "2026-11"
    When I open the report for "2026-11"
    Then the expenses are "10.00"

  @AC-1.3
  Scenario: The same data always gives the same numbers
    Given the sample data
    When I open the report for "2026-11" twice
    Then both reports are identical
