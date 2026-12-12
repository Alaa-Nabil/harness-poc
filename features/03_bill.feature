@REQ-3
Feature: Itemised bill
  Every charge on a bill is traceable to a rule and to usage records; totals are exact to the cent.

  @AC-3.1 @BR-7 @BR-1 @BR-4 @BR-6 @BR-8 @BR-12
  Scenario: October 2026 bill of Sam (worked example 8.1)
    Given the sample account
    When I request the bill of "Sam" for cycle "2026-10"
    Then the bill lines are in this order:
      | label            | amount |
      | Start 5          | 6.45   |
      | Plus 20          | 7.10   |
      | Extra data       | 3.20   |
      | Zone 2 data      | 3.00   |
      | Zone 2 voice     | 6.00   |
      | Zone 2 SMS       | 0.90   |
      | Loyalty discount | -1.36  |
    And the result "subtotal" is "25.29"
    And the result "vat" is "5.06"
    And the result "total" is "30.35"

  @AC-3.1 @BR-8
  Scenario: October 2026 bill of Mia has only the plan fee and no loyalty discount
    Given the sample account
    When I request the bill of "Mia" for cycle "2026-10"
    Then the result "lines" has 1 items
    And the bill line "Max Unlimited" has amount "35.00"
    And the bill has no line "Loyalty discount"
    And the result "subtotal" is "35.00"
    And the result "vat" is "7.00"
    And the result "total" is "42.00"

  @AC-3.2
  Scenario: The account bill is the sum of the line bills
    Given the sample account
    When I request the account bill for cycle "2026-10"
    Then the result "lines[*].total" is the list:
      | value |
      | 30.35 |
      | 42.00 |
    And the result "total" is "72.35"

  @AC-3.1
  Scenario Outline: Earlier bills of the sample account
    Given the sample account
    When I request the bill of "<line>" for cycle "<cycle>"
    Then the result "subtotal" is "<subtotal>"
    And the result "vat" is "<vat>"
    And the result "total" is "<total>"

    Examples:
      | line | cycle   | subtotal | vat  | total |
      | Sam  | 2026-08 | 20.80    | 4.16 | 24.96 |
      | Sam  | 2026-09 | 32.80    | 6.56 | 39.36 |
      | Mia  | 2026-08 | 35.00    | 7.00 | 42.00 |
      | Mia  | 2026-09 | 35.00    | 7.00 | 42.00 |

  @AC-3.1 @BR-6 @BR-8
  Scenario: Lines of the August bill of Sam
    Given the sample account
    When I request the bill of "Sam" for cycle "2026-08"
    Then the bill line "Start 5" has amount "10.00"
    And the bill line "Extra data" has amount "1.80"
    And the bill line "Extra voice" has amount "10.00"
    And the bill line "Loyalty discount" has amount "-1.00"
    And the bill has no line "Extra SMS"

  @AC-3.3 @BR-6
  Scenario: Out-of-bundle and roaming lines show quantity, unit, rate and amount
    Given the sample account
    When I request the bill of "Sam" for cycle "2026-10"
    Then the bill line "Extra data" shows quantity "16" unit "100 MB blocks" at rate "0.20" and amount "3.20"
    And the bill line "Zone 2 data" shows quantity "3" unit "100 MB blocks" at rate "1.00" and amount "3.00"
    And the bill line "Zone 2 voice" shows quantity "4" unit "minutes" at rate "1.50" and amount "6.00"
    And the bill line "Zone 2 SMS" shows quantity "3" unit "messages" at rate "0.30" and amount "0.90"

  @AC-3.3 @BR-6
  Scenario: Extra voice and SMS lines show their rates
    Given the sample account
    When I request the bill of "Sam" for cycle "2026-09"
    Then the bill line "Extra voice" shows quantity "150" unit "minutes" at rate "0.10" and amount "15.00"
    And the bill line "Extra SMS" shows quantity "20" unit "messages" at rate "0.05" and amount "1.00"

  @BR-6
  Scenario Outline: Extra data is charged per started 100 MB over the allowance
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And "Test" has "data" usage <used> in zone "home" at "2026-10-05"
    When I request the bill of "Test" for cycle "2026-10"
    Then the bill line "Extra data" has amount "<amount>"

    Examples:
      | used | amount |
      | 5121 | 0.20   |
      | 5220 | 0.20   |
      | 5221 | 0.40   |
      | 6000 | 1.80   |

  @BR-6 @BR-7
  Scenario: No extra data line when the usage stays within the allowance
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And "Test" has "data" usage 5120 in zone "home" at "2026-10-05"
    When I request the bill of "Test" for cycle "2026-10"
    Then the bill has no line "Extra data"
    And the result "lines" has 1 items

  @BR-6
  Scenario Outline: Extra voice is charged per started minute over the allowance
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And "Test" has "voice" usage <seconds> in zone "home" at "2026-10-05"
    When I request the bill of "Test" for cycle "2026-10"
    Then the bill line "Extra voice" has amount "<amount>"

    Examples:
      | seconds | amount |
      | 12001   | 0.10   |
      | 13200   | 2.00   |

  @BR-6
  Scenario Outline: Extra SMS is charged per message over the allowance
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And "Test" has "sms" usage <count> in zone "home" at "2026-10-05"
    When I request the bill of "Test" for cycle "2026-10"
    Then the bill line "Extra SMS" has amount "<amount>"

    Examples:
      | count | amount |
      | 101   | 0.05   |
      | 120   | 1.00   |

  @BR-6 @BR-7
  Scenario Outline: Usage within the voice or SMS allowance is not charged
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And "Test" has "<type>" usage <quantity> in zone "home" at "2026-10-05"
    When I request the bill of "Test" for cycle "2026-10"
    Then the result "lines" has 1 items

    Examples:
      | type  | quantity |
      | voice | 12000    |
      | sms   | 100      |

  @BR-2 @BR-6
  Scenario Outline: Zone 2 usage is charged separately at zone 2 rates
    Given an account with a line "Test" on plan "Max Unlimited" active since "2026-01-01"
    And "Test" has "<type>" usage <quantity> in zone "zone2" at "2026-10-05"
    When I request the bill of "Test" for cycle "2026-10"
    Then the bill line "<label>" has amount "<amount>"

    Examples:
      | type  | quantity | label        | amount |
      | data  | 1        | Zone 2 data  | 1.00   |
      | data  | 100      | Zone 2 data  | 1.00   |
      | data  | 101      | Zone 2 data  | 2.00   |
      | voice | 1        | Zone 2 voice | 1.50   |
      | voice | 61       | Zone 2 voice | 3.00   |
      | sms   | 2        | Zone 2 SMS   | 0.60   |

  @BR-6
  Scenario: Zone 2 data blocks are computed on the cycle total
    Given an account with a line "Test" on plan "Max Unlimited" active since "2026-01-01"
    And "Test" has "data" usage 30 in zone "zone2" at "2026-10-05"
    And "Test" has "data" usage 30 in zone "zone2" at "2026-10-06"
    When I request the bill of "Test" for cycle "2026-10"
    Then the bill line "Zone 2 data" shows quantity "1" unit "100 MB blocks" at rate "1.00" and amount "1.00"

  @BR-6
  Scenario: Zone 2 voice minutes are counted per call
    Given an account with a line "Test" on plan "Max Unlimited" active since "2026-01-01"
    And "Test" has "voice" usage 30 in zone "zone2" at "2026-10-05"
    And "Test" has "voice" usage 30 in zone "zone2" at "2026-10-06"
    When I request the bill of "Test" for cycle "2026-10"
    Then the bill line "Zone 2 voice" shows quantity "2" unit "minutes" at rate "1.50" and amount "3.00"

  @BR-2 @BR-6
  Scenario: Zone 2 usage does not use up the normal allowance
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And "Test" has "data" usage 5000 in zone "zone2" at "2026-10-05"
    When I request the bill of "Test" for cycle "2026-10"
    Then the bill has no line "Extra data"
    And the bill line "Zone 2 data" has amount "50.00"

  @BR-4
  Scenario Outline: The plan fee is pro-rated by days when the plan changes
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And the line "Test" moved to plan "Plus 20" on "<change>"
    When I request the bill of "Test" for cycle "<cycle>"
    Then the result "lines[*].amount" is the list:
      | value    |
      | <first>  |
      | <second> |
    And the result "total" is "<total>"

    Examples:
      | cycle   | change     | first | second | total |
      | 2026-10 | 2026-10-21 | 6.45  | 7.10   | 16.26 |
      | 2026-02 | 2026-02-15 | 5.00  | 10.00  | 18.00 |

  @BR-4 @BR-8
  Scenario: Pro-rating in a leap-year February (29 days) with the loyalty discount
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And the line "Test" moved to plan "Plus 20" on "2028-02-20"
    When I request the bill of "Test" for cycle "2028-02"
    Then the result "lines[*].amount" is the list:
      | value |
      | 6.55  |
      | 6.90  |
      | -1.35 |
    And the result "subtotal" is "12.10"
    And the result "vat" is "2.42"
    And the result "total" is "14.52"

  @BR-4
  Scenario: A change on the first day of the cycle leaves only the new plan fee
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And the line "Test" moved to plan "Plus 20" on "2026-10-01"
    When I request the bill of "Test" for cycle "2026-10"
    Then the result "lines" has 1 items
    And the bill line "Plus 20" has amount "20.00"

  @BR-4
  Scenario: A full month without a change is the full fee
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    When I request the bill of "Test" for cycle "2026-10"
    Then the bill line "Start 5" has amount "10.00"
    And the result "lines[0].label" is "Start 5, 2026-10-01 to 2026-10-31"

  @BR-4
  Scenario: A fee line shows its dates
    Given the sample account
    When I request the bill of "Sam" for cycle "2026-10"
    Then the result "lines[0].label" is "Start 5, 2026-10-01 to 2026-10-20"
    And the result "lines[1].label" is "Plus 20, 2026-10-21 to 2026-10-31"

  @BR-4
  Scenario: A line that starts inside the cycle pays from its start date
    Given an account with a line "Test" on plan "Start 5" active since "2026-10-11"
    When I request the bill of "Test" for cycle "2026-10"
    Then the bill line "Start 5" has amount "6.77"

  @BR-4
  Scenario: A cycle before the line started has an empty bill
    Given an account with a line "Test" on plan "Start 5" active since "2026-11-10"
    When I request the bill of "Test" for cycle "2026-10"
    Then the result "lines" has 0 items
    And the result "total" is "0.00"

  @BR-8
  Scenario Outline: The loyalty discount needs 24 full months on the first day of the cycle
    Given an account with a line "Test" on plan "Start 5" active since "<since>"
    When I request the bill of "Test" for cycle "2026-10"
    Then the request succeeds
    And the bill line "Loyalty discount" <result>

    Examples:
      | since      | result                |
      | 2024-10-01 | has amount "-1.00"    |
      | 2024-09-30 | has amount "-1.00"    |
      | 2024-10-02 | is not shown          |
      | 2025-10-01 | is not shown          |

  @BR-8 @BR-1
  Scenario: The loyalty discount covers plan fees only and is rounded half up
    Given the sample account
    When I request the bill of "Sam" for cycle "2026-10"
    Then the bill line "Loyalty discount" has amount "-1.36"

  @BR-8
  Scenario: The loyalty discount does not apply to add-ons or usage
    Given an account with a line "Test" on plan "Start 5" active since "2020-01-01"
    And "Test" bought "Talk 500" for cycle "2026-10"
    And "Test" has "data" usage 6000 in zone "home" at "2026-10-05"
    When I request the bill of "Test" for cycle "2026-10"
    Then the bill line "Loyalty discount" has amount "-1.00"

  @BR-8
  Scenario: Fair use: unlimited data up to 200 GB is within fair use
    Given an account with a line "Test" on plan "Max Unlimited" active since "2026-01-01"
    And "Test" has "data" usage 204800 in zone "home" at "2026-10-05"
    When I request the bill of "Test" for cycle "2026-10"
    Then the result "fair_use_exceeded" is "false"

  @BR-8
  Scenario: Fair use: unlimited data above 200 GB is not charged
    Given an account with a line "Test" on plan "Max Unlimited" active since "2026-01-01"
    And "Test" has "data" usage 204801 in zone "home" at "2026-10-05"
    When I request the bill of "Test" for cycle "2026-10"
    Then the result "fair_use_exceeded" is "true"
    And the result "lines" has 1 items
    And the result "total" is "42.00"

  @BR-12 @BR-1
  Scenario Outline: VAT is a percentage of the subtotal, rounded half up
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And the VAT rate is "<rate>"
    And "Test" has "voice" usage 12060 in zone "home" at "2026-10-05"
    When I request the bill of "Test" for cycle "2026-10"
    Then the result "subtotal" is "10.10"
    And the result "vat" is "<vat>"
    And the result "total" is "<total>"

    Examples:
      | rate | vat  | total |
      | 20   | 2.02 | 12.12 |
      | 5    | 0.51 | 10.61 |
      | 0    | 0.00 | 10.10 |
      | 12.5 | 1.26 | 11.36 |

  @BR-5 @BR-7
  Scenario: Add-ons appear on the bill after the plan fee
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And "Test" bought "Talk 500" for cycle "2026-10"
    And "Test" bought "Talk 500" for cycle "2026-10"
    When I request the bill of "Test" for cycle "2026-10"
    Then the bill lines are in this order:
      | label    | amount |
      | Start 5  | 10.00  |
      | Talk 500 | 10.00  |
    And the bill line "Talk 500" shows quantity "2" unit "add-ons" at rate "5.00" and amount "10.00"

  @BR-7
  Scenario: The plan fee line is always shown
    Given an account with a line "Test" on plan "Max Unlimited" active since "2026-01-01"
    When I request the bill of "Test" for cycle "2026-10"
    Then the result "lines[0].amount" is "35.00"

  @AC-3.3
  Scenario: Each charge line lists the usage records behind it
    Given the sample account
    When I request the bill of "Sam" for cycle "2026-10"
    Then the bill line "Extra data" has 5 usage records
    And the bill line "Zone 2 voice" has 2 usage records
    And the bill line "Zone 2 data" has 2 usage records
    And the bill line "Start 5" has 0 usage records
