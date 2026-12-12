@REQ-1
Feature: Define the group
  As an organiser I want to enter the names of the people in the group so that expenses can refer to them.

  @AC-1.1
  Scenario Outline: Group size limits
    Given a group of <count> people
    When I settle up
    Then the request is <outcome>

    Examples:
      | count | outcome  |
      | 1     | rejected |
      | 2     | accepted |
      | 20    | accepted |
      | 21    | rejected |

  @AC-1.1
  Scenario: A too small group explains the limit
    Given a group "Ana"
    When I settle up
    Then there is an error at "group" saying "between 2 and 20"

  @AC-1.2
  Scenario: Names are trimmed
    Given a group "  Ana , Bo "
    When I settle up
    Then the request is accepted
    And the people listed are "Ana, Bo"

  @AC-1.2
  Scenario: An empty name is rejected
    Given a group "Ana, , Bo"
    When I settle up
    Then there is an error at "group[1]" saying "must not be empty"

  @AC-1.2
  Scenario: Names clash ignoring case
    Given a group "Ana, Bo, ana"
    When I settle up
    Then there is an error at "group[2]" saying "already used"

  @AC-1.3
  Scenario Outline: Name length limit
    Given a group with a name of <length> characters and the name "Bo"
    When I settle up
    Then the request is <outcome>

    Examples:
      | length | outcome  |
      | 30     | accepted |
      | 31     | rejected |

  @AC-1.3
  Scenario: A long name explains the limit
    Given a group with a name of 31 characters and the name "Bo"
    When I settle up
    Then there is an error at "group[0]" saying "at most 30"
