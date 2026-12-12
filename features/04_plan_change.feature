@REQ-4
Feature: Plan change
  A plan change takes effect today or on the first day of the next cycle; the fee is pro-rated by days.

  Background:
    Given the sample account

  @AC-4.1 @AC-4.2 @BR-4
  Scenario: Change today shows both pro-rated fees and the new allowances
    When I preview a plan change of "Sam" to "Max Unlimited" effective "2026-11-20"
    Then the request succeeds
    And the result "cycle" is "2026-11"
    And the result "old.name" is "Plus 20"
    And the result "old.days" is "19"
    And the result "old.fee_prorated" is "12.67"
    And the result "new.name" is "Max Unlimited"
    And the result "new.days" is "11"
    And the result "new.fee_prorated" is "12.83"
    And the result "new.allowances.data_mb" is "null"
    And the result "new.allowances.minutes" is "null"
    And the result "new.allowances.sms" is "null"

  @AC-4.2
  Scenario: The new allowances of a limited plan are shown
    When I preview a plan change of "Sam" to "Start 5" effective "2026-11-20"
    Then the result "new.allowances.data_mb" is "5120"
    And the result "new.allowances.minutes" is "200"
    And the result "new.allowances.sms" is "100"
    And the result "new.fee_prorated" is "3.67"
    And the result "old.fee_prorated" is "12.67"

  @AC-4.1 @BR-4
  Scenario: Change on the first day of the next cycle
    When I preview a plan change of "Sam" to "Max Unlimited" effective "2026-12-01"
    Then the request succeeds
    And the result "cycle" is "2026-12"
    And the result "new.days" is "31"
    And the result "new.fee_prorated" is "35.00"
    And the result "old.fee_prorated" is "0.00"

  @AC-4.1
  Scenario Outline: The effective date must be today or the first day of the next cycle
    When I preview a plan change of "Sam" to "Max Unlimited" effective "<date>"
    Then the request fails with status 400
    And the error at "effective_date" says "Effective date must be today (2026-11-20) or the first day of the next cycle (2026-12-01)"

    Examples:
      | date       |
      | 2026-11-19 |
      | 2026-11-25 |
      | 2026-12-02 |
      | 2026-02-30 |

  @AC-4.1
  Scenario: The new plan must differ from the current plan
    When I preview a plan change of "Sam" to "Plus 20" effective "2026-11-20"
    Then the request fails with status 400
    And the error at "plan" says "The line is already on Plus 20"

  @AC-4.1
  Scenario: An unknown plan is rejected
    When I post "/api/plan/change" with body:
      """
      {"account": "$account", "line": "0700 555 0101", "plan": "gold", "effective_date": "2026-11-20", "as_of": "2026-11-20"}
      """
    Then the request fails with status 400
    And the error at "plan" says "plan must be one of start5, plus20, max"

  @AC-4.1 @BR-5
  Scenario: Applying the change updates plan, allowances and plan history
    When I change the plan of "Sam" to "Start 5" effective "2026-11-20"
    And I request the overview of "Sam"
    Then the result "line.plan_name" is "Start 5"
    And the result "allowances.data_mb" is "5120"

  @AC-4.1
  Scenario: A change effective next cycle leaves this cycle untouched
    When I change the plan of "Sam" to "Max Unlimited" effective "2026-12-01"
    And I request the overview of "Sam"
    Then the result "line.plan_name" is "Plus 20"
    And the result "allowances.data_mb" is "20480"

  @AC-4.2 @AC-9.1
  Scenario: A preview does not change the stored account
    When I preview a plan change of "Sam" to "Start 5" effective "2026-11-20"
    And I request the overview of "Sam"
    Then the result "line.plan_name" is "Plus 20"
