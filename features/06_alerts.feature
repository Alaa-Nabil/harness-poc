@REQ-6
Feature: Alerts
  The overview warns about high usage, projected overage, roaming and fair use, in a fixed order.

  @AC-6.1 @AC-6.2 @AC-6.5
  Scenario: Alerts of Sam on 2026-11-20 (worked example 8.2)
    Given the sample account
    When I request the overview of "Sam"
    Then the result "alerts[*].text" is the list:
      | value                                                           |
      | Minutes: 95.0% used                                             |
      | Data: 85.0% used                                                |
      | At this rate you will go over your minutes by 425 minutes       |
      | At this rate you will go over your data by 5.50 GB              |

  @AC-6.1
  Scenario: No alert below 80 percent
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And the as-of date is "2026-11-30"
    And "Test" has "sms" usage 79 in zone "home" at "2026-11-05"
    When I request the overview of "Test"
    Then the result "alerts" has 0 items

  @AC-6.1
  Scenario Outline: Usage alert at 80 percent and a limit reached alert at 100 percent
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And the as-of date is "2026-11-30"
    And "Test" has "sms" usage <used> in zone "home" at "2026-11-05"
    When I request the overview of "Test"
    Then the result "alerts[0].text" is "<text>"

    Examples:
      | used | text              |
      | 80   | SMS: 80.0% used   |
      | 99   | SMS: 99.0% used   |
      | 100  | SMS: limit reached |
      | 150  | SMS: limit reached |

  @AC-6.1
  Scenario: Usage alerts are sorted by percentage, highest first
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And the as-of date is "2026-11-30"
    And "Test" has "sms" usage 85 in zone "home" at "2026-11-05"
    And "Test" has "data" usage 4608 in zone "home" at "2026-11-05"
    And "Test" has "voice" usage 11400 in zone "home" at "2026-11-05"
    When I request the overview of "Test"
    Then the result "alerts[*].text" is the list:
      | value               |
      | Minutes: 95.0% used |
      | Data: 90.0% used    |
      | SMS: 85.0% used     |

  @AC-6.1
  Scenario: Unlimited allowances never raise a usage alert
    Given the sample account
    When I request the overview of "Mia"
    Then the result "alerts" has 0 items

  @AC-6.2
  Scenario: A projected SMS overage is reported in messages
    Given an account with a line "Test" on plan "Start 5" active since "2026-01-01"
    And the as-of date is "2026-11-10"
    And "Test" has "sms" usage 90 in zone "home" at "2026-11-05"
    When I request the overview of "Test"
    Then the result "alerts[*].text" is the list:
      | value                                                        |
      | SMS: 90.0% used                                              |
      | At this rate you will go over your SMS by 170 messages       |

  @AC-6.2 @AC-6.5
  Scenario: Projection alerts are ordered by projected charge, highest first
    Given the sample account
    When I request the overview of "Sam"
    Then the result "forecast.projected_charges.minutes" is "42.50"
    And the result "forecast.projected_charges.data" is "11.40"
    And the result "alerts[2].text" is "At this rate you will go over your minutes by 425 minutes"
    And the result "alerts[3].text" is "At this rate you will go over your data by 5.50 GB"

  @AC-6.3
  Scenario: Zone 2 usage gives a roaming alert
    Given an account with a line "Test" on plan "Max Unlimited" active since "2026-01-01"
    And "Test" has "sms" usage 1 in zone "zone2" at "2026-11-05"
    When I request the overview of "Test"
    Then the result "alerts[*].text" is the list:
      | value                                                  |
      | Roaming outside partner countries is charged separately |

  @AC-6.3
  Scenario: Zone 1 roaming does not give a roaming alert
    Given an account with a line "Test" on plan "Max Unlimited" active since "2026-01-01"
    And "Test" has "sms" usage 1 in zone "zone1" at "2026-11-05"
    When I request the overview of "Test"
    Then the result "alerts" has 0 items

  @AC-6.4
  Scenario: Unlimited data above the fair-use limit gives a fair-use alert
    Given an account with a line "Test" on plan "Max Unlimited" active since "2026-01-01"
    And "Test" has "data" usage 204801 in zone "home" at "2026-11-05"
    When I request the overview of "Test"
    Then the result "alerts[*].text" is the list:
      | value                                          |
      | Fair-use limit reached: speed is reduced       |

  @AC-6.4
  Scenario: Unlimited data at exactly the fair-use limit gives no alert
    Given an account with a line "Test" on plan "Max Unlimited" active since "2026-01-01"
    And "Test" has "data" usage 204800 in zone "home" at "2026-11-05"
    When I request the overview of "Test"
    Then the result "alerts" has 0 items

  @AC-6.5
  Scenario: Roaming comes after usage and projection alerts, fair use comes last
    Given an account with a line "Test" on plan "Plus 20" active since "2026-01-01"
    And the as-of date is "2026-11-30"
    And "Test" has "data" usage 20480 in zone "home" at "2026-11-05"
    And "Test" has "sms" usage 1 in zone "zone2" at "2026-11-06"
    When I request the overview of "Test"
    Then the result "alerts[*].text" is the list:
      | value                                                   |
      | Data: limit reached                                     |
      | Roaming outside partner countries is charged separately |

  @AC-6.5 @AC-6.4
  Scenario: Roaming alert before the fair-use alert
    Given an account with a line "Test" on plan "Max Unlimited" active since "2026-01-01"
    And "Test" has "data" usage 204801 in zone "home" at "2026-11-05"
    And "Test" has "sms" usage 1 in zone "zone2" at "2026-11-06"
    When I request the overview of "Test"
    Then the result "alerts[*].text" is the list:
      | value                                                   |
      | Roaming outside partner countries is charged separately |
      | Fair-use limit reached: speed is reduced                |
