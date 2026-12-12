@REQ-8
Feature: Sample data
  "Load sample data" replaces the data with the dataset of the requirements and selects November 2026.

  @AC-8.2
  Scenario: The sample dataset has the documented content
    Given the sample data
    Then the sample has these counts:
      | what                   | count |
      | transactions           | 25    |
      | transactions in 2026-11 | 10    |
      | recurring rules        | 2     |
      | budget limits in 2026-11 | 6   |
      | goals                  | 2     |
    And the selected month of the sample is "2026-11"

  @AC-8.2
  Scenario: The earlier months follow the documented pattern
    Given the sample data
    Then the supermarket expenses of June to October are "300.00, 320.00, 280.00, 310.00, 350.00"
    And every earlier month has a salary of "5000.00" on the 1st and rent of "1500.00" on the 1st

  @AC-8.2
  Scenario: Sample data is valid by the rules of the transactions
    Given the sample data
    Then every sample transaction is valid

  @AC-8.1 @AC-8.3
  Scenario: Backups keep the data exactly
    Given the sample data
    When I save the data to JSON and read it back
    Then the data is identical
