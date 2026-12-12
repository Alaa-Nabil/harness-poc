@REQ-7
Feature: Forecast and advice
  The overview projects the cycle, estimates the bill, suggests add-ons; the advisor compares plans.

  @AC-7.1 @BR-9 @BR-10
  Scenario: Cycle figures and forecast of Sam on 2026-11-20 (worked example 8.2)
    Given the sample account
    When I request the overview of "Sam"
    Then the result "cycle.id" is "2026-11"
    And the result "cycle.start" is "2026-11-01"
    And the result "cycle.end" is "2026-11-30"
    And the result "cycle.days_elapsed" is "20"
    And the result "cycle.days_left" is "10"
    And the result "used.data_gb" is "17.00"
    And the result "percent.data" is "85.0"
    And the result "percent.minutes" is "95.0"
    And the result "forecast.projected_use.data_mb" is "26112"
    And the result "forecast.projected_use.minutes" is "1425"
    And the result "forecast.projected_over.data_mb" is "5632"
    And the result "forecast.projected_over.data_gb" is "5.50"
    And the result "forecast.projected_over.minutes" is "425"
    And the result "forecast.projected_charges.data" is "11.40"
    And the result "forecast.projected_charges.minutes" is "42.50"
    And the result "forecast.projected_charges.sms" is "0.00"

  @AC-7.1 @BR-10 @BR-12
  Scenario: Estimated bill of Sam (worked example 8.2)
    Given the sample account
    When I request the overview of "Sam"
    Then the result "estimate.plan_fees" is "20.00"
    And the result "estimate.projected_overage" is "53.90"
    And the result "estimate.discount" is "2.00"
    And the result "estimate.subtotal" is "71.90"
    And the result "estimate.vat" is "14.38"
    And the result "estimate.total" is "86.28"

  @BR-9
  Scenario Outline: Projected use is rounded up
    Given an account with a line "Test" on plan "Plus 20" active since "2026-01-01"
    And the as-of date is "<as_of>"
    And "Test" has "data" usage <used> in zone "home" at "<usage_day>"
    When I request the overview of "Test"
    Then the result "forecast.projected_use.data_mb" is "<projected>"
    And the result "cycle.days_left" is "<left>"

    Examples:
      | as_of      | usage_day  | used  | projected | left |
      | 2026-11-07 | 2026-11-02 | 1     | 5         | 23   |
      | 2026-11-03 | 2026-11-02 | 1     | 10        | 27   |
      | 2026-11-30 | 2026-11-02 | 100   | 100       | 0    |
      | 2026-11-01 | 2026-11-01 | 5     | 150       | 29   |
      | 2026-02-14 | 2026-02-10 | 10    | 20        | 14   |
      | 2028-02-10 | 2028-02-02 | 10    | 29        | 19   |

  @BR-9
  Scenario: No projected over when the projection stays within the allowance
    Given the sample account
    When I request the overview of "Mia"
    Then the result "forecast.projected_over.data_mb" is "0"
    And the result "forecast.projected_charges.total" is "0.00"

  @BR-10 @BR-6
  Scenario: Zone 2 charges so far are part of the estimate, not projected
    Given an account with a line "Test" on plan "Max Unlimited" active since "2026-01-01"
    And "Test" has "voice" usage 60 in zone "zone2" at "2026-11-05"
    When I request the overview of "Test"
    Then the result "zone2.charge" is "1.50"
    And the result "estimate.zone2" is "1.50"
    And the result "estimate.subtotal" is "36.50"
    And the result "estimate.vat" is "7.30"
    And the result "estimate.total" is "43.80"

  @BR-10 @BR-4
  Scenario: The estimate pro-rates the plan fee when the plan changed in the cycle
    Given the sample account
    And the line "Sam" moved to plan "Max Unlimited" on "2026-11-20"
    When I request the overview of "Sam"
    Then the result "estimate.plan_fees" is "25.50"
    And the result "estimate.discount" is "2.55"
    And the result "estimate.total" is "27.54"

  @AC-7.2
  Scenario: Add-on suggestions show the price and the charge they avoid (worked example 8.2)
    Given the sample account
    When I request the overview of "Sam"
    Then the result "suggestions[*].text" is the list:
      | value                                                                        |
      | Add Data Boost 10 GB for 8.00 to avoid about 11.40 in extra data charges     |
      | Add Talk 500 for 5.00 to avoid about 42.50 in extra minute charges           |
    And the result "suggestions[0].addon" is "data_boost"
    And the result "suggestions[0].price" is "8.00"
    And the result "suggestions[0].avoids" is "11.40"

  @AC-7.2
  Scenario: Suggestions disappear once the add-ons are bought
    Given the sample account
    And "Sam" bought "Data Boost 10 GB" for cycle "2026-11"
    And "Sam" bought "Talk 500" for cycle "2026-11"
    When I request the overview of "Sam"
    Then the result "suggestions" has 0 items

  @AC-7.2
  Scenario: No suggestion when the avoided charge is lower than the price
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And the as-of date is "2026-11-30"
    And "Test" has "data" usage 5300 in zone "home" at "2026-11-05"
    When I request the overview of "Test"
    Then the result "forecast.projected_charges.data" is "0.40"
    And the result "suggestions" has 0 items

  @AC-7.2
  Scenario: No suggestion when the avoided charge equals the price
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And the as-of date is "2026-11-30"
    And "Test" has "voice" usage 15000 in zone "home" at "2026-11-05"
    When I request the overview of "Test"
    Then the result "forecast.projected_charges.minutes" is "5.00"
    And the result "suggestions" has 0 items

  @AC-7.2
  Scenario: A suggestion appears when the avoided charge is just above the price
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And the as-of date is "2026-11-30"
    And "Test" has "voice" usage 15060 in zone "home" at "2026-11-05"
    When I request the overview of "Test"
    Then the result "suggestions[*].text" is the list:
      | value                                                              |
      | Add Talk 500 for 5.00 to avoid about 5.10 in extra minute charges  |

  @AC-7.2
  Scenario: World Pass is suggested when zone 2 charges so far exceed its price
    Given an account with a line "Test" on plan "Max Unlimited" active since "2026-01-01"
    And "Test" has "voice" usage 3600 in zone "zone2" at "2026-11-05"
    When I request the overview of "Test"
    Then the result "zone2.charge" is "90.00"
    And the result "suggestions[0].text" is "Add World Pass for 15.00 to avoid about 45.00 in extra roaming charges"

  @AC-7.3 @BR-11
  Scenario: Plan advice for Sam: the current plan is the best (worked example 8.3)
    Given the sample account
    When I request the plan advice for "Sam"
    Then the result "cycles[*]" is the list:
      | value   |
      | 2026-08 |
      | 2026-09 |
      | 2026-10 |
    And the result "plans[0].name" is "Start 5"
    And the result "plans[0].costs[*]" is the list:
      | value |
      | 21.80 |
      | 33.80 |
      | 43.80 |
    And the result "plans[0].average" is "33.13"
    And the result "plans[1].costs[*]" is the list:
      | value |
      | 20.00 |
      | 20.00 |
      | 23.20 |
    And the result "plans[1].average" is "21.07"
    And the result "plans[2].average" is "35.00"
    And the result "recommended" is "plus20"
    And the result "saving" is "0.00"
    And the result "message" is "You are on the best plan for your usage"

  @AC-7.3 @BR-11
  Scenario: Plan advice for Mia: Start 5 saves 25.00 a month (worked example 8.3)
    Given the sample account
    When I request the plan advice for "Mia"
    Then the result "plans[0].average" is "10.00"
    And the result "plans[1].average" is "20.00"
    And the result "plans[2].average" is "35.00"
    And the result "current_plan" is "max"
    And the result "recommended" is "start5"
    And the result "saving" is "25.00"
    And the result "message" is "Switch to Start 5 and save 25.00 a month"

  @BR-11
  Scenario: Add-ons, zone 2 usage and the loyalty discount are ignored by the advisor
    Given the sample account
    And "Sam" bought "Talk 500" for cycle "2026-10"
    And "Sam" bought "Data Boost 10 GB" for cycle "2026-09"
    When I request the plan advice for "Sam"
    Then the result "plans[0].costs[*]" is the list:
      | value |
      | 21.80 |
      | 33.80 |
      | 43.80 |

  @BR-11
  Scenario: On equal averages the plan with the lower monthly fee is recommended
    Given an account with a line "Test" on plan "Plus 20" active since "2026-01-01"
    And "Test" has "data" usage 10120 in zone "home" at "2026-08-10"
    And "Test" has "data" usage 10120 in zone "home" at "2026-09-10"
    And "Test" has "data" usage 10120 in zone "home" at "2026-10-10"
    When I request the plan advice for "Test"
    Then the result "plans[0].average" is "20.00"
    And the result "plans[1].average" is "20.00"
    And the result "recommended" is "start5"
    And the result "saving" is "0.00"
    And the result "message" is "Start 5 costs the same as your current plan"

  @BR-11
  Scenario: A line with a short history is advised on the cycles it has
    Given an account with a line "Test" on plan "Plus 20" active since "2026-09-15"
    When I request the plan advice for "Test"
    Then the result "cycles[*]" is the list:
      | value   |
      | 2026-09 |
      | 2026-10 |
    And the result "recommended" is "start5"
    And the result "saving" is "10.00"

  @BR-11
  Scenario: A line without a closed cycle gets no advice yet
    Given an account with a line "Test" on plan "Plus 20" active since "2026-11-05"
    When I request the plan advice for "Test"
    Then the result "cycles" has 0 items
    And the result "recommended" is "null"
    And the result "message" is "Not enough history for advice yet"

  @BR-11
  Scenario: The advisor looks at the last three closed cycles only
    Given an account with a line "Test" on plan "Start 5" active since "2025-01-01"
    And "Test" has "data" usage 50000 in zone "home" at "2026-07-10"
    When I request the plan advice for "Test"
    Then the result "cycles[*]" is the list:
      | value   |
      | 2026-08 |
      | 2026-09 |
      | 2026-10 |
    And the result "plans[0].average" is "10.00"
