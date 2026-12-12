@REQ-5
Feature: Add-ons
  An add-on is bought for one cycle: its price joins the bill and its allowance joins the cycle.

  Background:
    Given the sample account

  @AC-5.1 @BR-5 @BR-10
  Scenario: Data Boost 10 GB adds data allowance and price (worked example 8.2)
    When I buy "Data Boost 10 GB" for "Sam"
    And I request the overview of "Sam"
    Then the result "allowances.data_mb" is "30720"
    And the result "forecast.projected_charges.data" is "0.00"
    And the result "estimate.addons" is "8.00"
    And the result "estimate.subtotal" is "68.50"
    And the result "estimate.vat" is "13.70"
    And the result "estimate.total" is "82.20"

  @AC-5.1 @BR-5 @BR-10
  Scenario: Talk 500 on top brings the estimate down to 37.20 (worked example 8.2)
    When I buy "Data Boost 10 GB" for "Sam"
    And I buy "Talk 500" for "Sam"
    And I request the overview of "Sam"
    Then the result "allowances.minutes" is "1500"
    And the result "estimate.subtotal" is "31.00"
    And the result "estimate.vat" is "6.20"
    And the result "estimate.total" is "37.20"

  @AC-5.1
  Scenario: A bought add-on is listed with its cycle
    When I buy "Talk 500" for "Sam"
    And I request the overview of "Sam"
    Then the result "addons[*].name" is the list:
      | value    |
      | Talk 500 |
    And the result "addons[0].cycle" is "2026-11"

  @AC-5.1 @BR-6
  Scenario: World Pass gives zone 2 data and minutes that are used before zone 2 charges
    Given "Sam" bought "World Pass" for cycle "2026-11"
    And "Sam" has "data" usage 1500 in zone "zone2" at "2026-11-12"
    And "Sam" has "voice" usage 1860 in zone "zone2" at "2026-11-12"
    When I request the overview of "Sam"
    Then the result "zone2.allowance_data_mb" is "1024"
    And the result "zone2.allowance_minutes" is "30"
    And the result "zone2.charge" is "6.50"

  @AC-5.1
  Scenario: An add-on does not add allowance to a plan that is already unlimited
    When I buy "Data Boost 10 GB" for "Mia"
    And I request the overview of "Mia"
    Then the result "allowances.data_mb" is "null"

  @AC-5.2
  Scenario: The same add-on can be bought three times per cycle and line
    When I buy "Data Boost 10 GB" for "Sam"
    And I buy "Data Boost 10 GB" for "Sam"
    And I buy "Data Boost 10 GB" for "Sam"
    And I request the overview of "Sam"
    Then the result "allowances.data_mb" is "51200"

  @AC-5.2
  Scenario: A fourth purchase in the same cycle is refused
    Given "Sam" bought "Data Boost 10 GB" for cycle "2026-11"
    And "Sam" bought "Data Boost 10 GB" for cycle "2026-11"
    And "Sam" bought "Data Boost 10 GB" for cycle "2026-11"
    When I buy "Data Boost 10 GB" for "Sam"
    Then the request fails with status 400
    And the error at "addon" says "Data Boost 10 GB can be bought at most 3 times per cycle and line"

  @AC-5.2
  Scenario: The limit is per cycle, per line and per add-on
    Given "Sam" bought "Data Boost 10 GB" for cycle "2026-10"
    And "Sam" bought "Data Boost 10 GB" for cycle "2026-10"
    And "Sam" bought "Data Boost 10 GB" for cycle "2026-10"
    When I buy "Data Boost 10 GB" for "Sam"
    Then the request succeeds
    When I buy "Data Boost 10 GB" for "Mia"
    Then the request succeeds
    When I buy "Talk 500" for "Sam"
    Then the request succeeds

  @AC-5.1
  Scenario: An unknown add-on is rejected
    When I post "/api/addon/add" with body:
      """
      {"account": "$account", "line": "0700 555 0101", "addon": "gold", "cycle": "2026-11"}
      """
    Then the request fails with status 400
    And the error at "addon" says "addon must be one of data_boost, talk_500, world_pass"

  @AC-5.1
  Scenario: An add-on can be removed in the same cycle
    Given "Sam" bought "Talk 500" for cycle "2026-11"
    When I remove "Talk 500" from "Sam" for cycle "2026-11"
    And I request the overview of "Sam"
    Then the result "allowances.minutes" is "1000"
    And the result "addons" has 0 items

  @AC-5.1
  Scenario: An add-on of an earlier cycle cannot be removed
    Given "Sam" bought "Talk 500" for cycle "2026-10"
    When I remove "Talk 500" from "Sam" for cycle "2026-10"
    Then the request fails with status 400
    And the error at "cycle" says "An add-on can only be removed in the current cycle"

  @AC-5.1
  Scenario: An add-on that was not bought cannot be removed
    When I remove "Talk 500" from "Sam" for cycle "2026-11"
    Then the request fails with status 400
    And the error at "addon" says "Talk 500 was not bought for this cycle"
