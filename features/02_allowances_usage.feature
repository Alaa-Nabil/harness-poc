@REQ-2
Feature: Allowances and usage
  Usage is summed per cycle and type; allowances come from the plan in effect plus add-ons.

  @AC-2.1
  Scenario: Usage of the current cycle of the sample line Sam
    Given the sample account
    When I request the overview of "Sam"
    Then the result "used.data_mb" is "17408"
    And the result "used.minutes" is "950"
    And the result "used.sms" is "30"

  @AC-2.1 @BR-2
  Scenario: Zone 1 counts like home, zone 2 never counts against the allowance
    Given an account with a line "Test" on plan "Plus 20" active since "2026-01-01"
    And "Test" has "data" usage 1000 in zone "home" at "2026-11-05"
    And "Test" has "data" usage 500 in zone "zone1" at "2026-11-06"
    And "Test" has "data" usage 700 in zone "zone2" at "2026-11-07"
    When I request the overview of "Test"
    Then the result "used.data_mb" is "1500"
    And the result "zone2.data_mb" is "700"

  @AC-2.1
  Scenario: Only records inside the cycle count
    Given an account with a line "Test" on plan "Plus 20" active since "2026-01-01"
    And "Test" has "data" usage 111 in zone "home" at "2026-10-31T23:59:59"
    And "Test" has "data" usage 222 in zone "home" at "2026-11-01T00:00:00"
    And "Test" has "data" usage 333 in zone "home" at "2026-11-20T23:59:59"
    When I request the overview of "Test"
    Then the result "used.data_mb" is "555"

  @AC-2.1 @BR-3
  Scenario Outline: Voice is counted per call in started minutes
    Given an account with a line "Test" on plan "Plus 20" active since "2026-01-01"
    And "Test" has "voice" usage <seconds> in zone "home" at "2026-11-05"
    When I request the overview of "Test"
    Then the result "used.minutes" is "<minutes>"

    Examples:
      | seconds | minutes |
      | 1       | 1       |
      | 59      | 1       |
      | 60      | 1       |
      | 61      | 2       |
      | 120     | 2       |
      | 121     | 3       |

  @AC-2.1 @BR-3
  Scenario: Minutes are rounded per call, not on the sum of seconds
    Given the sample account
    When I request the bill of "Sam" for cycle "2026-10"
    Then the result "usage.minutes" is "164"
    And the result "usage.sms" is "85"

  @AC-2.1 @BR-3
  Scenario: Several calls are each rounded up
    Given an account with a line "Test" on plan "Plus 20" active since "2026-01-01"
    And "Test" has "voice" usage 30 in zone "home" at "2026-11-05"
    And "Test" has "voice" usage 30 in zone "home" at "2026-11-06"
    When I request the overview of "Test"
    Then the result "used.minutes" is "2"

  @AC-2.2 @BR-5
  Scenario Outline: The allowance follows the plan
    Given an account with a line "Test" on plan "<plan>" active since "2026-01-01"
    When I request the overview of "Test"
    Then the result "allowances.data_mb" is "<data>"
    And the result "allowances.minutes" is "<minutes>"
    And the result "allowances.sms" is "<sms>"

    Examples:
      | plan          | data  | minutes | sms  |
      | Start 5       | 5120  | 200     | 100  |
      | Plus 20       | 20480 | 1000    | null |
      | Max Unlimited | null  | null    | null |

  @AC-2.2 @BR-5
  Scenario: The current cycle uses the plan on the as-of date
    Given the sample account
    And the line "Sam" moved to plan "Start 5" on "2026-11-25"
    When I request the overview of "Sam"
    Then the result "line.plan_name" is "Plus 20"
    And the result "allowances.data_mb" is "20480"

  @AC-2.2 @BR-5
  Scenario: A plan change earlier in the current cycle already applies
    Given the sample account
    And the line "Sam" moved to plan "Start 5" on "2026-11-10"
    When I request the overview of "Sam"
    Then the result "allowances.data_mb" is "5120"

  @AC-2.2 @BR-5
  Scenario: A closed cycle uses the plan on its last day
    Given the sample account
    When I request the bill of "Sam" for cycle "2026-10"
    Then the result "allowances.data_mb" is "20480"
    When I request the bill of "Sam" for cycle "2026-09"
    Then the result "allowances.data_mb" is "5120"

  @AC-2.3
  Scenario Outline: Used percentage is rounded half up to one decimal
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And "Test" has "data" usage <used> in zone "home" at "2026-11-05"
    When I request the overview of "Test"
    Then the result "percent.data" is "<percent>"

    Examples:
      | used | percent |
      | 64   | 1.3     |
      | 2560 | 50.0    |
      | 4096 | 80.0    |
      | 5120 | 100.0   |
      | 6000 | 117.2   |

  @AC-2.3 @BR-8
  Scenario: Unlimited allowances have no percentage
    Given the sample account
    When I request the overview of "Sam"
    Then the result "percent.sms" is "null"
    And the result "allowances.sms" is "null"
    When I request the overview of "Mia"
    Then the result "percent.data" is "null"
    And the result "percent.minutes" is "null"
